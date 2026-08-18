"""
Chat API router for RAG-powered conversations.
Provides endpoints for chat, conversation history, and conversation management.
"""
import logging
from typing import Optional, Dict, List
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from ..services.chat_service import ChatService
from ..routers.auth import get_current_user
from ..clients.supabase_client import get_supabase_admin

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])


# =============================================
# REQUEST/RESPONSE SCHEMAS
# =============================================

class ChatRequest(BaseModel):
    """Chat request schema."""
    message: str = Field(..., min_length=1, max_length=5000, description="User's question or message")
    conversation_id: Optional[str] = Field(None, description="Existing conversation ID (omit for new conversation)")
    document_filters: Optional[Dict] = Field(None, description="Optional filters for document retrieval (e.g., category)")
    top_k: int = Field(3, ge=1, le=10, description="Number of top documents to retrieve (1-10)")


class SourceDocument(BaseModel):
    """Source document citation."""
    document_id: str
    filename: str
    score: float
    snippet: str


class ChatResponse(BaseModel):
    """Chat response schema."""
    response: str = Field(..., description="AI-generated response")
    sources: List[SourceDocument] = Field(..., description="List of source documents (up to 3)")
    conversation_id: str = Field(..., description="Conversation ID")


class ConversationSummary(BaseModel):
    """Conversation summary for listing."""
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: Optional[int] = 0


class ConversationsListResponse(BaseModel):
    """Response for listing conversations."""
    conversations: List[ConversationSummary]
    total: int


# =============================================
# ENDPOINTS
# =============================================

@router.post("", response_model=ChatResponse, summary="Send a chat message and get RAG-powered response")
async def send_message(
    request: ChatRequest,
    current_user: Dict = Depends(get_current_user)
):
    """
    Send a chat message and receive a RAG-powered response.

    The system will:
    1. Search the knowledge base for relevant documents
    2. Return the top 3 most relevant documents
    3. Generate a response based on those documents
    4. Save the conversation for future reference

    **Important**: The response is based ONLY on documents in the knowledge base.
    If no relevant documents are found, the assistant will inform you.
    """
    try:
        logger.info(f"Chat request from user {current_user['id']}: '{request.message[:100]}...'")

        chat_service = ChatService()
        result = await chat_service.chat(
            user_message=request.message,
            conversation_id=request.conversation_id,
            user_id=current_user["id"],
            document_filters=request.document_filters,
            top_k=request.top_k
        )

        # Validate response has required fields
        if not result.get("response"):
            raise HTTPException(
                status_code=500,
                detail="Chat service returned empty response"
            )

        # Ensure sources is a list (even if empty)
        sources = result.get("sources", [])
        if not isinstance(sources, list):
            sources = []

        # Convert sources to SourceDocument models
        source_models = [
            SourceDocument(
                document_id=s.get("document_id", ""),
                filename=s.get("filename", "Unknown"),
                score=s.get("score", 0.0),
                snippet=s.get("snippet", "")
            )
            for s in sources[:3]  # Ensure max 3 sources
        ]

        return ChatResponse(
            response=result["response"],
            sources=source_models,
            conversation_id=result.get("conversation_id", "new")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Chat request failed")
        raise HTTPException(
            status_code=500,
            detail=f"Chat service error: {str(e)}"
        )


@router.get("/conversations", response_model=ConversationsListResponse, summary="Get user's conversation history")
async def get_conversations(
    current_user: Dict = Depends(get_current_user),
    limit: int = 50,
    offset: int = 0
):
    """
    Get a list of the user's chat conversations.

    Returns conversations ordered by most recent first.
    """
    try:
        supabase = get_supabase_admin()

        if not supabase:
            return ConversationsListResponse(conversations=[], total=0)

        # Get conversations for this user
        result = (supabase.table('chat_conversations')
            .select('*', count='exact')
            .eq('user_id', current_user['id'])
            .order('updated_at', desc=True)
            .range(offset, offset + limit - 1)
            .execute())

        conversations = []
        if result.data:
            for conv in result.data:
                # Get message count for this conversation
                msg_result = (supabase.table('chat_messages')
                    .select('id', count='exact')
                    .eq('conversation_id', conv['id'])
                    .execute())

                message_count = len(msg_result.data) if msg_result.data else 0

                conversations.append(ConversationSummary(
                    id=conv['id'],
                    title=conv.get('title', 'Untitled Conversation'),
                    created_at=conv.get('created_at', ''),
                    updated_at=conv.get('updated_at', ''),
                    message_count=message_count
                ))

        total = result.count if hasattr(result, 'count') and result.count else len(conversations)

        return ConversationsListResponse(
            conversations=conversations,
            total=total
        )

    except Exception as e:
        logger.exception("Failed to fetch conversations")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching conversations: {str(e)}"
        )


@router.get("/conversations/{conversation_id}", summary="Get a specific conversation with messages")
async def get_conversation(
    conversation_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get a specific conversation including all messages.

    Only the conversation owner can access their conversations (RLS enforced).
    """
    try:
        supabase = get_supabase_admin()

        if not supabase:
            raise HTTPException(status_code=503, detail="Database unavailable")

        # Get conversation (RLS will enforce ownership)
        conv_result = (supabase.table('chat_conversations')
            .select('*')
            .eq('id', conversation_id)
            .eq('user_id', current_user['id'])
            .execute())

        if not conv_result.data or len(conv_result.data) == 0:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found or access denied"
            )

        conversation = conv_result.data[0]

        # Get messages
        msg_result = (supabase.table('chat_messages')
            .select('*')
            .eq('conversation_id', conversation_id)
            .order('created_at')
            .execute())

        messages = msg_result.data if msg_result.data else []

        return {
            "conversation": conversation,
            "messages": messages
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to fetch conversation")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching conversation: {str(e)}"
        )


@router.delete("/conversations/{conversation_id}", summary="Delete a conversation")
async def delete_conversation(
    conversation_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """
    Delete a conversation and all its messages.

    Only the conversation owner can delete their conversations (RLS enforced).
    """
    try:
        supabase = get_supabase_admin()

        if not supabase:
            raise HTTPException(status_code=503, detail="Database unavailable")

        # Verify ownership before deleting
        conv_result = (supabase.table('chat_conversations')
            .select('id')
            .eq('id', conversation_id)
            .eq('user_id', current_user['id'])
            .execute())

        if not conv_result.data or len(conv_result.data) == 0:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found or access denied"
            )

        # Delete conversation (cascade will delete messages)
        (supabase.table('chat_conversations')
            .delete()
            .eq('id', conversation_id)
            .eq('user_id', current_user['id'])
            .execute())

        logger.info(f"Deleted conversation {conversation_id} for user {current_user['id']}")

        return {"success": True, "message": "Conversation deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to delete conversation")
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting conversation: {str(e)}"
        )

