"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useRealtime } from "@/contexts/realtime-context";
import { analyticsAPI } from "@/lib/api-service";
import { useLanguage } from "@/contexts/language-context";
import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle,
  Clock,
  FileText,
  FolderOpen,
  Search,
  TrendingUp,
  Upload,
  Wifi,
  WifiOff
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useMemo } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, XAxis, YAxis } from "recharts";
import { toast } from "sonner";

// Health Status Component (cached via React Query)
function HealthStatusBadge() {
  const { t } = useLanguage();

  const { data: healthStatus } = useQuery({
    queryKey: ['backend-health'],
    queryFn: async () => {
      try {
        const response = await analyticsAPI.getHealth();
        if (response?.success) {
          return {
            status: 'healthy' as const,
            message: response.data?.message || 'All systems operational',
            lastChecked: new Date().toISOString(),
          };
        }
        return {
          status: 'degraded' as const,
          message: 'Partial system availability',
          lastChecked: new Date().toISOString(),
        };
      } catch {
        return {
          status: 'down' as const,
          message: 'Backend services unavailable',
          lastChecked: new Date().toISOString(),
        };
      }
    },
    refetchInterval: 60_000,
    staleTime: 30_000,
  });

  const resolvedStatus: {
    status: 'healthy' | 'degraded' | 'down';
    message: string;
    lastChecked?: string;
  } = healthStatus ?? { status: 'down', message: 'Checking...' };

  const getHealthIcon = () => {
    switch (resolvedStatus.status) {
      case 'healthy':
        return <Wifi className="h-3 w-3" />;
      case 'degraded':
        return <AlertCircle className="h-3 w-3" />;
      case 'down':
        return <WifiOff className="h-3 w-3" />;
    }
  };

  const getHealthVariant = (): "default" | "secondary" | "destructive" | "outline" => {
    switch (resolvedStatus.status) {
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
      className="gap-1 text-xs"
      title={`${resolvedStatus.message} • Last checked: ${resolvedStatus.lastChecked ? new Date(resolvedStatus.lastChecked).toLocaleTimeString() : 'Never'}`}
    >
      {getHealthIcon()}
      {resolvedStatus.status === 'healthy' ? t('dashboard.status.online') :
        resolvedStatus.status === 'degraded' ? t('dashboard.status.limited') : t('dashboard.status.offline')}
    </Badge>
  );
}

function getColorForCategory(category: string): string {
  const normalized = (category || '').toLowerCase();
  const colorMap: Record<string, string> = {
    'invoice': 'hsl(var(--primary))',
    'financial': 'hsl(var(--primary))',
    'contract': 'hsl(var(--success))',
    'legal': 'hsl(var(--success))',
    'safety': 'hsl(var(--destructive))',
    'report': 'hsl(var(--warning))',
    'engineering': 'hsl(var(--warning))',
    'letter': 'hsl(var(--info))',
    'operational': 'hsl(var(--info))',
    'other': 'hsl(var(--muted))',
  };
  return colorMap[normalized] || 'hsl(var(--accent))';
}

const DashboardPage = () => {
  const router = useRouter();
  const { t } = useLanguage();
  const { isConnected, liveDocuments } = useRealtime();

  const {
    data: dashboardData,
    isLoading: loading,
    error: queryError,
  } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: () => analyticsAPI.getDashboardStats(),
  });

  useEffect(() => {
    if (queryError) {
      toast.error('Unable to load dashboard data', {
        description: 'Using default view. Please check your connection.',
      });
    }
  }, [queryError]);

  const stats = useMemo(() => ({
    totalDocuments: dashboardData?.total_documents || 0,
    pendingApprovals: dashboardData?.pending_approvals || 0,
    processing: dashboardData?.processing_count || 0,
    completedToday: dashboardData?.completed_today || 0,
    failed: dashboardData?.failed_count || 0,
  }), [dashboardData]);

  const categoryDistribution: any[] = dashboardData?.category_distribution || [];
  const recentDocuments: any[] = dashboardData?.recent_documents || [];
  const priorityAlerts: any[] = dashboardData?.priority_alerts || [];
  const documents = liveDocuments;

  const documentStats = [
    { name: "Jan", value: 120 },
    { name: "Feb", value: 150 },
    { name: "Mar", value: 180 },
    { name: "Apr", value: 220 },
    { name: "May", value: 190 },
    { name: "Jun", value: 250 },
  ];

  // Map category distribution (supports both { name, value } and { category, count })
  const complianceData: { name: string; value: number; color: string }[] = categoryDistribution.map((cat: any) => {
    const label = cat.category || cat.name || 'Unknown';
    return {
      name: label,
      value: cat.count ?? cat.value ?? 0,
      color: getColorForCategory(label),
    };
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center space-x-4">
          <div>
            <h1 className="text-3xl font-bold text-foreground">{t('dashboard.title')}</h1>
            <p className="text-muted-foreground">{t('dashboard.welcome')}</p>
          </div>
          <HealthStatusBadge />
        </div>
        <div className="flex gap-2">
          {isConnected && (
            <Badge variant="outline" className="gap-1">
              <div className="h-2 w-2 bg-green-500 rounded-full animate-pulse"></div>
              {t('dashboard.liveUpdates')}
            </Badge>
          )}
          <Button onClick={() => router.push("/upload")} className="bg-gradient-primary">
            <Upload className="h-4 w-4 mr-2" />
            {t('dashboard.uploadDocument')}
          </Button>
          <Button variant="outline" onClick={() => router.push("/search")}>
            <Search className="h-4 w-4 mr-2" />
            {t('dashboard.search')}
          </Button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">{t('dashboard.totalDocuments')}</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {loading ? '...' : stats.totalDocuments.toLocaleString()}
            </div>
            <p className="text-xs text-success flex items-center gap-1">
              <TrendingUp className="h-3 w-3" />
              +{documents?.length ?? 0} {t('dashboard.recentlyProcessed')}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">{t('dashboard.processingQueue')}</CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {loading ? '...' : stats.processing}
            </div>
            <p className="text-xs text-muted-foreground">
              {stats.failed > 0 ? `${stats.failed} ${t('dashboard.failed')}` : t('dashboard.documentsPending')}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">{t('dashboard.pendingApprovals')}</CardTitle>
            <AlertTriangle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {loading ? '...' : stats.pendingApprovals}
            </div>
            <p className="text-xs text-muted-foreground">{t('dashboard.requiresAttention')}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">{t('dashboard.completedToday')}</CardTitle>
            <CheckCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {loading ? '...' : stats.completedToday}
            </div>
            <p className="text-xs text-muted-foreground">+8 {t('dashboard.fromYesterday')}</p>
          </CardContent>
        </Card>
      </div>

      {/* Charts and Analytics */}
      <Tabs defaultValue="overview" className="space-y-4">
        <TabsList>
          <TabsTrigger value="overview">{t('dashboard.overview')}</TabsTrigger>
          <TabsTrigger value="compliance">{t('dashboard.compliance')}</TabsTrigger>
          <TabsTrigger value="activity">{t('dashboard.activity')}</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>{t('dashboard.uploadTrends')}</CardTitle>
                <CardDescription>{t('dashboard.monthlyVolume')}</CardDescription>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={documentStats}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Bar dataKey="value" fill="hsl(var(--primary))" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('dashboard.categoryDistribution')}</CardTitle>
                <CardDescription>{t('dashboard.documentsByCategory')}</CardDescription>
              </CardHeader>
              <CardContent>
                {loading ? (
                  <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                    {t('dashboard.loading')}
                  </div>
                ) : complianceData.length === 0 ? (
                  <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                    {t('dashboard.noCategoryData')}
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
                        outerRadius={80}
                        label
                      >
                        {complianceData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Pie>
                    </PieChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="compliance">
          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>{t('dashboard.priorityAlerts')}</CardTitle>
                <CardDescription>{t('dashboard.highPriorityDocs')}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {loading ? (
                  <div className="text-muted-foreground text-sm">{t('dashboard.loadingAlerts')}</div>
                ) : priorityAlerts.length === 0 ? (
                  <div className="text-muted-foreground text-sm">{t('dashboard.noPriorityAlerts')}</div>
                ) : (
                  priorityAlerts.slice(0, 3).map((alert, index) => (
                    <div key={index} className="flex items-center justify-between p-3 rounded-lg border">
                      <div className="flex items-center gap-3">
                        <FolderOpen className="h-4 w-4 text-muted-foreground" />
                        <div>
                          <span className="font-medium block">{alert.title || alert.filename || t('dashboard.untitledDocument')}</span>
                          <span className="text-xs text-muted-foreground">Priority: {alert.priority_score ?? alert.priority ?? 'N/A'}</span>
                        </div>
                      </div>
                      <Badge variant="destructive">
                        {t('dashboard.urgent')}
                      </Badge>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('dashboard.recentAlerts')}</CardTitle>
                <CardDescription>{t('dashboard.systemNotifications')}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  { icon: AlertTriangle, message: "3 documents require immediate review", type: "warning" },
                  { icon: CheckCircle, message: "Backup completed successfully", type: "success" },
                  { icon: Clock, message: "Scheduled maintenance in 2 hours", type: "info" },
                ].map((alert, index) => (
                  <div key={index} className="flex items-center gap-3 p-3 rounded-lg border">
                    <alert.icon className={`h-4 w-4 ${alert.type === "warning" ? "text-warning" :
                      alert.type === "success" ? "text-success" : "text-info"
                      }`} />
                    <span className="text-sm">{alert.message}</span>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="activity">
          <Card>
            <CardHeader>
              <CardTitle>{t('dashboard.recentDocuments')}</CardTitle>
              <CardDescription>{t('dashboard.latestProcessed')}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {loading ? (
                <div className="text-muted-foreground text-sm">{t('dashboard.loadingRecentDocs')}</div>
              ) : recentDocuments.length === 0 ? (
                <div className="text-muted-foreground text-sm">{t('dashboard.noRecentDocs')}</div>
              ) : (
                recentDocuments.map((doc, index) => (
                  <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-muted/50 cursor-pointer hover:bg-muted/70 transition-colors"
                    onClick={() => router.push(`/documents/${doc.id}`)}>
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-sm font-medium">
                        {doc.category?.[0] || 'D'}
                      </div>
                      <div>
                        <p className="text-sm font-medium">
                          {doc.title || doc.filename || t('dashboard.untitledDocument')}
                        </p>
                        <p className="text-xs text-muted-foreground">
                          {doc.category || t('dashboard.unknown')} • {new Date(doc.created_at).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <Badge variant={doc.status === 'COMPLETED' ? 'default' : 'secondary'}>
                      {doc.status}
                    </Badge>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Temporary test component for notifications */}
      <Card className="mt-4">
        <CardHeader>
          <CardTitle>{t('dashboard.testNotifications')}</CardTitle>
          <CardDescription>{t('dashboard.testNotificationDesc')}</CardDescription>
        </CardHeader>
        <CardContent>
          {/* <TestToast /> */}
        </CardContent>
      </Card>
    </div>
  );
};

export default DashboardPage;
