"use client";

import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { 
  Bot, 
  User, 
  Send, 
  FileText, 
  MessageSquare,
  Sparkles,
  Filter,
  Trash2,
  History,
  Copy,
  ExternalLink,
  Clock,
  RotateCcw,
  Settings
} from "lucide-react";
import { toast } from "sonner";
import { ChatAPI, ChatMessage, ChatRequest, ChatResponse, ConversationSummary, SourceDocument } from "@/lib/chat-api";
import { cn } from "@/lib/utils";
import { useLanguage } from "@/contexts/language-context";

const RAGChatbotPage = () => {
  const router = useRouter();
  const { t } = useLanguage();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [documentFilters, setDocumentFilters] = useState<{
    category?: string;
    date_from?: string;
    date_to?: string;
  }>({});
  const [showSidebar, setShowSidebar] = useState(true);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Scroll to bottom of messages
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Load conversations on mount
  useEffect(() => {
    loadConversations();
  }, []);

  const loadConversations = async () => {
    try {
      const response = await ChatAPI.getConversations(20, 0);
      setConversations(response.conversations);
    } catch (error) {
      console.error("Failed to load conversations:", error);
    }
  };

  const startNewConversation = () => {
    setMessages([]);
    setCurrentConversationId(null);
    if (inputRef.current) {
      inputRef.current.focus();
    }
  };

  const loadConversation = async (conversationId: string) => {
    try {
      setIsLoading(true);
      const response = await ChatAPI.getConversation(conversationId);
      setMessages(response.messages);
      setCurrentConversationId(conversationId);
    } catch (error) {
      toast.error("Failed to load conversation");
      console.error("Failed to load conversation:", error);
    } finally {
      setIsLoading(false);
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString(),
    };

    // Add user message immediately
    setMessages(prev => [...prev, userMessage]);
    setInputMessage("");
    setIsLoading(true);

    try {
      const request: ChatRequest = {
        message: inputMessage,
        conversation_id: currentConversationId || undefined,
        document_filters: Object.keys(documentFilters).length > 0 ? documentFilters : undefined,
        top_k: 1,  // Show only the most relevant document
      };

      const response: ChatResponse = await ChatAPI.sendMessage(request);

      // Debug: Log the sources received from RAG
      console.log('=== RAG RESPONSE DEBUG ===');
      console.log('Full response:', response);
      if (response.sources && response.sources.length > 0) {
        response.sources.forEach((source, i) => {
          console.log(`Source ${i + 1}:`, {
            document_id: source.document_id,
            filename: source.filename,
            score: source.score
          });
        });
      }

      // Add assistant response
      const assistantMessage: ChatMessage = {
        role: 'assistant',
        content: response.response,
        timestamp: new Date().toISOString(),
        sources: response.sources,
      };

      setMessages(prev => [...prev, assistantMessage]);
      setCurrentConversationId(response.conversation_id);

      // Refresh conversations list if this was a new conversation
      if (!currentConversationId) {
        loadConversations();
      }

    } catch (error: any) {
      toast.error(error.message || "Failed to send message");
      console.error("Failed to send message:", error);
      
      // Remove the user message on error
      setMessages(prev => prev.slice(0, -1));
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    toast.success("Copied to clipboard!");
  };

  const handleDocumentView = (documentId: string, filename: string) => {
    console.log('=== DOCUMENT VIEW DEBUG ===');
    console.log('documentId received:', documentId);
    console.log('filename received:', filename);
    
    // Clean the document ID - remove chunk suffix if present
    const cleanDocumentId = documentId.includes(':chunk:') ? documentId.split(':chunk:')[0] : documentId;
    console.log('Clean document ID:', cleanDocumentId);
    console.log('Navigating to:', `/document/${cleanDocumentId}`);
    
    toast.info(`Opening document: ${filename}`);
    
    // Navigate to document detail page using Next.js router
    router.push(`/document/${cleanDocumentId}`);
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  // Message bubble component
  const MessageBubble = ({ message }: { message: ChatMessage }) => {
    const isUser = message.role === 'user';
    
    return (
      <div className={cn("flex gap-3 max-w-4xl", isUser ? "flex-row-reverse" : "flex-row")}>
        {/* Avatar */}
        <div className={cn(
          "flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center",
          isUser ? "bg-primary text-primary-foreground" : "bg-muted"
        )}>
          {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
        </div>
        
        {/* Message content */}
        <div className={cn("flex-1 space-y-2", isUser ? "items-end" : "items-start")}>
          <div className={cn(
            "rounded-lg px-4 py-2 max-w-3xl",
            isUser 
              ? "bg-primary text-primary-foreground ml-12" 
              : "bg-muted mr-12"
          )}>
            <div className="text-sm whitespace-pre-wrap break-words">
              {message.content}
            </div>
            {message.timestamp && (
              <div className={cn(
                "text-xs mt-1 opacity-70",
                isUser ? "text-right" : "text-left"
              )}>
                {formatTimestamp(message.timestamp)}
              </div>
            )}
          </div>
          
          {/* Document Download Buttons */}
          {message.sources && message.sources.length > 0 && (
            <div className="space-y-2 mr-12">
              <div className="text-sm font-medium text-muted-foreground">View Source Document:</div>
              <div className="flex flex-wrap gap-2">
                {message.sources.map((source, index) => (
                  <Button
                    key={index}
                    variant="outline"
                    size="sm"
                    onClick={() => handleDocumentView(source.document_id, source.filename)}
                    className="inline-flex items-center gap-2 px-3 py-2 bg-blue-50 hover:bg-blue-100 border-blue-200 text-blue-700 hover:text-blue-800 transition-all duration-200 hover:shadow-md"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                    </svg>
                    <span className="truncate max-w-[120px] font-medium">
                      {source.filename}
                    </span>
                    <Badge variant="secondary" className="text-xs bg-blue-200 text-blue-800">
                      {(source.score * 100).toFixed(0)}%
                    </Badge>
                  </Button>
                ))}
              </div>
            </div>
          )}
        </div>
        
        {/* Actions */}
        {!isUser && (
          <div className="flex-shrink-0 flex flex-col gap-1">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => copyToClipboard(message.content)}
            >
              <Copy className="w-3 h-3" />
            </Button>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="flex h-[calc(100vh-4rem)] bg-background">
      {/* Conversations Sidebar */}
      {showSidebar && (
        <div className="w-80 border-r bg-card flex flex-col">
          {/* Header */}
          <div className="p-4 border-b">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-lg flex items-center gap-2">
                <MessageSquare className="w-5 h-5 text-primary" />
                Chat History
              </h2>
              <Button
                variant="outline"
                size="sm"
                onClick={startNewConversation}
              >
                <Sparkles className="w-4 h-4 mr-2" />
                New Chat
              </Button>
            </div>
            
            {/* Filters */}
            <div className="space-y-2">
              <Select
                value={documentFilters.category || "all"}
                onValueChange={(value) => 
                  setDocumentFilters(prev => ({ ...prev, category: value === "all" ? undefined : value }))
                }
              >
                <SelectTrigger className="h-8 text-xs">
                  <SelectValue placeholder="Filter by category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Categories</SelectItem>
                  <SelectItem value="SAFETY">Safety</SelectItem>
                  <SelectItem value="REGULATORY">Regulatory</SelectItem>
                  <SelectItem value="LEGAL">Legal</SelectItem>
                  <SelectItem value="FINANCIAL">Financial</SelectItem>
                  <SelectItem value="ENGINEERING">Engineering</SelectItem>
                  <SelectItem value="OPERATIONAL">Operational</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Conversations List */}
          <ScrollArea className="flex-1">
            <div className="p-2 space-y-1">
              {conversations.map((conv) => (
                <button
                  key={conv.id}
                  onClick={() => loadConversation(conv.id)}
                  className={cn(
                    "w-full text-left p-3 rounded-lg border transition-colors hover:bg-accent",
                    currentConversationId === conv.id ? "bg-accent border-primary" : "border-transparent"
                  )}
                >
                  <div className="font-medium text-sm truncate">{conv.title}</div>
                  <div className="text-xs text-muted-foreground flex items-center gap-2">
                    <Clock className="w-3 h-3" />
                    {new Date(conv.updated_at).toLocaleDateString()}
                    <span>•</span>
                    {conv.message_count} messages
                  </div>
                </button>
              ))}
              {conversations.length === 0 && (
                <div className="text-center p-8 text-muted-foreground">
                  <MessageSquare className="w-12 h-12 mx-auto mb-3 opacity-50" />
                  <p className="text-sm">No conversations yet</p>
                  <p className="text-xs">Start a new chat to begin!</p>
                </div>
              )}
            </div>
          </ScrollArea>
        </div>
      )}

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="border-b bg-card p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowSidebar(!showSidebar)}
              >
                <History className="w-4 h-4" />
              </Button>
              <div>
                <h1 className="font-semibold text-xl flex items-center gap-2">
                  <Bot className="w-6 h-6 text-primary" />
                  DataTrack AI Assistant
                </h1>
                <p className="text-sm text-muted-foreground">
                  Ask questions about your documents using RAG-powered AI
                </p>
              </div>
            </div>
            
            <div className="flex items-center gap-2">
              {Object.keys(documentFilters).length > 0 && (
                <Badge variant="outline" className="text-xs">
                  <Filter className="w-3 h-3 mr-1" />
                  Filtered
                </Badge>
              )}
              <Button
                variant="outline"
                size="sm"
                onClick={() => setDocumentFilters({})}
                disabled={Object.keys(documentFilters).length === 0}
              >
                <RotateCcw className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </div>

        {/* Messages Area */}
        <ScrollArea className="flex-1 p-4">
          <div className="space-y-6 max-w-5xl mx-auto">
            {messages.length === 0 && !isLoading && (
              <div className="text-center py-12">
                <Bot className="w-16 h-16 mx-auto mb-4 text-primary opacity-50" />
                <h3 className="font-semibold text-lg mb-2">Welcome to DataTrack AI</h3>
                <p className="text-muted-foreground mb-6 max-w-md mx-auto">
                  I can help you find information from your uploaded documents. Ask me questions about safety protocols, 
                  regulations, procedures, or any other content in your knowledge base.
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-w-2xl mx-auto">
                  <Card className="p-4 cursor-pointer hover:bg-accent transition-colors" 
                        onClick={() => setInputMessage("What safety protocols are mentioned in recent documents?")}>
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
                        <FileText className="w-4 h-4 text-primary" />
                      </div>
                      <div className="text-left">
                        <div className="font-medium text-sm">Safety Protocols</div>
                        <div className="text-xs text-muted-foreground">Find safety information</div>
                      </div>
                    </div>
                  </Card>
                  <Card className="p-4 cursor-pointer hover:bg-accent transition-colors"
                        onClick={() => setInputMessage("Summarize the latest regulatory requirements")}>
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
                        <FileText className="w-4 h-4 text-primary" />
                      </div>
                      <div className="text-left">
                        <div className="font-medium text-sm">Regulations</div>
                        <div className="text-xs text-muted-foreground">Get regulatory updates</div>
                      </div>
                    </div>
                  </Card>
                </div>
              </div>
            )}
            
            {messages.map((message, index) => (
              <MessageBubble key={index} message={message} />
            ))}
            
            {isLoading && (
              <div className="flex gap-3">
                <div className="flex-shrink-0 w-8 h-8 rounded-full bg-muted flex items-center justify-center">
                  <Bot className="w-4 h-4" />
                </div>
                <div className="bg-muted rounded-lg px-4 py-2">
                  <div className="flex items-center gap-2">
                    <div className="flex space-x-1">
                      <div className="w-2 h-2 bg-current rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                      <div className="w-2 h-2 bg-current rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                      <div className="w-2 h-2 bg-current rounded-full animate-bounce"></div>
                    </div>
                    <span className="text-sm text-muted-foreground">AI is thinking...</span>
                  </div>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>
        </ScrollArea>

        {/* Input Area */}
        <div className="border-t bg-card p-4">
          <div className="max-w-5xl mx-auto">
            <div className="flex gap-2">
              <div className="flex-1 relative">
                <Textarea
                  ref={inputRef}
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Ask a question about your documents..."
                  className="min-h-[60px] max-h-32 pr-12 resize-none"
                  disabled={isLoading}
                />
                <div className="absolute bottom-2 right-2">
                  <Button
                    size="sm"
                    onClick={sendMessage}
                    disabled={!inputMessage.trim() || isLoading}
                  >
                    <Send className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </div>
            <div className="flex items-center justify-between mt-2 text-xs text-muted-foreground">
              <div className="flex items-center gap-4">
                {Object.keys(documentFilters).length > 0 && (
                  <div className="flex items-center gap-1">
                    <Filter className="w-3 h-3" />
                    Filtering: {documentFilters.category || "Custom"}
                  </div>
                )}
                <div>Press Enter to send, Shift+Enter for new line</div>
              </div>
              <div>{inputMessage.length}/5000</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RAGChatbotPage;
