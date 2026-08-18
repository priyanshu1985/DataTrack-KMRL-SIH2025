"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useDocumentUpdates } from "@/hooks/use-sse";
import { analyticsAPI } from "@/lib/api-service";
import { useLanguage } from "@/contexts/language-context";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  CheckCircle,
  Clock,
  FileText,
  FolderOpen,
  Layers,
  Search,
  Sparkles,
  TrendingUp,
  Upload,
  Wifi,
  WifiOff,
  Zap
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Area, AreaChart } from "recharts";
import { toast } from "sonner";

// Health Status Component
function HealthStatusBadge() {
  const [healthStatus, setHealthStatus] = useState<{
    status: 'healthy' | 'degraded' | 'down';
    message?: string;
    lastChecked?: string;
  }>({ status: 'down' });

  const checkHealth = async () => {
    try {
      // Prefer calling getHealth if the API exposes it, otherwise fall back to a lightweight processing stats call
      const getHealthFn = (analyticsAPI as { getHealth?: () => Promise<any> }).getHealth;
      if (typeof getHealthFn === 'function') {
        const response = await getHealthFn();
        if (response?.success) {
          setHealthStatus({
            status: 'healthy',
            message: response.data?.message || 'All systems operational',
            lastChecked: new Date().toISOString()
          });
        } else {
          setHealthStatus({
            status: 'degraded',
            message: 'Partial system availability',
            lastChecked: new Date().toISOString()
          });
        }
      } else {
        // Fallback: if getHealth is not available, call getProcessingStats to verify backend reachability
        const response = await analyticsAPI.getProcessingStats();
        if (response) {
          setHealthStatus({
            status: 'healthy',
            message: 'Services reachable (fallback check)',
            lastChecked: new Date().toISOString()
          });
        } else {
          setHealthStatus({
            status: 'degraded',
            message: 'Partial system availability',
            lastChecked: new Date().toISOString()
          });
        }
      }
    } catch (error) {
      console.error('Health check failed:', error);
      setHealthStatus({
        status: 'down',
        message: 'Backend services unavailable',
        lastChecked: new Date().toISOString()
      });
    }
  };

  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 30000); // Check every 30 seconds
    return () => clearInterval(interval);
  }, []);

  const getHealthIcon = () => {
    switch (healthStatus.status) {
      case 'healthy':
        return <Wifi className="h-3 w-3" />;
      case 'degraded':
        return <AlertCircle className="h-3 w-3" />;
      case 'down':
        return <WifiOff className="h-3 w-3" />;
    }
  };

  const getHealthVariant = (): "default" | "secondary" | "destructive" | "outline" => {
    switch (healthStatus.status) {
      case 'healthy':
        return 'default';
      case 'degraded':
        return 'secondary';
      case 'down':
        return 'destructive';
      default:
        return 'outline';
    }
  };

  return (
    <Badge
      variant={getHealthVariant()}
      className="gap-1.5 text-xs px-3 py-1 rounded-full shadow-sm"
      title={`${healthStatus.message} • Last checked: ${healthStatus.lastChecked ? new Date(healthStatus.lastChecked).toLocaleTimeString() : 'Never'}`}
    >
      {getHealthIcon()}
      <span className="font-medium">
        {healthStatus.status === 'healthy' ? 'Online' :
          healthStatus.status === 'degraded' ? 'Limited' : 'Offline'}
      </span>
    </Badge>
  );
}

