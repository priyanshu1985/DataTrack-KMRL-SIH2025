"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { 
  BarChart, 
  Bar, 
  LineChart, 
  Line, 
  PieChart, 
  Pie, 
  Cell, 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  Legend, 
  ResponsiveContainer 
} from "recharts";
import { 
  Download, 
  Clock, 
  Target, 
  TrendingUp, 
  Users, 
  Calendar,
  AlertTriangle,
  CheckCircle,
  Activity
} from "lucide-react";
import { useState, useEffect } from "react";
import { analyticsAPI } from "@/lib/api-service";
import { toast } from "sonner";
import { useLanguage } from "@/contexts/language-context";

export default function AnalyticsPage() {
  const { t } = useLanguage();
  const [timeRange, setTimeRange] = useState("30");
  const [loading, setLoading] = useState(true);
  const [analyticsData, setAnalyticsData] = useState<any>(null);

  // Fetch analytics data when timeRange changes
  useEffect(() => {
    const fetchAnalytics = async () => {
      try {
        setLoading(true);
        const data = await analyticsAPI.getAnalyticsStats(parseInt(timeRange));
        setAnalyticsData(data);
      } catch (error) {
        console.error('Failed to fetch analytics:', error);
        toast.error(t('analytics.loadFailed'), {
          description: error instanceof Error ? error.message : 'Unknown error'
        });
      } finally {
        setLoading(false);
      }
    };

    fetchAnalytics();
  }, [timeRange]);

  const exportData = (format: string) => {
    // Export functionality would be implemented here
    console.log(`Exporting data in ${format} format`);
  };

  // KPI data from API
  const kpiData = analyticsData ? [
    {
      title: t('analytics.avgProcessingTime'),
      value: `${analyticsData.avg_processing_time || 0}s`,
      change: "N/A",
      icon: Clock,
      trend: "neutral"
    },
    {
      title: t('analytics.successRate'),
      value: `${analyticsData.success_rate || 0}%`,
      change: "N/A",
      icon: Target,
      trend: analyticsData.success_rate >= 95 ? "up" : "down"
    },
    {
      title: t('analytics.totalDocuments'),
      value: analyticsData.processing_volume?.reduce((sum: number, v: any) => sum + (v.count || 0), 0) || 0,
      change: "N/A",
      icon: TrendingUp,
      trend: "neutral"
    },
    {
      title: t('analytics.activeCategories'),
      value: analyticsData.category_distribution?.length || 0,
      change: "N/A",
      icon: Activity,
      trend: "neutral"
    }
  ] : [];

  // Helper to get colors for charts
  const getColorForCategory = (index: number) => {
    const colors = [
      "hsl(var(--primary))",
      "hsl(var(--chart-2))",
      "hsl(var(--chart-3))",
      "hsl(var(--chart-4))",
      "hsl(var(--chart-5))"
    ];
    return colors[index % colors.length];
  };

  // Transform API data for charts
  const documentData = analyticsData?.processing_volume?.map((v: any) => ({
    date: new Date(v.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    count: v.count || 0
  })) || [];

  const categoryData = analyticsData?.category_distribution?.map((cat: any, idx: number) => ({
    name: cat.category || 'Unknown',
    value: cat.count || 0,
    color: getColorForCategory(idx)
  })) || [];

  const priorityData = analyticsData?.priority_distribution?.map((pri: any, idx: number) => ({
    name: `Priority ${pri.priority || 0}`,
    value: pri.count || 0,
    color: getColorForCategory(idx)
  })) || [];

  const languageData = analyticsData?.language_distribution?.map((lang: any, idx: number) => ({
    name: lang.language || 'Unknown',
    value: lang.count || 0,
    color: getColorForCategory(idx)
  })) || [];

  const topEntities = analyticsData?.top_entities?.slice(0, 10) || [];

  return (
    <div className="space-y-4 lg:space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-3 lg:gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold text-foreground">{t('page.analytics.title')}</h1>
          <p className="text-sm sm:text-base lg:text-lg text-muted-foreground">{t('page.analytics.processingStats')}</p>
        </div>
        <div className="flex flex-col sm:flex-row gap-2">
          <Select value={timeRange} onValueChange={setTimeRange}>
            <SelectTrigger className="w-full sm:w-40">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="7">Last 7 days</SelectItem>
              <SelectItem value="30">Last 30 days</SelectItem>
              <SelectItem value="90">Last 3 months</SelectItem>
              <SelectItem value="365">Last 1 year</SelectItem>
            </SelectContent>
          </Select>
          <div className="flex gap-2">
            <Button variant="govt-outline" onClick={() => exportData("pdf")} className="flex-1 sm:flex-none">
              <Download className="h-4 w-4" />
              <span className="hidden sm:inline ml-2">Export PDF</span>
              <span className="sm:hidden ml-2">PDF</span>
            </Button>
            <Button variant="govt-outline" onClick={() => exportData("excel")} className="flex-1 sm:flex-none">
              <Download className="h-4 w-4" />
              <span className="hidden sm:inline ml-2">Export Excel</span>
              <span className="sm:hidden ml-2">Excel</span>
            </Button>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 lg:gap-6">
        {loading ? (
          <Card className="col-span-4">
            <CardContent className="py-10 text-center text-muted-foreground">
              Loading analytics...
            </CardContent>
          </Card>
        ) : kpiData.length === 0 ? (
          <Card className="col-span-4">
            <CardContent className="py-10 text-center text-muted-foreground">
              No analytics data available
            </CardContent>
          </Card>
        ) : (
          kpiData.map((kpi, index) => (
            <Card key={index} className="relative overflow-hidden">
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  {kpi.title}
                </CardTitle>
                <kpi.icon className="h-5 w-5 text-primary" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-foreground">{kpi.value}</div>
                <p className={`text-xs flex items-center gap-1 ${
                  kpi.trend === "up" ? "text-green-600" :
                  kpi.trend === "down" ? "text-red-600" : "text-muted-foreground"
                }`}>
                  {kpi.change}
                </p>
              </CardContent>
            </Card>
          ))
        )}
      </div>

      {/* Tabs */}
      <Tabs defaultValue="overview" className="space-y-6">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="overview">{t('tab.overview')}</TabsTrigger>
          <TabsTrigger value="performance">{t('tab.performance')}</TabsTrigger>
          <TabsTrigger value="departments">{t('tab.departments')}</TabsTrigger>
          <TabsTrigger value="users">{t('tab.users')}</TabsTrigger>
          <TabsTrigger value="predictions">{t('tab.predictions')}</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Document Processing Trend */}
            <Card>
              <CardHeader className="p-4 sm:p-6">
                <div className="space-y-1">
                  <CardTitle className="text-base sm:text-lg">Document Processing Volume</CardTitle>
                  <CardDescription className="text-xs sm:text-sm">Daily document processing over time</CardDescription>
                </div>
              </CardHeader>
              <CardContent>
                {loading || documentData.length === 0 ? (
                  <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                    {loading ? 'Loading...' : 'No processing data available'}
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height={300}>
                    <AreaChart data={documentData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="date" />
                      <YAxis />
                      <Tooltip />
                      <Area 
                        type="monotone" 
                        dataKey="count" 
                        stroke="hsl(var(--primary))" 
                        fill="hsl(var(--primary) / 0.2)" 
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>

            {/* Document Categories */}
            <Card>
              <CardHeader className="p-4 sm:p-6">
                <div className="space-y-1">
                  <CardTitle className="text-base sm:text-lg">Document Categories</CardTitle>
                  <CardDescription className="text-xs sm:text-sm">Distribution by document type</CardDescription>
                </div>
              </CardHeader>
              <CardContent>
                {loading || categoryData.length === 0 ? (
                  <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                    {loading ? 'Loading...' : 'No category data available'}
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height={300}>
                    <PieChart>
                      <Pie
                        data={categoryData}
                        cx="50%"
                        cy="50%"
                        innerRadius={60}
                        outerRadius={120}
                        paddingAngle={5}
                        dataKey="value"
                      >
                        {categoryData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="performance" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Priority Distribution */}
            <Card>
              <CardHeader>
                <CardTitle>Priority Distribution</CardTitle>
                <CardDescription>Documents by priority level</CardDescription>
              </CardHeader>
              <CardContent>
                {loading || priorityData.length === 0 ? (
                  <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                    {loading ? 'Loading...' : 'No priority data available'}
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={priorityData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="value" fill="hsl(var(--primary))" />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>

            {/* Language Distribution */}
            <Card>
              <CardHeader>
                <CardTitle>Language Distribution</CardTitle>
                <CardDescription>Documents by detected language</CardDescription>
              </CardHeader>
              <CardContent>
                {loading || languageData.length === 0 ? (
                  <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                    {loading ? 'Loading...' : 'No language data available'}
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height={300}>
                    <PieChart>
                      <Pie
                        data={languageData}
                        cx="50%"
                        cy="50%"
                        outerRadius={100}
                        dataKey="value"
                        label
                      >
                        {languageData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="departments" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Top Extracted Entities</CardTitle>
              <CardDescription>Most frequently extracted entities from documents</CardDescription>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="py-10 text-center text-muted-foreground">Loading entities...</div>
              ) : topEntities.length === 0 ? (
                <div className="py-10 text-center text-muted-foreground">No entities data available</div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Entity Type</TableHead>
                      <TableHead>Entity Value</TableHead>
                      <TableHead>Count</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {topEntities.map((entity: any, index: number) => (
                      <TableRow key={index}>
                        <TableCell className="font-medium">
                          <Badge>{entity.entity_type || 'Unknown'}</Badge>
                        </TableCell>
                        <TableCell>{entity.entity_value || 'N/A'}</TableCell>
                        <TableCell>
                          <Badge variant="outline">{entity.count || 0}</Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="users">
          <Card>
            <CardHeader>
              <CardTitle>System Metrics</CardTitle>
              <CardDescription>Overall system performance and statistics</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 border rounded-lg">
                  <div className="text-sm font-medium text-muted-foreground">Success Rate</div>
                  <div className="text-2xl font-bold text-foreground mt-2">
                    {loading ? '...' : `${analyticsData?.success_rate || 0}%`}
                  </div>
                  <Badge variant={analyticsData?.success_rate >= 95 ? 'default' : 'secondary'} className="mt-2">
                    {analyticsData?.success_rate >= 95 ? 'Excellent' : 'Good'}
                  </Badge>
                </div>
                <div className="p-4 border rounded-lg">
                  <div className="text-sm font-medium text-muted-foreground">Avg Processing Time</div>
                  <div className="text-2xl font-bold text-foreground mt-2">
                    {loading ? '...' : `${analyticsData?.avg_processing_time || 0}s`}
                  </div>
                  <Badge variant="outline" className="mt-2">Per Document</Badge>
                </div>
                <div className="p-4 border rounded-lg">
                  <div className="text-sm font-medium text-muted-foreground">Total Documents</div>
                  <div className="text-2xl font-bold text-foreground mt-2">
                    {loading ? '...' : (analyticsData?.processing_volume?.reduce((sum: number, v: any) => sum + (v.count || 0), 0) || 0)}
                  </div>
                  <Badge variant="outline" className="mt-2">Last {timeRange} days</Badge>
                </div>
              </div>

              {/* Categories breakdown */}
              <div className="space-y-3">
                <h3 className="text-sm font-semibold">Category Breakdown</h3>
                {loading ? (
                  <div className="text-muted-foreground text-sm">Loading...</div>
                ) : categoryData.length === 0 ? (
                  <div className="text-muted-foreground text-sm">No category data</div>
                ) : (
                  categoryData.map((cat, idx) => (
                    <div key={idx} className="flex items-center justify-between p-3 border rounded-lg">
                      <div className="flex items-center gap-3">
                        <div className="w-3 h-3 rounded" style={{ backgroundColor: cat.color }} />
                        <span className="font-medium">{cat.name}</span>
                      </div>
                      <Badge variant="outline">{cat.value} documents</Badge>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="predictions">
          <Card>
            <CardHeader>
              <CardTitle>Language & Priority Analytics</CardTitle>
              <CardDescription>Detailed analysis of document languages and priorities</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* Language breakdown */}
              <div className="space-y-3">
                <h3 className="text-sm font-semibold">Language Distribution</h3>
                {loading ? (
                  <div className="text-muted-foreground text-sm">Loading...</div>
                ) : languageData.length === 0 ? (
                  <div className="text-muted-foreground text-sm">No language data</div>
                ) : (
                  languageData.map((lang, idx) => (
                    <div key={idx} className="flex items-center justify-between p-3 border rounded-lg">
                      <div className="flex items-center gap-3">
                        <div className="w-3 h-3 rounded" style={{ backgroundColor: lang.color }} />
                        <span className="font-medium">{lang.name}</span>
                      </div>
                      <Badge variant="outline">{lang.value} documents</Badge>
                    </div>
                  ))
                )}
              </div>

              {/* Priority breakdown */}
              <div className="space-y-3">
                <h3 className="text-sm font-semibold">Priority Distribution</h3>
                {loading ? (
                  <div className="text-muted-foreground text-sm">Loading...</div>
                ) : priorityData.length === 0 ? (
                  <div className="text-muted-foreground text-sm">No priority data</div>
                ) : (
                  priorityData.map((pri, idx) => (
                    <div key={idx} className="flex items-center justify-between p-3 border rounded-lg">
                      <div className="flex items-center gap-3">
                        <div className="w-3 h-3 rounded" style={{ backgroundColor: pri.color }} />
                        <span className="font-medium">{pri.name}</span>
                      </div>
                      <Badge 
                        variant={
                          pri.name.includes('7') || pri.name.includes('8') || pri.name.includes('9') || pri.name.includes('10') 
                            ? 'destructive' : 'outline'
                        }
                      >
                        {pri.value} documents
                      </Badge>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
