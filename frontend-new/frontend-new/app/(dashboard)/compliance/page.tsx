"use client";

import { useState } from "react";
import { useLanguage } from "@/contexts/language-context";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Calendar } from "@/components/ui/calendar";
import { 
  AlertTriangle, 
  CheckCircle, 
  Clock, 
  Shield, 
  FileText, 
  Calendar as CalendarIcon,
  TrendingUp,
  TrendingDown,
  Filter,
  Download,
  ArrowRight,
  BarChart3,
  PieChartIcon,
  Activity,
  Building2
} from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, ResponsiveContainer, LineChart, Line, PieChart, Pie, Cell, Tooltip, Area, AreaChart } from "recharts";

const ComplianceDashboardPage = () => {
  const { t } = useLanguage();
  const [selectedDate, setSelectedDate] = useState<Date | undefined>(new Date());

  const complianceMetrics = [
    {
      title: t('compliance.overallCompliance'),
      value: "94.2%",
      change: "+2.1%",
      trend: "up",
      icon: Shield,
      color: "text-green-600"
    },
    {
      title: t('compliance.documentsReviewed'),
      value: "847",
      change: "+12%",
      trend: "up", 
      icon: FileText,
      color: "text-secondary"
    },
    {
      title: t('compliance.pendingReviews'),
      value: "23",
      change: "-5%",
      trend: "down",
      icon: Clock,
      color: "text-yellow-600"
    },
    {
      title: t('compliance.criticalIssues'),
      value: "3",
      change: "-2",
      trend: "down",
      icon: AlertTriangle,
      color: "text-red-600"
    }
  ];

  const complianceData = [
    { month: "Jan", compliant: 89, nonCompliant: 11 },
    { month: "Feb", compliant: 92, nonCompliant: 8 },
    { month: "Mar", compliant: 88, nonCompliant: 12 },
    { month: "Apr", compliant: 94, nonCompliant: 6 },
    { month: "May", compliant: 91, nonCompliant: 9 },
    { month: "Jun", compliant: 94, nonCompliant: 6 }
  ];

  const departmentCompliance = [
    { department: "Operations", compliance: 96, total: 156 },
    { department: "Finance", compliance: 94, total: 89 },
    { department: "HR", compliance: 92, total: 67 },
    { department: "Engineering", compliance: 89, total: 134 },
    { department: "Safety", compliance: 98, total: 78 }
  ];

  const riskDistribution = [
    { name: "Low Risk", value: 65, color: "#22c55e" },
    { name: "Medium Risk", value: 28, color: "#f59e0b" },
    { name: "High Risk", value: 7, color: "#ef4444" }
  ];

  const recentAlerts = [
    {
      id: 1,
      type: "critical",
      message: "Safety compliance document overdue",
      department: "Operations",
      timestamp: "2 hours ago",
      action: "Review Required"
    },
    {
      id: 2,
      type: "warning",
      message: "Financial report pending approval",
      department: "Finance",
      timestamp: "4 hours ago",
      action: "Pending"
    },
    {
      id: 3,
      type: "info",
      message: "New compliance standard published",
      department: "All",
      timestamp: "1 day ago",
      action: "Update Required"
    }
  ];

  const getAlertColor = (type: string) => {
    switch (type) {
      case "critical": return "text-red-600";
      case "warning": return "text-yellow-600";
      case "info": return "text-accent";
      default: return "text-gray-600";
    }
  };

  const getAlertIcon = (type: string) => {
    switch (type) {
      case "critical": return AlertTriangle;
      case "warning": return Clock;
      case "info": return CheckCircle;
      default: return AlertTriangle;
    }
  };

  return (
    <div className="space-y-4 lg:space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-3 lg:gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="space-y-2">
          <div className="flex items-center gap-3">
            <Badge variant="outline" className="gap-1.5 bg-green-500/10 text-green-600 border-green-500/20">
              <CheckCircle className="h-3 w-3" />
              94.2% Compliant
            </Badge>
          </div>
          <h1 className="text-3xl md:text-4xl font-bold tracking-tight">
            {t('page.compliance.title')}
          </h1>
          <p className="text-muted-foreground">
            {t('page.compliance.overview')}
          </p>
        </div>
        <div className="flex gap-3">
          <Button variant="outline" className="gap-2">
            <Filter className="h-4 w-4" />
            {t('common.filter')}
          </Button>
          <Button className="gap-2 shadow-lg shadow-primary/25">
            <Download className="h-4 w-4" />
            {t('compliance.exportReport')}
          </Button>
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {complianceMetrics.map((metric) => {
          const Icon = metric.icon;
          const TrendIcon = metric.trend === "up" ? TrendingUp : TrendingDown;
          const isPositive = (metric.trend === "up" && metric.title !== "Critical Issues") || 
                            (metric.trend === "down" && metric.title === "Critical Issues") ||
                            (metric.trend === "down" && metric.title === "Pending Reviews");
          
          const borderColor = metric.title === "Overall Compliance" ? "border-l-green-500" :
                             metric.title === "Documents Reviewed" ? "border-l-blue-500" :
                             metric.title === "Pending Reviews" ? "border-l-amber-500" :
                             "border-l-red-500";
          
          const bgColor = metric.title === "Overall Compliance" ? "bg-green-500/10" :
                         metric.title === "Documents Reviewed" ? "bg-blue-500/10" :
                         metric.title === "Pending Reviews" ? "bg-amber-500/10" :
                         "bg-red-500/10";
          
          const iconColor = metric.title === "Overall Compliance" ? "text-green-500" :
                           metric.title === "Documents Reviewed" ? "text-blue-500" :
                           metric.title === "Pending Reviews" ? "text-amber-500" :
                           "text-red-500";
          
          return (
            <Card key={metric.title} className={`relative overflow-hidden group hover:shadow-lg transition-all duration-300 border-l-4 ${borderColor}`}>
              <div className={`absolute top-0 right-0 w-20 h-20 ${bgColor} rounded-full blur-2xl opacity-50 group-hover:opacity-100 transition-opacity`} />
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">{metric.title}</CardTitle>
                <div className={`p-2 rounded-lg ${bgColor}`}>
                  <Icon className={`h-4 w-4 ${iconColor}`} />
                </div>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold tracking-tight">{metric.value}</div>
                <div className="flex items-center gap-1 mt-2">
                  <div className={`flex items-center text-xs font-medium ${isPositive ? "text-green-600" : "text-red-600"}`}>
                    <TrendIcon className="h-3 w-3" />
                    {metric.change}
                  </div>
                  <span className="text-xs text-muted-foreground">from last month</span>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Compliance Trends */}
          <Card className="overflow-hidden">
            <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 sm:gap-0">
                <div className="space-y-1">
                  <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                    <Activity className="h-4 w-4 sm:h-5 sm:w-5 text-primary" />
                    Compliance Trends
                  </CardTitle>
                  <CardDescription className="text-xs sm:text-sm">Monthly compliance performance overview</CardDescription>
                </div>
                <Badge variant="outline" className="font-normal text-xs self-start sm:self-auto">Last 6 months</Badge>
              </div>
            </CardHeader>
            <CardContent className="pt-4 lg:pt-6 px-2 sm:px-6">
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={complianceData}>
                  <defs>
                    <linearGradient id="colorCompliant" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis dataKey="month" className="text-xs" />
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
                    dataKey="compliant" 
                    stroke="hsl(var(--primary))" 
                    strokeWidth={2}
                    fill="url(#colorCompliant)"
                    name="Compliant %"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Department Performance */}
          <Card className="overflow-hidden">
            <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1">
                  <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                    <Building2 className="h-4 w-4 sm:h-5 sm:w-5 text-primary" />
                    Department Compliance
                  </CardTitle>
                  <CardDescription className="text-xs sm:text-sm">Compliance rates by department</CardDescription>
                </div>
                <Button variant="ghost" size="sm" className="text-primary text-xs sm:text-sm hidden sm:flex">
                  View All <ArrowRight className="h-4 w-4 ml-1" />
                </Button>
              </div>
            </CardHeader>
            <CardContent className="pt-4 sm:pt-6">
              <div className="space-y-5">
                {departmentCompliance.map((dept) => {
                  const progressColor = dept.compliance >= 95 ? "bg-green-500" : 
                                       dept.compliance >= 90 ? "bg-blue-500" : 
                                       dept.compliance >= 85 ? "bg-amber-500" : "bg-red-500";
                  return (
                    <div key={dept.department} className="space-y-2">
                      <div className="flex justify-between items-center">
                        <div className="flex items-center gap-2">
                          <div className={`w-2 h-2 rounded-full ${progressColor}`} />
                          <span className="text-sm font-medium">{dept.department}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant="outline" className="font-normal text-xs">
                            {dept.total} docs
                          </Badge>
                          <span className="text-sm font-semibold">{dept.compliance}%</span>
                        </div>
                      </div>
                      <div className="relative h-2 bg-muted rounded-full overflow-hidden">
                        <div 
                          className={`absolute left-0 top-0 h-full ${progressColor} rounded-full transition-all duration-500`}
                          style={{ width: `${dept.compliance}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>

          {/* Recent Alerts */}
          <Card className="overflow-hidden">
            <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1 flex-1">
                  <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                    <AlertTriangle className="h-4 w-4 sm:h-5 sm:w-5 text-amber-500" />
                    Recent Alerts
                  </CardTitle>
                  <CardDescription className="text-xs sm:text-sm">Latest compliance notifications and warnings</CardDescription>
                </div>
                <Badge className="bg-red-500/10 text-red-600 border-red-500/20 text-xs flex-shrink-0">
                  {recentAlerts.filter(a => a.type === 'critical').length} Critical
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              <div className="divide-y">
                {recentAlerts.map((alert) => {
                  const AlertIcon = getAlertIcon(alert.type);
                  const bgColor = alert.type === 'critical' ? 'bg-red-500/10' :
                                 alert.type === 'warning' ? 'bg-amber-500/10' : 'bg-blue-500/10';
                  const iconColor = alert.type === 'critical' ? 'text-red-500' :
                                   alert.type === 'warning' ? 'text-amber-500' : 'text-blue-500';
                  return (
                    <div key={alert.id} className="flex items-center gap-4 p-4 hover:bg-muted/50 transition-colors cursor-pointer">
                      <div className={`w-10 h-10 rounded-full ${bgColor} flex items-center justify-center flex-shrink-0`}>
                        <AlertIcon className={`h-5 w-5 ${iconColor}`} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium truncate">{alert.message}</p>
                        <div className="flex items-center gap-2 mt-1">
                          <Badge variant="outline" className="text-xs font-normal">{alert.department}</Badge>
                          <span className="text-xs text-muted-foreground">{alert.timestamp}</span>
                        </div>
                      </div>
                      <Badge 
                        className={`flex-shrink-0 ${
                          alert.action === 'Review Required' ? 'bg-red-500/10 text-red-600 border-red-500/20' :
                          alert.action === 'Pending' ? 'bg-amber-500/10 text-amber-600 border-amber-500/20' :
                          'bg-blue-500/10 text-blue-600 border-blue-500/20'
                        }`}
                      >
                        {alert.action}
                      </Badge>
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Calendar */}
          <Card className="overflow-hidden">
            <CardHeader className="border-b bg-muted/30 pb-3 px-4 sm:px-6 pt-4 sm:pt-6">
              <CardTitle className="text-sm sm:text-base flex items-center gap-2">
                <CalendarIcon className="h-4 w-4 text-primary" />
                Compliance Calendar
              </CardTitle>
            </CardHeader>
            <CardContent className="p-3">
              <Calendar
                mode="single"
                selected={selectedDate}
                onSelect={setSelectedDate}
                className="rounded-md border-0 w-full"
              />
            </CardContent>
          </Card>

          {/* Risk Distribution */}
          <Card className="overflow-hidden">
            <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
              <CardTitle className="text-sm sm:text-base flex items-center gap-2">
                <PieChartIcon className="h-4 w-4 text-primary" />
                Risk Distribution
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-4">
              <ResponsiveContainer width="100%" height={180}>
                <PieChart>
                  <Pie
                    data={riskDistribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={70}
                    paddingAngle={2}
                  >
                    {riskDistribution.map((entry, index) => (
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
              <div className="space-y-2 mt-2">
                {riskDistribution.map((item) => (
                  <div key={item.name} className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }} />
                      <span className="text-muted-foreground">{item.name}</span>
                    </div>
                    <span className="font-medium">{item.value}%</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Quick Actions */}
          <Card className="overflow-hidden">
            <CardHeader className="border-b bg-muted/30 p-4 sm:p-6">
              <CardTitle className="text-sm sm:text-base flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-primary" />
                Quick Actions
              </CardTitle>
            </CardHeader>
            <CardContent className="p-3 space-y-2">
              <Button variant="outline" className="w-full justify-start gap-3 h-11 hover:bg-primary/5 hover:text-primary hover:border-primary/30 transition-colors">
                <div className="p-1.5 rounded-md bg-blue-500/10">
                  <FileText className="h-4 w-4 text-blue-500" />
                </div>
                Generate Report
              </Button>
              <Button variant="outline" className="w-full justify-start gap-3 h-11 hover:bg-primary/5 hover:text-primary hover:border-primary/30 transition-colors">
                <div className="p-1.5 rounded-md bg-green-500/10">
                  <Shield className="h-4 w-4 text-green-500" />
                </div>
                Review Policies
              </Button>
              <Button variant="outline" className="w-full justify-start gap-3 h-11 hover:bg-primary/5 hover:text-primary hover:border-primary/30 transition-colors">
                <div className="p-1.5 rounded-md bg-purple-500/10">
                  <CalendarIcon className="h-4 w-4 text-purple-500" />
                </div>
                Schedule Audit
              </Button>
              <Button variant="outline" className="w-full justify-start gap-3 h-11 hover:bg-primary/5 hover:text-primary hover:border-primary/30 transition-colors">
                <div className="p-1.5 rounded-md bg-red-500/10">
                  <AlertTriangle className="h-4 w-4 text-red-500" />
                </div>
                View Violations
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default ComplianceDashboardPage;
