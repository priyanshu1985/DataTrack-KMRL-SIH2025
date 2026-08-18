"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { documentAPI, searchAPI } from "@/lib/api-service";
import {
  Calendar,
  Download,
  Eye,
  FileText,
  Filter,
  FolderOpen,
  Loader2,
  Search,
  Share2,
  User
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { useLanguage } from "@/contexts/language-context";

interface Document {
  id: string;
  title: string;
  filename?: string;
  description?: string;
  category?: string;
  status: "UPLOADING" | "PROCESSING" | "COMPLETED" | "FAILED";
  created_by?: string;
  created_at: string;
  updated_at?: string;
  priority?: number;
  summary?: string;
  mime_type?: string;
  file_size?: number;  // ✅ FIX: Use file_size to match backend schema
  language?: string;
  score?: number;  // For semantic search results
}

const DocumentSearchPage = () => {
  const { t } = useLanguage();
  const [searchQuery, setSearchQuery] = useState("");
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);
  const [totalCount, setTotalCount] = useState(0);

  // ✅ NEW: Proper filter state management
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [selectedStatuses, setSelectedStatuses] = useState<string[]>([]);
  const [selectedFileTypes, setSelectedFileTypes] = useState<string[]>([]);
  const [selectedDateRange, setSelectedDateRange] = useState<string>("");
  const [sortBy, setSortBy] = useState<string>("date");

  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);
  const router = useRouter();

  // Load documents from API with semantic search support
  const loadDocuments = async (query?: string, page = 1) => {
    try {
      setLoading(true);
      let result;

      if (query && query.trim().length > 0) {
        // ✅ FIX: Use correct semantic search endpoint with auth
        result = await searchAPI.semanticSearch(query.trim(), {
          top_k: 20,
          filters: {
            ...(selectedCategories.length > 0 && { category: selectedCategories }),
            ...(selectedStatuses.length > 0 && { status: selectedStatuses }),
          },
          include_metadata: true
        });

        if (result.success && result.data) {
          // Transform semantic search results to match document interface
          const searchResults = result.data.results || [];

          // Map search results to documents (results contain document_id and metadata)
          const docs = searchResults.map((r: any) => ({
            id: r.document_id || r.id,
            title: r.metadata?.title || r.metadata?.filename || 'Untitled',
            filename: r.metadata?.filename || '',
            category: r.metadata?.category,
            status: r.metadata?.status || 'COMPLETED',
            created_at: r.metadata?.created_at || new Date().toISOString(),
            created_by: r.metadata?.created_by,
            priority: r.metadata?.priority,
            summary: r.metadata?.text_preview || r.snippet,
            mime_type: r.metadata?.content_type,
            file_size: r.metadata?.file_size,  // ✅ FIX: Use file_size
            language: r.metadata?.language,
            score: r.score // Semantic similarity score
          }));

          setDocuments(docs);
          setTotalCount(docs.length);
          setCurrentPage(page);

          toast.success(`Semantic search completed`, {
            description: `Found ${docs.length} relevant documents`
          });
        }
      } else {
        // ✅ ENHANCED: Regular document listing with all filters
        const dateFilter = getDateRangeFilter(selectedDateRange);

        result = await documentAPI.listDocuments({
          page,
          page_size: pageSize,
          category: selectedCategories.length === 1 ? selectedCategories[0] : undefined,
          status: selectedStatuses.length === 1 ? selectedStatuses[0] : undefined,
          query: undefined, // No text query for browsing
          sort_by: sortBy === 'date' ? 'created_at' : sortBy === 'priority' ? 'priority' : 'title',
          sort_order: 'desc',
          ...dateFilter
        });

        if (result.success && result.data) {
          setDocuments(result.data.documents || result.data);
          setTotalCount(result.data.total || result.data.length);
          setCurrentPage(page);
        }
      }

      if (!result.success) {
        throw new Error(result.message || 'Failed to load documents');
      }

    } catch (error) {
      console.error('Error loading documents:', error);
      toast.error('Search failed', {
        description: 'Please check your connection and try again'
      });

      // Fallback to empty state for clean UX
      setDocuments([]);
      setTotalCount(0);
    } finally {
      setLoading(false);
    }
  };

  // ✅ NEW: Helper to convert date range selection to API params
  const getDateRangeFilter = (range: string) => {
    const now = new Date();
    const filters: any = {};

    switch (range) {
      case 'today':
        filters.date_from = new Date(now.setHours(0, 0, 0, 0)).toISOString();
        break;
      case 'week':
        const weekAgo = new Date(now.setDate(now.getDate() - 7));
        filters.date_from = weekAgo.toISOString();
        break;
      case 'month':
        const monthAgo = new Date(now.setMonth(now.getMonth() - 1));
        filters.date_from = monthAgo.toISOString();
        break;
      case 'quarter':
        const quarterAgo = new Date(now.setMonth(now.getMonth() - 3));
        filters.date_from = quarterAgo.toISOString();
        break;
      case 'year':
        const yearAgo = new Date(now.setFullYear(now.getFullYear() - 1));
        filters.date_from = yearAgo.toISOString();
        break;
    }

    return filters;
  };



  const handleSearchChange = (value: string) => {
    setSearchQuery(value);
  };

  // Initial load and search effect
  useEffect(() => {
    loadDocuments();
  }, []);

  // Debounced search effect
  useEffect(() => {
    const timer = setTimeout(() => {
      if (searchQuery.length >= 3 || searchQuery.length === 0) {
        loadDocuments(searchQuery.length > 0 ? searchQuery : undefined, 1); // Reset to page 1 on new search
      }
    }, 500);
    return () => clearTimeout(timer);
  }, [searchQuery, selectedCategories, selectedStatuses, selectedDateRange, sortBy]); // ✅ FIX: Re-search when filters change

  // Use documents from API directly
  const filteredDocuments = documents;

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "COMPLETED":
        return <Badge className="bg-success/10 text-success border-success/20 text-xs">Completed</Badge>;
      case "PROCESSING":
        return <Badge className="bg-primary/10 text-primary border-primary/20 text-xs">Processing</Badge>;
      case "UPLOADING":
        return <Badge variant="secondary" className="text-xs">Uploading</Badge>;
      case "FAILED":
        return <Badge variant="destructive" className="text-xs">Failed</Badge>;
      default:
        return <Badge variant="secondary" className="text-xs">{status}</Badge>;
    }
  };

  // Helper function to format file size
  const formatFileSize = (bytes?: number) => {
    if (!bytes || bytes === 0) return 'Unknown';

    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));

    // Prevent array index out of bounds
    const sizeIndex = Math.min(i, sizes.length - 1);
    const formattedSize = Math.round((bytes / Math.pow(k, sizeIndex)) * 100) / 100;

    return `${formattedSize} ${sizes[sizeIndex]}`;
  };

  // Helper function to format date
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold text-foreground">Document Search & Browse</h1>
          <p className="text-muted-foreground">Find and manage your documents efficiently</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Export Results
          </Button>
          <Button>
            <Filter className="h-4 w-4 mr-2" />
            Advanced Filter
          </Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-4">
        {/* Filters Sidebar */}
        <div className="space-y-4">

          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Filters</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Category Filter */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">Category</Label>
                <div className="space-y-2">
                  {["SAFETY", "ENGINEERING", "FINANCIAL", "REGULATORY", "HR", "OPERATIONAL", "MAINTENANCE"].map((category) => (
                    <div key={category} className="flex items-center space-x-2">
                      <Checkbox
                        id={category}
                        checked={selectedCategories.includes(category)}
                        onCheckedChange={(checked) => {
                          if (checked) {
                            setSelectedCategories([...selectedCategories, category]);
                          } else {
                            setSelectedCategories(selectedCategories.filter(c => c !== category));
                          }
                        }}
                      />
                      <Label htmlFor={category} className="text-sm cursor-pointer">{category}</Label>
                    </div>
                  ))}
                </div>
              </div>

              <Separator />

              {/* File Type Filter */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">File Type</Label>
                <div className="space-y-2">
                  {["PDF", "DOCX", "XLSX", "PPTX", "TXT"].map((type) => (
                    <div key={type} className="flex items-center space-x-2">
                      <Checkbox id={type} />
                      <Label htmlFor={type} className="text-sm">{type}</Label>
                    </div>
                  ))}
                </div>
              </div>

              <Separator />

              {/* Status Filter */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">Status</Label>
                <div className="space-y-2">
                  {["COMPLETED", "PROCESSING", "UPLOADING", "FAILED"].map((status) => (
                    <div key={status} className="flex items-center space-x-2">
                      <Checkbox
                        id={status}
                        checked={selectedStatuses.includes(status)}
                        onCheckedChange={(checked) => {
                          if (checked) {
                            setSelectedStatuses([...selectedStatuses, status]);
                          } else {
                            setSelectedStatuses(selectedStatuses.filter(s => s !== status));
                          }
                        }}
                      />
                      <Label htmlFor={status} className="text-sm cursor-pointer">{status}</Label>
                    </div>
                  ))}
                </div>
              </div>

              <Separator />

              {/* Date Range */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">Upload Date</Label>
                <Select value={selectedDateRange} onValueChange={setSelectedDateRange}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select range" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="today">Today</SelectItem>
                    <SelectItem value="week">This Week</SelectItem>
                    <SelectItem value="month">This Month</SelectItem>
                    <SelectItem value="quarter">This Quarter</SelectItem>
                    <SelectItem value="year">This Year</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Quick Stats */}
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Quick Stats</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Total Documents</span>
                <span className="text-sm font-medium">{totalCount}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Current Results</span>
                <span className="text-sm font-medium">{filteredDocuments.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Completed</span>
                <span className="text-sm font-medium text-success">
                  {documents.filter(d => d.status === 'COMPLETED').length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Processing</span>
                <span className="text-sm font-medium text-primary">
                  {documents.filter(d => d.status === 'PROCESSING').length}
                </span>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main Content */}
        <div className="lg:col-span-3 space-y-4">
          {/* Search Bar */}
          <Card>
            <CardContent className="p-4">
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                  <Input
                    placeholder="Search documents by title, category, or content..."
                    value={searchQuery}
                    onChange={(e) => handleSearchChange(e.target.value)}
                    className="pl-10"
                  />
                </div>
                <Select value={sortBy} onValueChange={setSortBy}>
                  <SelectTrigger className="w-32">
                    <SelectValue placeholder="Sort by" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="date">Date</SelectItem>
                    <SelectItem value="title">Title</SelectItem>
                    <SelectItem value="category">Category</SelectItem>
                    <SelectItem value="priority">Priority</SelectItem>
                    <SelectItem value="status">Status</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Search Results */}
          <Tabs defaultValue="grid" className="space-y-4">
            <div className="flex justify-between items-center">
              <TabsList>
                <TabsTrigger value="grid">Grid View</TabsTrigger>
                <TabsTrigger value="list">List View</TabsTrigger>
              </TabsList>
              <div className="flex items-center gap-2">
                {loading && <Loader2 className="h-4 w-4 animate-spin" />}
                <p className="text-sm text-muted-foreground">
                  {loading ? 'Loading...' : `Showing ${filteredDocuments.length} of ${totalCount} documents`}
                </p>
              </div>
            </div>

            <TabsContent value="grid">
              {filteredDocuments.length === 0 && !loading && (
                <div className="text-center py-8">
                  <p className="text-muted-foreground mb-2">No documents found{searchQuery ? ` for "${searchQuery}"` : ''}</p>
                  <p className="text-sm text-muted-foreground">{searchQuery ? 'Try different keywords or check your spelling' : 'Upload some documents to get started'}</p>
                </div>
              )}
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {filteredDocuments.map((document) => (
                  <Card key={document.id} className="cursor-pointer hover:shadow-lg transition-all duration-200 flex flex-col h-[320px]">
                    <CardHeader className="pb-3">
                      {/* Status and Semantic Score */}
                      <div className="flex justify-between items-start mb-2">
                        <div className="flex items-center gap-2">
                          <div className="w-8 h-8 bg-primary/10 rounded-lg flex items-center justify-center">
                            <FileText className="h-4 w-4 text-primary" />
                          </div>
                          <Badge variant="outline" className="text-xs">
                            {document.mime_type?.toUpperCase() || 'PDF'}
                          </Badge>
                        </div>
                        <div className="flex flex-col gap-1 items-end">
                          {getStatusBadge(document.status)}
                        </div>
                      </div>

                      {/* Document Title */}
                      <CardTitle className="text-sm font-medium line-clamp-2 leading-snug">
                        {document.title || document.filename || 'Untitled Document'}
                      </CardTitle>

                      {/* Document Description */}
                      {document.description && (
                        <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                          {document.description}
                        </p>
                      )}
                    </CardHeader>

                    <CardContent className="flex-1 flex flex-col justify-between p-4 pt-0">
                      <div className="space-y-3">
                        {/* Category and Language */}
                        <div className="space-y-1 text-xs text-muted-foreground">
                          <div className="flex items-center gap-2">
                            <FolderOpen className="h-3 w-3" />
                            <span className="truncate">{document.category || 'General'}</span>
                          </div>
                          <div className="flex items-center gap-2">
                            <User className="h-3 w-3" />
                            <span className="truncate">{document.language || 'EN'}</span>
                          </div>
                        </div>

                        {/* Priority and Summary */}
                        <div className="flex flex-wrap gap-1 min-h-[20px]">
                          {document.priority && document.priority > 7 && (
                            <Badge variant="outline" className="text-xs border-warning/30 text-warning">
                              High Priority
                            </Badge>
                          )}
                        </div>

                        {/* Date and Size */}
                        <div className="flex items-center justify-between text-xs text-muted-foreground">
                          <div className="flex items-center gap-1">
                            <Calendar className="h-3 w-3" />
                            <span>{formatDate(document.created_at)}</span>
                          </div>
                          <span>{formatFileSize(document.file_size)}</span>
                        </div>

                        {/* Summary */}
                        {document.summary && (
                          <p className="text-xs text-muted-foreground line-clamp-2">
                            {document.summary}
                          </p>
                        )}
                      </div>

                      {/* Action Buttons */}
                      <div className="flex gap-1 mt-4">
                        <Button
                          variant="ghost"
                          size="sm"
                          className="flex-1 text-xs h-8"
                          onClick={() => router.push(`/document/${document.id}`)}
                        >
                          <Eye className="h-3 w-3 mr-1" />
                          View
                        </Button>
                        <Button variant="ghost" size="sm" className="flex-1 text-xs h-8">
                          <Download className="h-3 w-3 mr-1" />
                          Download
                        </Button>
                        <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                          <Share2 className="h-3 w-3" />
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </TabsContent>

            <TabsContent value="list">
              <Card>
                <div className="space-y-0">
                  {filteredDocuments.map((document, index) => (
                    <div key={document.id}>
                      <div className="flex items-center justify-between p-4 hover:bg-muted/50">
                        <div className="flex items-center gap-4 flex-1">
                          <FileText className="h-5 w-5 text-primary" />
                          <div className="flex-1 min-w-0">
                            <h3 className="font-medium truncate">{document.title || document.filename || 'Untitled Document'}</h3>
                            <div className="flex items-center gap-4 text-sm text-muted-foreground mt-1">
                              <span>{document.category || 'General'}</span>
                              <span>•</span>
                              <span>{document.language || 'EN'}</span>
                              <span>•</span>
                              <span>{formatDate(document.created_at)}</span>
                              <span>•</span>
                              <span>{formatFileSize(document.file_size)}</span>
                              {document.priority && document.priority > 7 && (
                                <>
                                  <span>•</span>
                                  <span className="text-warning">High Priority</span>
                                </>
                              )}
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            <Badge variant="outline" className="text-xs">
                              {document.mime_type?.toUpperCase() || 'PDF'}
                            </Badge>
                            {getStatusBadge(document.status)}
                          </div>
                          <div className="flex gap-1">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => router.push(`/document/${document.id}`)}
                            >
                              <Eye className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="sm">
                              <Download className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="sm">
                              <Share2 className="h-4 w-4" />
                            </Button>
                          </div>
                        </div>
                      </div>
                      {index < filteredDocuments.length - 1 && <Separator />}
                    </div>
                  ))}
                </div>
              </Card>
            </TabsContent>
          </Tabs>

          {/* Pagination */}
          <div className="flex items-center justify-between">
            <p className="text-sm text-muted-foreground">
              Page {currentPage} of {Math.ceil(totalCount / pageSize) || 1}
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={currentPage <= 1 || loading}
                onClick={() => {
                  const newPage = currentPage - 1;
                  setCurrentPage(newPage);
                  loadDocuments(searchQuery.length > 0 ? searchQuery : undefined, newPage);
                }}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={currentPage >= Math.ceil(totalCount / pageSize) || loading}
                onClick={() => {
                  const newPage = currentPage + 1;
                  setCurrentPage(newPage);
                  loadDocuments(searchQuery.length > 0 ? searchQuery : undefined, newPage);
                }}
              >
                Next
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DocumentSearchPage;
