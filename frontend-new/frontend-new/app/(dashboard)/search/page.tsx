"use client";

import { useLanguage } from "@/contexts/language-context";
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

          toast.success(t('search.semanticCompleted'), {
            description: t('search.foundDocuments').replace('{count}', docs.length.toString())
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
      toast({
        title: t('search.searchFailed'),
        description: t('search.checkConnection'),
        variant: "destructive",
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
        return <Badge className="bg-success/10 text-success border-success/20 text-xs">{t('status.completed')}</Badge>;
      case "PROCESSING":
        return <Badge className="bg-primary/10 text-primary border-primary/20 text-xs">{t('status.processing')}</Badge>;
      case "UPLOADING":
        return <Badge variant="secondary" className="text-xs">{t('status.uploading')}</Badge>;
      case "FAILED":
        return <Badge variant="destructive" className="text-xs">{t('status.failed')}</Badge>;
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
    <div className="space-y-4 lg:space-y-6">
      <div className="flex flex-col gap-3 lg:gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold text-foreground">{t('page.search.title')}</h1>
          <p className="text-sm sm:text-base lg:text-lg text-muted-foreground">{t('search.findDocuments')}</p>
        </div>
        <div className="flex gap-2">
          <Button variant="govt-outline" size="sm" className="lg:size-default">
            <Download className="h-4 w-4" />
            <span className="hidden sm:inline ml-2">{t('search.exportResults')}</span>
          </Button>
          <Button variant="govt" size="sm" className="lg:size-default lg:hidden">
            <Filter className="h-4 w-4" />
            <span className="ml-2">Filters</span>
          </Button>
        </div>
      </div>

      <div className="grid gap-4 lg:gap-6 lg:grid-cols-4">
        {/* Filters Sidebar - Hidden on mobile */}
        <div className="hidden lg:block space-y-4">

          <Card>
            <CardHeader>
              <CardTitle className="text-sm">{t('common.filter')}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Category Filter */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">{t('search.category')}</Label>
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
                <Label className="text-sm font-medium">{t('search.fileType')}</Label>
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
                <Label className="text-sm font-medium">{t('page.users.status')}</Label>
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
                <Label className="text-sm font-medium">{t('search.uploadDate')}</Label>
                <Select value={selectedDateRange} onValueChange={setSelectedDateRange}>
                  <SelectTrigger>
                    <SelectValue placeholder={t('search.selectRange')} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="today">{t('search.today')}</SelectItem>
                    <SelectItem value="week">{t('search.thisWeek')}</SelectItem>
                    <SelectItem value="month">{t('search.thisMonth')}</SelectItem>
                    <SelectItem value="quarter">{t('search.thisQuarter')}</SelectItem>
                    <SelectItem value="year">{t('search.thisYear')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Quick Stats */}
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">{t('search.quickStats')}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">{t('search.totalDocuments')}</span>
                <span className="text-sm font-medium">{totalCount}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">{t('search.currentResults')}</span>
                <span className="text-sm font-medium">{filteredDocuments.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">{t('status.completed')}</span>
                <span className="text-sm font-medium text-success">
                  {documents.filter(d => d.status === 'COMPLETED').length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">{t('status.processing')}</span>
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
            <CardContent className="p-3 sm:p-4">
              <div className="flex flex-col sm:flex-row gap-2">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                  <Input
                    placeholder={t('search.searchPlaceholder')}
                    value={searchQuery}
                    onChange={(e) => handleSearchChange(e.target.value)}
                    className="pl-10 text-sm"
                  />
                </div>
                <Select value={sortBy} onValueChange={setSortBy}>
                  <SelectTrigger className="w-32">
                    <SelectValue placeholder={t('search.sortBy')} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="date">{t('page.search.date')}</SelectItem>
                    <SelectItem value="title">{t('common.view')}</SelectItem>
                    <SelectItem value="category">{t('search.category')}</SelectItem>
                    <SelectItem value="priority">{t('page.upload.priority')}</SelectItem>
                    <SelectItem value="status">{t('page.users.status')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Search Results */}
          <Tabs defaultValue="grid" className="space-y-4">
            <div className="flex justify-between items-center">
              <TabsList>
                <TabsTrigger value="grid">{t('search.gridView')}</TabsTrigger>
                <TabsTrigger value="list">{t('search.listView')}</TabsTrigger>
              </TabsList>
              <div className="flex items-center gap-2">
                {loading && <Loader2 className="h-4 w-4 animate-spin" />}
                <p className="text-sm text-muted-foreground">
                  {loading ? t('common.loading') : `${t('search.showing')} ${filteredDocuments.length} ${t('common.of')} ${totalCount} ${t('search.documents')}`}
                </p>
              </div>
            </div>

            <TabsContent value="grid">
              {filteredDocuments.length === 0 && !loading && (
                <div className="text-center py-8">
                  <p className="text-muted-foreground mb-2">{t('search.noDocuments')}{searchQuery ? ` for "${searchQuery}"` : ''}</p>
                  <p className="text-sm text-muted-foreground">{searchQuery ? t('search.tryDifferent') : t('search.uploadToStart')}</p>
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
                        {document.title || document.filename || t('search.untitledDocument')}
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
                            <span className="truncate">{document.category || t('common.general')}</span>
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
                              {t('search.highPriority')}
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
                          <Eye className="h-3 w-3 sm:mr-1" />
                          <span className="hidden sm:inline">View</span>
                        </Button>
                        <Button variant="ghost" size="sm" className="flex-1 text-xs h-8">
                          <Download className="h-3 w-3 sm:mr-1" />
                          <span className="hidden sm:inline">Download</span>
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
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between p-3 sm:p-4 hover:bg-muted/50 gap-3">
                        <div className="flex items-center gap-3 sm:gap-4 flex-1 min-w-0">
                          <FileText className="h-4 w-4 sm:h-5 sm:w-5 text-primary flex-shrink-0" />
                          <div className="flex-1 min-w-0">
                            <h3 className="font-medium text-sm sm:text-base truncate">{document.title || document.filename || t('search.untitledDocument')}</h3>
                            <div className="flex items-center gap-2 sm:gap-4 text-xs sm:text-sm text-muted-foreground mt-1 flex-wrap">
                              <span className="truncate">{document.category || t('common.general')}</span>
                              <span className="hidden sm:inline">•</span>
                              <span>{document.language || 'EN'}</span>
                              <span className="hidden sm:inline">•</span>
                              <span className="hidden sm:inline">{formatDate(document.created_at)}</span>
                              <span>•</span>
                              <span>{formatFileSize(document.file_size)}</span>
                              {document.priority && document.priority > 7 && (
                                <>
                                  <span>•</span>
                                  <span className="text-warning">{t('search.highPriority')}</span>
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
              {t('search.page')} {currentPage} {t('common.of')} {Math.ceil(totalCount / pageSize) || 1}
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
                {t('common.previous')}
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
                {t('common.next')}
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DocumentSearchPage;
