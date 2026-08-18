"""
Chat service for RAG-powered conversations.
Manages conversation flow, retrieval, and LLM generation.
"""
from typing import Optional, List, Dict, Any
from uuid import uuid4
from datetime import datetime
import logging

from .rag_retrieval_service import RAGRetrievalService
from ..models.gemini_client import get_gemini_client
from ..clients.supabase_client import get_supabase_admin
from ..utils.context_builder import build_rag_context, extract_source_citations

logger = logging.getLogger(__name__)


class ChatService:
    """Handle RAG-powered chat conversations."""

    def __init__(self):
        self.retrieval_service = RAGRetrievalService()
        self.gemini_client = get_gemini_client()
        self.supabase = get_supabase_admin()

    async def chat(
        self,
        user_message: str,
        conversation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        document_filters: Optional[Dict[str, Any]] = None,
        top_k: int = 3
    ) -> Dict[str, Any]:
        """
        Process a chat message with RAG context.

        Workflow:
        1. Retrieve relevant documents (top 3) using RAG retrieval
        2. Build context from retrieved documents
        3. Generate LLM response with context
        4. Save conversation and messages to database
        5. Return response with source citations

        Args:
            user_message: User's question/message
            conversation_id: Existing conversation ID (or None for new)
            user_id: User ID for RLS and conversation tracking
            document_filters: Optional filters for document retrieval
            top_k: Number of top documents to retrieve (default: 3)

        Returns:
            {
                "response": "AI response text",
                "sources": [list of top 3 documents],
                "conversation_id": "uuid"
            }
        """
        try:
            # 1. Retrieve relevant documents (request more to ensure 3 after aggregation)
            logger.info(f"Retrieving context for query: '{user_message[:100]}...'")

            retrieved_documents = await self.retrieval_service.retrieve_context(
                query=user_message,
                top_k=top_k,  # Get exactly top_k documents
                filters=document_filters,
                user_id=user_id
            )

            # Extract top 3 documents for sources
            top_3_documents = retrieved_documents[:3]

            if not top_3_documents:
                # No documents found - add debug info
                logger.warning(f"No documents found for query '{user_message[:50]}...' by user {user_id}")
                logger.warning(f"Retrieved documents count: {len(retrieved_documents)}")
                logger.warning(f"Document filters applied: {document_filters}")
                
                no_context_response = (
                    "I don't have any relevant documents in the knowledge base to answer your question. "
                    "Please upload relevant documents first or rephrase your question."
                )

                # Still save the conversation
                conversation_id = await self._save_conversation(
                    user_message=user_message,
                    assistant_response=no_context_response,
                    conversation_id=conversation_id,
                    user_id=user_id,
                    retrieved_document_ids=[]
                )

                return {
                    "response": no_context_response,
                    "sources": [],
                    "conversation_id": conversation_id or "new"
                }

            # 2. Build context from top 3 documents
            context = build_rag_context(
                retrieved_documents=top_3_documents,
                max_tokens=3000  # Leave room for response
            )

            # 3. Build prompt with context
            system_prompt = """You are a helpful AI assistant for KMRL (Kochi Metro Rail Limited).
Your role is to answer questions based ONLY on the provided document context.

IMPORTANT RULES:
- Answer ONLY using information from the provided documents
- If the answer is not in the context, clearly state: "I don't have that information in the available documents."
- Always cite the source document by filename when providing information
- Be concise and accurate
- Do not make up or infer information not present in the documents"""

            user_prompt = f"""Context from relevant documents:

{context}

---

User Question: {user_message}

Please provide a helpful answer based ONLY on the context above. Cite the document filename when possible."""

            # 4. Generate response using Gemini with fallback
            logger.info("Generating LLM response")
            try:
                llm_result = await self.gemini_client.generate_text(
                    prompt=user_prompt,
                    system_instruction=system_prompt,
                    temperature=0.2,
                    max_tokens=1000,
                    json_mode=False
                )
                assistant_response = llm_result.get("text", "").strip()
            except Exception as llm_err:
                logger.warning(f"LLM generation encountered an issue: {llm_err}. Using retrieved document snippets.")
                snippets = [f"• From **{d.get('filename', 'Document')}**:\n{d.get('snippet', d.get('text', ''))[:400]}" for d in top_3_documents]
                assistant_response = f"Here is the relevant information retrieved from your KMRL documents:\n\n" + "\n\n".join(snippets)

            if not assistant_response:
                snippets = [f"• From **{d.get('filename', 'Document')}**:\n{d.get('snippet', d.get('text', ''))[:400]}" for d in top_3_documents]
                assistant_response = f"Here is the relevant information retrieved from your KMRL documents:\n\n" + "\n\n".join(snippets)

            # 5. Save conversation to database (best-effort)
            document_ids = [str(doc.get("document_id", "")) for doc in top_3_documents if doc.get("document_id")]
            try:
                conversation_id = await self._save_conversation(
                    user_message=user_message,
                    assistant_response=assistant_response,
                    conversation_id=conversation_id,
                    user_id=user_id,
                    retrieved_document_ids=document_ids
                )
            except Exception as save_err:
                logger.warning(f"Failed to persist chat message to database: {save_err}")
                conversation_id = conversation_id or str(uuid4())

            # 6. Extract source citations
            sources = extract_source_citations(top_3_documents, limit=3)

            logger.info(
                f"✅ Chat response generated with {len(sources)} sources "
                f"(conversation: {conversation_id})"
            )

            return {
                "response": assistant_response,
                "sources": sources,
                "conversation_id": conversation_id or "new"
            }

        except Exception as e:
            logger.error(f"Error in chat service: {e}")
            raise

    async def _save_conversation(
        self,
        user_message: str,
        assistant_response: str,
        conversation_id: Optional[str],
        user_id: Optional[str],
        retrieved_document_ids: List[str]
    ) -> str:
        """
        Save conversation and messages to database.

        Args:
            user_message: User's message text
            assistant_response: Assistant's response text
            conversation_id: Existing conversation ID or None
            user_id: User ID
            retrieved_document_ids: List of document IDs used for context

        Returns:
            Conversation ID (new or existing)
        """
        try:
            if not self.supabase or not user_id:
                logger.warning("Skipping conversation save - no Supabase or user_id")
                return conversation_id or str(uuid4())

            # Create new conversation if needed
            if not conversation_id:
                conversation_data = {
                    "user_id": user_id,
                    "title": user_message[:100],  # Use first 100 chars as title
                    "created_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat(),
                    "metadata": {}
                }

                result = self.supabase.table('chat_conversations').insert(conversation_data).execute()

                if result.data and len(result.data) > 0:
                    conversation_id = result.data[0]['id']
                    logger.info(f"Created new conversation: {conversation_id}")
                else:
                    logger.error("Failed to create conversation")
                    return str(uuid4())

            # Save user message
            user_message_data = {
                "conversation_id": conversation_id,
                "role": "user",
                "content": user_message,
                "retrieved_document_ids": [],
                "created_at": datetime.utcnow().isoformat()
            }
            self.supabase.table('chat_messages').insert(user_message_data).execute()

            # Sanitize document IDs to ensure valid UUIDs for PostgreSQL uuid[] column
            import uuid as _uuid
            valid_doc_uuids = []
            for did in (retrieved_document_ids or []):
                try:
                    valid_doc_uuids.append(str(_uuid.UUID(str(did))))
                except (ValueError, AttributeError):
                    pass

            # Save assistant message
            assistant_message_data = {
                "conversation_id": conversation_id,
                "role": "assistant",
                "content": assistant_response,
                "retrieved_document_ids": valid_doc_uuids,
                "created_at": datetime.utcnow().isoformat()
            }
            self.supabase.table('chat_messages').insert(assistant_message_data).execute()

            logger.info(f"Saved messages to conversation {conversation_id}")

            return conversation_id

        except Exception as e:
            logger.error(f"Error saving conversation: {e}")
            # Return a valid ID even on error
            return conversation_id if conversation_id else str(uuid4())


def get_chat_service() -> ChatService:
    """Factory function to get ChatService instance."""
    return ChatService()