const DashboardPage = () => {
  const router = useRouter();
  const { t } = useLanguage();

  // Real-time state - initialize as null to show loading
  const [documents, setDocuments] = useState<any[] | null>(null);
  const [stats, setStats] = useState({
    totalDocuments: 0,
    pendingApprovals: 0,
    processing: 0,
    completedToday: 0,
    failed: 0
  });
  const [categoryDistribution, setCategoryDistribution] = useState<any[]>([]);
  const [recentDocuments, setRecentDocuments] = useState<any[]>([]);
  const [priorityAlerts, setPriorityAlerts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Use SSE for real-time updates
  const { isConnected } = useDocumentUpdates();

  // Track processing documents from SSE or initialize empty
  const processingDocuments = documents?.filter(doc => doc.status === 'PROCESSING') ?? [];

  const documentStats = [
    { name: "Jan", value: 120 },
    { name: "Feb", value: 150 },
    { name: "Mar", value: 180 },
    { name: "Apr", value: 220 },
    { name: "May", value: 190 },
    { name: "Jun", value: 250 },
  ];

  // Map category distribution to chart format
  const complianceData = categoryDistribution.map((cat: any) => ({
    name: cat.category || 'Unknown',
    value: cat.count || 0,
    color: getColorForCategory(cat.category)
  }));

  // Helper to get consistent colors for categories
  function getColorForCategory(category: string): string {
    const colorMap: Record<string, string> = {
      'Invoice': 'hsl(var(--primary))',
      'Contract': 'hsl(var(--success))',
      'Report': 'hsl(var(--warning))',
      'Letter': 'hsl(var(--info))',
      'Other': 'hsl(var(--muted))'
    };
    return colorMap[category] || 'hsl(var(--accent))';
  }

  // Fetch real dashboard data
  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        setLoading(true);
        setError(null);

        const dashboardData = await analyticsAPI.getDashboardStats();

        // Update stats
        setStats({
          totalDocuments: dashboardData.total_documents || 0,
          pendingApprovals: dashboardData.pending_approvals || 0,
          processing: dashboardData.processing_count || 0,
          completedToday: dashboardData.completed_today || 0,
          failed: dashboardData.failed_count || 0
        });

        // Update category distribution
        setCategoryDistribution(dashboardData.category_distribution || []);

        // Update recent documents
        setRecentDocuments(dashboardData.recent_documents || []);

        // Update priority alerts
        setPriorityAlerts(dashboardData.priority_alerts || []);

      } catch (err) {
        console.error('Failed to fetch dashboard data:', err);
        const errorMessage = err instanceof Error ? err.message : 'Failed to load dashboard data';
        setError(errorMessage);
        toast.error(t('dashboard.loadFailed'), {
          description: errorMessage
        });
      } finally {
        setLoading(false);
      }
    };

    fetchDashboardData();
  }, []);

  // Update stats when SSE documents change
  useEffect(() => {
    if (documents && documents.length > 0) {
      const processingCount = processingDocuments.length;
      const completedTodayCount = documents.filter(doc =>
        doc.created_at && new Date(doc.created_at).toDateString() === new Date().toDateString()
      ).length;

      setStats(prev => ({
        ...prev,
        processing: processingCount,
        completedToday: completedTodayCount,
        totalDocuments: documents.length
      }));
    }
  }, [documents, processingDocuments]);

  return (
    <div className="space-y-6 lg:space-y-8">
      {/* Header */}
      <div className="flex flex-col gap-4 lg:gap-6 lg:flex-row lg:items-center lg:justify-between">
        <div className="space-y-2">
          <div className="flex items-center gap-2 flex-wrap">
            <HealthStatusBadge />
            {isConnected && (
              <Badge variant="outline" className="gap-1.5 bg-background/50 backdrop-blur-sm text-xs">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-green-500"></span>
                </span>
                <span className="hidden sm:inline">{t('dashboard.liveUpdates')}</span>
                <span className="sm:hidden">Live</span>
              </Badge>
            )}
          </div>
          <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight">
            {t('page.dashboard.title')}
          </h1>
          <p className="text-sm sm:text-base text-muted-foreground">
            {t('page.dashboard.overview')}
          </p>
        </div>
        
        <div className="flex gap-2 sm:gap-3">
          <Button onClick={() => router.push("/upload")} size="default" className="gap-2 shadow-lg shadow-primary/25 hover:shadow-xl hover:shadow-primary/30 transition-all sm:size-lg flex-1 sm:flex-none">
            <Upload className="h-4 w-4" />
            <span className="hidden sm:inline">{t('page.upload.title')}</span>
            <span className="sm:hidden">Upload</span>
          </Button>
          <Button variant="outline" size="default" onClick={() => router.push("/search")} className="gap-2 sm:size-lg flex-1 sm:flex-none">
            <Search className="h-4 w-4" />
            <span className="hidden sm:inline">{t('common.search')}</span>
            <span className="sm:hidden">Search</span>
          </Button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-3 sm:gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="relative overflow-hidden group hover:shadow-lg transition-all duration-300 border-l-4 border-l-primary">
          <div className="absolute top-0 right-0 w-20 h-20 bg-primary/5 rounded-full blur-2xl group-hover:bg-primary/10 transition-colors" />
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">{t('page.dashboard.totalDocuments')}</CardTitle>
            <div className="p-2 rounded-lg bg-primary/10">
              <FileText className="h-4 w-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold tracking-tight">
              {loading ? (
                <div className="h-9 w-20 bg-muted animate-pulse rounded" />
              ) : (
                stats.totalDocuments.toLocaleString()
              )}
            </div>
            <div className="flex items-center gap-1 mt-2">
              <div className="flex items-center text-xs text-green-600 dark:text-green-400 font-medium">
                <ArrowUpRight className="h-3 w-3" />
                +{documents?.length ?? 0}
              </div>
              <span className="text-xs text-muted-foreground">{t('dashboard.recentlyProcessed')}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="relative overflow-hidden group hover:shadow-lg transition-all duration-300 border-l-4 border-l-amber-500">
          <div className="absolute top-0 right-0 w-20 h-20 bg-amber-500/5 rounded-full blur-2xl group-hover:bg-amber-500/10 transition-colors" />
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">{t('status.processing')}</CardTitle>
            <div className="p-2 rounded-lg bg-amber-500/10">
              <Clock className="h-4 w-4 text-amber-500" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold tracking-tight">
              {loading ? (
                <div className="h-9 w-12 bg-muted animate-pulse rounded" />
              ) : (
                stats.processing
              )}
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              {stats.failed > 0 ? (
                <span className="text-red-500 font-medium">{stats.failed} {t('status.failed').toLowerCase()}</span>
              ) : (
                t('dashboard.documentsPending')
              )}
            </p>
          </CardContent>
        </Card>

        <Card className="relative overflow-hidden group hover:shadow-lg transition-all duration-300 border-l-4 border-l-orange-500">
          <div className="absolute top-0 right-0 w-20 h-20 bg-orange-500/5 rounded-full blur-2xl group-hover:bg-orange-500/10 transition-colors" />
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">{t('page.dashboard.pendingReview')}</CardTitle>
            <div className="p-2 rounded-lg bg-orange-500/10">
              <AlertTriangle className="h-4 w-4 text-orange-500" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold tracking-tight">
              {loading ? (
                <div className="h-9 w-12 bg-muted animate-pulse rounded" />
              ) : (
                stats.pendingApprovals
              )}
            </div>
            <p className="text-xs text-muted-foreground mt-2">{t('dashboard.requiresAttention')}</p>
          </CardContent>
        </Card>

        <Card className="relative overflow-hidden group hover:shadow-lg transition-all duration-300 border-l-4 border-l-green-500">
          <div className="absolute top-0 right-0 w-20 h-20 bg-green-500/5 rounded-full blur-2xl group-hover:bg-green-500/10 transition-colors" />
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">{t('status.completed')}</CardTitle>
            <div className="p-2 rounded-lg bg-green-500/10">
              <CheckCircle className="h-4 w-4 text-green-500" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold tracking-tight">
              {loading ? (
                <div className="h-9 w-12 bg-muted animate-pulse rounded" />
              ) : (
                stats.completedToday
              )}
            </div>
            <div className="flex items-center gap-1 mt-2">
              <div className="flex items-center text-xs text-green-600 dark:text-green-400 font-medium">
                <TrendingUp className="h-3 w-3" />
                +8
              </div>
              <span className="text-xs text-muted-foreground">{t('dashboard.fromYesterday')}</span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts and Analytics */}
      <Tabs defaultValue="overview" className="space-y-4 lg:space-y-6">
        <TabsList className="bg-muted/50 p-1 rounded-xl w-full sm:w-auto grid grid-cols-3 sm:inline-flex">
          <TabsTrigger value="overview" className="rounded-lg data-[state=active]:bg-background data-[state=active]:shadow-sm text-xs sm:text-sm">
            <Layers className="h-4 w-4 sm:mr-2" />
            <span className="hidden sm:inline">{t('tab.overview')}</span>
          </TabsTrigger>
          <TabsTrigger value="compliance" className="rounded-lg data-[state=active]:bg-background data-[state=active]:shadow-sm text-xs sm:text-sm">
            <AlertCircle className="h-4 w-4 sm:mr-2" />
            <span className="hidden sm:inline">{t('tab.compliance')}</span>
          </TabsTrigger>
          <TabsTrigger value="activity" className="rounded-lg data-[state=active]:bg-background data-[state=active]:shadow-sm text-xs sm:text-sm">
            <Zap className="h-4 w-4 sm:mr-2" />
            <span className="hidden sm:inline">{t('tab.activity')}</span>
          </TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4 lg:space-y-6">
          <div className="grid gap-4 lg:gap-6 grid-cols-1 lg:grid-cols-2">
            <Card className="overflow-hidden">
              <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 sm:gap-0">
                  <div className="space-y-1">
                    <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                      <TrendingUp className="h-4 w-4 sm:h-5 sm:w-5 text-primary" />
                      {t('dashboard.uploadTrends')}
                    </CardTitle>
                    <CardDescription className="text-xs sm:text-sm">{t('dashboard.processingVolume')}</CardDescription>
                  </div>
                  <Badge variant="outline" className="font-normal text-xs self-start sm:self-auto">{t('dashboard.last6Months')}</Badge>
                </div>
              </CardHeader>
              <CardContent className="pt-4 lg:pt-6 px-2 sm:px-6">
                <ResponsiveContainer width="100%" height={250} className="sm:h-[300px]">
                  <AreaChart data={documentStats}>
                    <defs>
                      <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                    <XAxis dataKey="name" className="text-xs" />
                    <YAxis className="text-xs" />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: 'hsl(var(--background))', 
                        border: '1px solid hsl(var(--border))',
                        borderRadius: '8px',
                        boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)'
                      }} 
                    />
                    <Area 
                      type="monotone" 
                      dataKey="value" 
                      stroke="hsl(var(--primary))" 
                      strokeWidth={2}
                      fill="url(#colorValue)"
                      dot={{ fill: 'hsl(var(--primary))', strokeWidth: 2, r: 4 }}
                      activeDot={{ r: 6, strokeWidth: 0 }}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card className="overflow-hidden">
              <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
                <div className="flex items-center justify-between">
                  <div className="space-y-1">
                    <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                      <FolderOpen className="h-4 w-4 sm:h-5 sm:w-5 text-primary" />
                      {t('dashboard.categoryDistribution')}
                    </CardTitle>
                    <CardDescription className="text-xs sm:text-sm">{t('dashboard.documentsByCategory')}</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="pt-4 lg:pt-6 px-2 sm:px-6">
                {loading ? (
                  <div className="h-[300px] flex items-center justify-center">
                    <div className="flex flex-col items-center gap-3">
                      <div className="w-12 h-12 border-4 border-primary/30 border-t-primary rounded-full animate-spin" />
                      <span className="text-sm text-muted-foreground">Loading data...</span>
                    </div>
                  </div>
                ) : complianceData.length === 0 ? (
                  <div className="h-[300px] flex items-center justify-center">
                    <div className="text-center">
                      <FolderOpen className="h-12 w-12 text-muted-foreground/50 mx-auto mb-3" />
                      <p className="text-muted-foreground">No category data available</p>
                    </div>
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height={300}>
                    <PieChart>
                      <Pie
                        data={complianceData}
                        dataKey="value"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        innerRadius={70}
                        outerRadius={110}
                        paddingAngle={2}
                        label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                        labelLine={{ stroke: 'hsl(var(--muted-foreground))', strokeWidth: 1 }}
                        animationBegin={0}
                        animationDuration={800}
                        animationEasing="ease-out"
                      >
                        {complianceData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} className="stroke-background stroke-2" />
                        ))}
                      </Pie>
                      <Tooltip 
                        contentStyle={{ 
                          backgroundColor: 'hsl(var(--background))', 
                          border: '1px solid hsl(var(--border))',
                          borderRadius: '8px'
                        }} 
                      />
                    </PieChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="compliance" className="space-y-4 lg:space-y-6">
          <div className="grid gap-4 lg:gap-6 grid-cols-1 lg:grid-cols-2">
            <Card className="overflow-hidden">
              <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
                <div className="flex items-center justify-between">
                  <div className="space-y-1">
                    <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                      <AlertTriangle className="h-4 w-4 sm:h-5 sm:w-5 text-orange-500" />
                      {t('dashboard.priorityAlerts')}
                    </CardTitle>
                    <CardDescription className="text-xs sm:text-sm">{t('dashboard.highPriorityDocs')}</CardDescription>
                  </div>
                  <Button variant="ghost" size="sm" className="text-primary text-xs sm:text-sm hidden sm:flex">
                    {t('dashboard.viewAll')} <ArrowRight className="h-4 w-4 ml-1" />
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                {loading ? (
                  <div className="p-6 space-y-3">
                    {[1, 2, 3].map((i) => (
                      <div key={i} className="h-16 bg-muted animate-pulse rounded-lg" />
                    ))}
                  </div>
                ) : priorityAlerts.length === 0 ? (
                  <div className="p-8 text-center">
                    <CheckCircle className="h-12 w-12 text-green-500/50 mx-auto mb-3" />
                    <p className="text-muted-foreground">No priority alerts</p>
                    <p className="text-xs text-muted-foreground mt-1">All documents are up to date</p>
                  </div>
                ) : (
                  <div className="divide-y">
                    {priorityAlerts.slice(0, 3).map((alert, index) => (
                      <div key={index} className="flex items-center justify-between p-3 sm:p-4 hover:bg-muted/50 transition-colors cursor-pointer">
                        <div className="flex items-center gap-2 sm:gap-4 flex-1 min-w-0">
                          <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-full bg-orange-500/10 flex items-center justify-center flex-shrink-0">
                            <FolderOpen className="h-4 w-4 sm:h-5 sm:w-5 text-orange-500" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <p className="font-medium text-sm sm:text-base truncate">{alert.title || alert.filename || t('dashboard.unknown')}</p>
                            <p className="text-xs text-muted-foreground">{t('dashboard.priorityScore')}: {alert.priority_score}/10</p>
                          </div>
                        </div>
                        <Badge className="bg-red-500/10 text-red-600 hover:bg-red-500/20 border-red-500/20 text-xs flex-shrink-0">
                          {t('dashboard.urgent')}
                        </Badge>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card className="overflow-hidden">
              <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
                <div className="flex items-center justify-between">
                  <div className="space-y-1">
                    <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                      <AlertCircle className="h-4 w-4 sm:h-5 sm:w-5 text-blue-500" />
                      {t('dashboard.recentAlerts')}
                    </CardTitle>
                    <CardDescription className="text-xs sm:text-sm">{t('dashboard.systemNotifications')}</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <div className="divide-y">
                  {[
                    { icon: AlertTriangle, message: `3 ${t('dashboard.requireReview')}`, type: "warning", time: `2 ${t('dashboard.minAgo')}` },
                    { icon: CheckCircle, message: t('dashboard.backupCompleted'), type: "success", time: `15 ${t('dashboard.minAgo')}` },
                    { icon: Clock, message: `${t('dashboard.scheduledMaintenance')} 2 ${t('dashboard.hours')}`, type: "info", time: `1 ${t('dashboard.hourAgo')}` },
                  ].map((alert, index) => (
                    <div key={index} className="flex items-center gap-3 sm:gap-4 p-3 sm:p-4 hover:bg-muted/50 transition-colors cursor-pointer">
                      <div className={`w-8 h-8 sm:w-10 sm:h-10 rounded-full flex items-center justify-center flex-shrink-0 ${
                        alert.type === "warning" ? "bg-amber-500/10" :
                        alert.type === "success" ? "bg-green-500/10" : "bg-blue-500/10"
                      }`}>
                        <alert.icon className={`h-4 w-4 sm:h-5 sm:w-5 ${
                          alert.type === "warning" ? "text-amber-500" :
                          alert.type === "success" ? "text-green-500" : "text-blue-500"
                        }`} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-xs sm:text-sm font-medium">{alert.message}</p>
                        <p className="text-xs text-muted-foreground">{alert.time}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="activity" className="space-y-4 lg:space-y-6">
          <Card className="overflow-hidden">
            <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1">
                    <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                      <FileText className="h-4 w-4 sm:h-5 sm:w-5 text-primary" />
                      {t('dashboard.recentDocuments')}
                    </CardTitle>
                    <CardDescription className="text-xs sm:text-sm">{t('dashboard.latestDocuments')}</CardDescription>
                  </div>
                  <Button variant="ghost" size="sm" className="text-primary text-xs sm:text-sm hidden sm:flex" onClick={() => router.push("/search")}>
                    {t('dashboard.viewAll')} <ArrowRight className="h-4 w-4 ml-1" />
                  </Button>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              {loading ? (
                <div className="p-6 space-y-3">
                  {[1, 2, 3, 4].map((i) => (
                    <div key={i} className="h-16 bg-muted animate-pulse rounded-lg" />
                  ))}
                </div>
              ) : recentDocuments.length === 0 ? (
                <div className="p-12 text-center">
                  <FileText className="h-16 w-16 text-muted-foreground/30 mx-auto mb-4" />
                  <p className="text-lg font-medium text-muted-foreground">No recent documents</p>
                  <p className="text-sm text-muted-foreground mt-1">Upload your first document to get started</p>
                  <Button className="mt-4" onClick={() => router.push("/upload")}>
                    <Upload className="h-4 w-4 mr-2" />
                    Upload Document
                  </Button>
                </div>
              ) : (
                <div className="divide-y">
                  {recentDocuments.map((doc, index) => (
                    <div 
                      key={index} 
                      className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 p-3 sm:p-4 hover:bg-muted/50 cursor-pointer transition-colors group"
                      onClick={() => router.push(`/documents/${doc.id}`)}
                    >
                      <div className="flex items-center gap-3 sm:gap-4 flex-1 min-w-0">
                        <div className="w-10 h-10 sm:w-12 sm:h-12 rounded-xl bg-gradient-to-br from-primary/20 to-primary/5 flex items-center justify-center text-primary font-semibold text-base sm:text-lg flex-shrink-0">
                          {doc.category?.[0] || 'D'}
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="font-medium text-sm sm:text-base group-hover:text-primary transition-colors truncate">
                            {doc.title || doc.filename || 'Untitled Document'}
                          </p>
                          <div className="flex items-center gap-2 text-xs text-muted-foreground mt-1 flex-wrap">
                            <Badge variant="outline" className="font-normal text-xs py-0">
                              {doc.category || 'Unknown'}
                            </Badge>
                            <span className="hidden sm:inline">•</span>
                            <span className="hidden sm:inline">{new Date(doc.created_at).toLocaleString()}</span>
                            <span className="sm:hidden">{new Date(doc.created_at).toLocaleDateString()}</span>
                          </div>
                        </div>
                      </div>
                      <div className="flex items-center gap-3 justify-between sm:justify-end">
                        <Badge 
                          className={`text-xs ${
                            doc.status === 'COMPLETED' 
                              ? 'bg-green-500/10 text-green-600 border-green-500/20' 
                              : doc.status === 'PROCESSING'
                              ? 'bg-amber-500/10 text-amber-600 border-amber-500/20'
                              : 'bg-muted text-muted-foreground'
                          }`}
                        >
                          {doc.status}
                        </Badge>
                        <ArrowRight className="h-4 w-4 text-muted-foreground group-hover:text-primary group-hover:translate-x-1 transition-all" />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default DashboardPage;
