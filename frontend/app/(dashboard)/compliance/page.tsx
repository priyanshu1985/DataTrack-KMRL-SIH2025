"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { 
  AlertTriangle, 
  CheckCircle, 
  Clock, 
  Shield, 
  FileText, 
  Building2,
  TrendingUp,
  Download,
  Filter,
  AlertCircle
} from "lucide-react";
import { PieChart as MuiPieChart } from '@mui/x-charts/PieChart';
import { BarChart as MuiBarChart } from '@mui/x-charts/BarChart';
import { LineChart } from '@mui/x-charts/LineChart';

const ComplianceDashboardPage = () => {
  // KPI Metrics
  const complianceMetrics = [
    {
      title: "Overall Compliance Rate",
      value: "94.2%",
      change: "+2.1% from last month",
      icon: Shield,
      color: "text-green-600"
    },
    {
      title: "On-Time Submissions",
      value: "847",
      change: "87% punctuality rate",
      icon: Clock,
      color: "text-blue-600"
    },
    {
      title: "Pending Reviews",
      value: "23",
      change: "5 critical",
      icon: AlertCircle,
      color: "text-yellow-600"
    },
    {
      title: "Overdue Directives",
      value: "3",
      change: "Requires immediate action",
      icon: AlertTriangle,
      color: "text-red-600"
    }
  ];

  // 1. Compliance Status (Compliant vs Non-Compliant)
  const complianceStatusData = [
    { id: 0, value: 847, label: 'Compliant (94.2%)' },
    { id: 1, value: 52, label: 'Non-Compliant (5.8%)' }
  ];

  // 2. Timeliness (On-Time vs Delayed)
  const timelinessData = [
    { id: 0, value: 782, label: 'On-Time (87%)' },
    { id: 1, value: 117, label: 'Delayed (13%)' }
  ];

  // 3. Document Categories
  const documentCategoriesData = [
    { id: 0, value: 245, label: 'Safety (27%)' },
    { id: 1, value: 203, label: 'Engineering (23%)' },
    { id: 2, value: 189, label: 'HR (21%)' },
    { id: 3, value: 153, label: 'Legal (17%)' },
    { id: 4, value: 109, label: 'Finance (12%)' }
  ];

  // 4. Department-Wise Compliance
  const departmentComplianceData = [
    { id: 0, value: 98, label: 'Safety (98%)' },
    { id: 1, value: 96, label: 'Operations (96%)' },
    { id: 2, value: 94, label: 'Finance (94%)' },
    { id: 3, value: 92, label: 'HR (92%)' },
    { id: 4, value: 89, label: 'Engineering (89%)' }
  ];

  // 5. Directive Source
  const directiveSourceData = [
    { id: 0, value: 342, label: 'CMRS (38%)' },
    { id: 1, value: 289, label: 'MoHUA (32%)' },
    { id: 2, value: 171, label: 'Internal (19%)' },
    { id: 3, value: 97, label: 'State Govt (11%)' }
  ];

  // 6. Compliance Actions Status
  const complianceActionsData = [
    { id: 0, value: 423, label: 'Verified (47%)' },
    { id: 1, value: 289, label: 'In Progress (32%)' },
    { id: 2, value: 135, label: 'Acknowledged (15%)' },
    { id: 3, value: 52, label: 'Flagged (6%)' }
  ];

  // 7. Issue Severity
  const issueSeverityData = [
    { id: 0, value: 612, label: 'Minor (68%)' },
    { id: 1, value: 189, label: 'Moderate (21%)' },
    { id: 2, value: 72, label: 'Major (8%)' },
    { id: 3, value: 26, label: 'Critical (3%)' }
  ];

  // Monthly Compliance Trend
  const monthlyTrendData = [
    { month: 'Jan', compliance: 89 },
    { month: 'Feb', compliance: 92 },
    { month: 'Mar', compliance: 88 },
    { month: 'Apr', compliance: 94 },
    { month: 'May', compliance: 91 },
    { month: 'Jun', compliance: 94 }
  ];

  // Department Performance for bar chart
  const departmentPerformance = [
    { department: 'Safety', onTime: 76, delayed: 2 },
    { department: 'Operations', onTime: 150, delayed: 6 },
    { department: 'Finance', onTime: 84, delayed: 5 },
    { department: 'HR', onTime: 62, delayed: 5 },
    { department: 'Engineering', onTime: 119, delayed: 15 }
  ];

  // Recent Critical Alerts
  const criticalAlerts = [
    {
      id: 1,
      type: "critical",
      message: "CMRS Safety Directive #2024-089 - Deadline in 2 days",
      department: "Safety",
      timestamp: "2 hours ago",
      source: "CMRS"
    },
    {
      id: 2,
      type: "critical",
      message: "MoHUA Environmental Impact Assessment overdue",
      department: "Engineering",
      timestamp: "4 hours ago",
      source: "MoHUA"
    },
    {
      id: 3,
      type: "warning",
      message: "Vendor invoice compliance check pending",
      department: "Finance",
      timestamp: "6 hours ago",
      source: "Internal"
    },
    {
      id: 4,
      type: "warning",
      message: "HR Policy update requires acknowledgment",
      department: "HR",
      timestamp: "1 day ago",
      source: "Internal"
    },
    {
      id: 5,
      type: "info",
      message: "New State Government directive published",
      department: "All",
      timestamp: "2 days ago",
      source: "State Govt"
    }
  ];

  const getAlertColor = (type: string) => {
    switch (type) {
      case "critical": return "text-red-600 bg-red-50";
      case "warning": return "text-yellow-600 bg-yellow-50";
      case "info": return "text-blue-600 bg-blue-50";
      default: return "text-gray-600 bg-gray-50";
    }
  };

  const getAlertIcon = (type: string) => {
    switch (type) {
      case "critical": return AlertTriangle;
      case "warning": return Clock;
      case "info": return CheckCircle;
      default: return AlertCircle;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold text-foreground">Regulatory Compliance Dashboard</h1>
          <p className="text-muted-foreground">
            Monitor CMRS, MoHUA & State Government directives compliance
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline">
            <Filter className="h-4 w-4 mr-2" />
            Filter by Source
          </Button>
          <Button>
            <Download className="h-4 w-4 mr-2" />
            Export Compliance Report
          </Button>
        </div>
      </div>

      {/* Enhanced KPI Metrics Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {complianceMetrics.map((metric, idx) => {
          const Icon = metric.icon;
          const gradients = [
            { bg: 'bg-emerald-50 dark:bg-emerald-950/30', gradient: 'from-emerald-500 to-teal-500' },
            { bg: 'bg-blue-50 dark:bg-blue-950/30', gradient: 'from-blue-500 to-cyan-500' },
            { bg: 'bg-amber-50 dark:bg-amber-950/30', gradient: 'from-amber-500 to-orange-500' },
            { bg: 'bg-rose-50 dark:bg-rose-950/30', gradient: 'from-rose-500 to-pink-500' }
          ];
          const style = gradients[idx];
          return (
            <Card key={metric.title} className={`relative overflow-hidden border-2 hover:shadow-lg transition-all ${style.bg}`}>
              <div className="absolute top-0 right-0 w-32 h-32 -mr-8 -mt-8 rounded-full opacity-10 bg-gradient-to-br from-current to-transparent" />
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">{metric.title}</CardTitle>
                <div className={`p-2.5 rounded-xl bg-gradient-to-br ${style.gradient}`}>
                  <Icon className="h-5 w-5 text-white" />
                </div>
              </CardHeader>
              <CardContent>
                <div className={`text-3xl font-bold bg-gradient-to-r ${style.gradient} bg-clip-text text-transparent`}>
                  {metric.value}
                </div>
                <p className="text-xs text-muted-foreground mt-1">{metric.change}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Tabs for different views */}
      <Tabs defaultValue="overview" className="space-y-6">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="departments">Departments</TabsTrigger>
          <TabsTrigger value="status">Compliance Status</TabsTrigger>
          <TabsTrigger value="sources">Directive Sources</TabsTrigger>
          <TabsTrigger value="alerts">Critical Alerts</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-6">
          {/* Top Stats Row */}
          <div className="grid gap-6 md:grid-cols-2">
            {/* Compliance Status - Large Display */}
            <Card className="bg-gradient-to-br from-emerald-50 to-teal-50 dark:from-emerald-950 dark:to-teal-950 border-emerald-200 dark:border-emerald-800">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5 text-emerald-600" />
                  Compliance Status
                </CardTitle>
                <CardDescription>Overall regulatory adherence</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-center h-[250px]">
                  <div className="text-center">
                    <div className="text-7xl font-bold bg-gradient-to-br from-emerald-600 to-teal-600 bg-clip-text text-transparent mb-2">
                      94.2%
                    </div>
                    <div className="text-sm text-muted-foreground mb-4">847 of 899 compliant</div>
                    <div className="flex gap-4 justify-center text-sm">
                      <div className="flex items-center gap-2">
                        <div className="w-3 h-3 rounded-full bg-emerald-500"></div>
                        <span>Compliant: 847</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <div className="w-3 h-3 rounded-full bg-rose-500"></div>
                        <span>Non-Compliant: 52</span>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Monthly Compliance Trend */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-blue-600" />
                  Compliance Trend
                </CardTitle>
                <CardDescription>6-month performance trajectory</CardDescription>
              </CardHeader>
              <CardContent>
                <LineChart
                  xAxis={[{
                    data: monthlyTrendData.map(d => d.month),
                    scaleType: 'point',
                  }]}
                  series={[{
                    data: monthlyTrendData.map(d => d.compliance),
                    label: 'Compliance %',
                    area: true,
                    showMark: true,
                    color: '#0ea5e9',
                    curve: 'catmullRom'
                  }]}
                  height={250}
                  margin={{ top: 10, bottom: 20, left: 40, right: 10 }}
                />
              </CardContent>
            </Card>
          </div>

          {/* Document Categories - Horizontal Bar */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-5 w-5 text-indigo-600" />
                Document Categories Distribution
              </CardTitle>
              <CardDescription>Compliance documents by category type</CardDescription>
            </CardHeader>
            <CardContent>
              <MuiBarChart
                layout="horizontal"
                yAxis={[{
                  scaleType: 'band',
                  data: ['Safety', 'Engineering', 'HR', 'Legal', 'Finance'],
                }]}
                series={[{
                  data: [245, 203, 189, 153, 109],
                  label: 'Documents',
                  color: '#6366f1'
                }]}
                height={300}
                margin={{ left: 100 }}
              />
            </CardContent>
          </Card>

          {/* Department Performance */}
          <div className="grid gap-6 md:grid-cols-2">
            {/* Submission Timeliness - Doughnut */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Clock className="h-5 w-5 text-amber-600" />
                  Submission Timeliness
                </CardTitle>
                <CardDescription>Punctuality rate analysis</CardDescription>
              </CardHeader>
              <CardContent>
                <MuiPieChart
                  series={[{
                    data: timelinessData,
                    innerRadius: 65,
                    outerRadius: 95,
                    paddingAngle: 2,
                    cornerRadius: 4,
                  }]}
                  height={280}
                  colors={['#0ea5e9', '#f59e0b']}
                  slotProps={{
                    legend: { 
                      hidden: false,
                      position: { vertical: 'bottom', horizontal: 'middle' },
                      padding: 5
                    }
                  }}
                />
              </CardContent>
            </Card>

            {/* Department Compliance - Progress Bars */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Building2 className="h-5 w-5 text-purple-600" />
                  Department Performance
                </CardTitle>
                <CardDescription>Compliance rates by department</CardDescription>
              </CardHeader>
              <CardContent className="space-y-5 pt-4">
                {[
                  { dept: 'Safety', rate: 98, color: 'bg-emerald-500' },
                  { dept: 'Operations', rate: 96, color: 'bg-blue-500' },
                  { dept: 'Finance', rate: 94, color: 'bg-cyan-500' },
                  { dept: 'HR', rate: 92, color: 'bg-purple-500' },
                  { dept: 'Engineering', rate: 89, color: 'bg-amber-500' }
                ].map((item) => (
                  <div key={item.dept} className="space-y-2">
                    <div className="flex justify-between items-center">
                      <span className="text-sm font-medium">{item.dept}</span>
                      <span className="text-sm font-semibold text-foreground">{item.rate}%</span>
                    </div>
                    <div className="relative h-2.5 bg-muted rounded-full overflow-hidden">
                      <div 
                        className={`absolute h-full ${item.color} rounded-full transition-all duration-500`}
                        style={{ width: `${item.rate}%` }}
                      />
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Departments Tab - New */}
        <TabsContent value="departments" className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
            {/* Safety Department */}
            <Card className="hover:shadow-xl transition-shadow border-2 hover:border-emerald-200">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg flex items-center gap-2">
                    <div className="p-2 rounded-lg bg-emerald-100">
                      <Shield className="h-5 w-5 text-emerald-600" />
                    </div>
                    Safety
                  </CardTitle>
                  <Badge className="bg-emerald-100 text-emerald-700 hover:bg-emerald-200">98% ✓</Badge>
                </div>
                <CardDescription className="text-xs">Total: 78 documents</CardDescription>
              </CardHeader>
              <CardContent>
                <MuiPieChart
                  series={[{
                    data: [
                      { id: 0, value: 73, label: 'Completed' },
                      { id: 1, value: 4, label: 'Pending' },
                      { id: 2, value: 1, label: 'Stuck' }
                    ],
                    innerRadius: 50,
                    outerRadius: 80,
                    paddingAngle: 3,
                    cornerRadius: 6,
                  }]}
                  height={200}
                  colors={['#10b981', '#f59e0b', '#ef4444']}
                  slotProps={{
                    legend: { 
                      hidden: false,
                      position: { vertical: 'bottom', horizontal: 'middle' },
                      padding: 0,
                      itemMarkWidth: 12,
                      itemMarkHeight: 12,
                      markGap: 4,
                      itemGap: 8,
                      labelStyle: {
                        fontSize: 11,
                      }
                    }
                  }}
                  margin={{ top: 10, bottom: 40, left: 10, right: 10 }}
                />
                <div className="mt-4 space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Completed:</span>
                    <span className="font-semibold text-emerald-600">73</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Pending:</span>
                    <span className="font-semibold text-amber-600">4</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Stuck:</span>
                    <span className="font-semibold text-rose-600">1</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Operations Department */}
            <Card className="hover:shadow-xl transition-shadow border-2 hover:border-blue-200">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg flex items-center gap-2">
                    <div className="p-2 rounded-lg bg-blue-100">
                      <Building2 className="h-5 w-5 text-blue-600" />
                    </div>
                    Operations
                  </CardTitle>
                  <Badge className="bg-blue-100 text-blue-700 hover:bg-blue-200">96% ✓</Badge>
                </div>
                <CardDescription className="text-xs">Total: 156 documents</CardDescription>
              </CardHeader>
              <CardContent>
                <MuiPieChart
                  series={[{
                    data: [
                      { id: 0, value: 150, label: 'Completed' },
                      { id: 1, value: 4, label: 'Pending' },
                      { id: 2, value: 2, label: 'Stuck' }
                    ],
                    innerRadius: 35,
                    outerRadius: 70,
                    paddingAngle: 1,
                    cornerRadius: 3,
                  }]}
                  height={200}
                  colors={['#3b82f6', '#fb923c', '#dc2626']}
                  slotProps={{
                    legend: { 
                      hidden: false,
                      position: { vertical: 'bottom', horizontal: 'middle' },
                      padding: 0,
                      itemMarkWidth: 12,
                      itemMarkHeight: 12,
                      markGap: 4,
                      itemGap: 8,
                      labelStyle: {
                        fontSize: 11,
                      }
                    }
                  }}
                  margin={{ top: 10, bottom: 40, left: 10, right: 10 }}
                />
                <div className="mt-4 space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Completed:</span>
                    <span className="font-semibold text-emerald-600">150</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Pending:</span>
                    <span className="font-semibold text-amber-600">4</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Stuck:</span>
                    <span className="font-semibold text-rose-600">2</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Finance Department */}
            <Card className="hover:shadow-xl transition-shadow border-2 hover:border-purple-200">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg flex items-center gap-2">
                    <div className="p-2 rounded-lg bg-purple-100">
                      <TrendingUp className="h-5 w-5 text-purple-600" />
                    </div>
                    Finance
                  </CardTitle>
                  <Badge className="bg-purple-100 text-purple-700 hover:bg-purple-200">94% ✓</Badge>
                </div>
                <CardDescription className="text-xs">Total: 89 documents</CardDescription>
              </CardHeader>
              <CardContent>
                <MuiPieChart
                  series={[{
                    data: [
                      { id: 0, value: 84, label: 'Completed' },
                      { id: 1, value: 3, label: 'Pending' },
                      { id: 2, value: 2, label: 'Stuck' }
                    ],
                    innerRadius: 0,
                    outerRadius: 75,
                    paddingAngle: 4,
                    cornerRadius: 8,
                  }]}
                  height={200}
                  colors={['#8b5cf6', '#fbbf24', '#f43f5e']}
                  slotProps={{
                    legend: { 
                      hidden: false,
                      position: { vertical: 'bottom', horizontal: 'middle' },
                      padding: 0,
                      itemMarkWidth: 12,
                      itemMarkHeight: 12,
                      markGap: 4,
                      itemGap: 8,
                      labelStyle: {
                        fontSize: 11,
                      }
                    }
                  }}
                  margin={{ top: 10, bottom: 40, left: 10, right: 10 }}
                />
                <div className="mt-4 space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Completed:</span>
                    <span className="font-semibold text-emerald-600">84</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Pending:</span>
                    <span className="font-semibold text-amber-600">3</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Stuck:</span>
                    <span className="font-semibold text-rose-600">2</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Engineering Department */}
            <Card className="hover:shadow-xl transition-shadow border-2 hover:border-cyan-200">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg flex items-center gap-2">
                    <div className="p-2 rounded-lg bg-cyan-100">
                      <FileText className="h-5 w-5 text-cyan-600" />
                    </div>
                    Engineering
                  </CardTitle>
                  <Badge className="bg-cyan-100 text-cyan-700 hover:bg-cyan-200">89% ✓</Badge>
                </div>
                <CardDescription className="text-xs">Total: 134 documents</CardDescription>
              </CardHeader>
              <CardContent>
                <MuiPieChart
                  series={[{
                    data: [
                      { id: 0, value: 119, label: 'Completed' },
                      { id: 1, value: 9, label: 'Pending' },
                      { id: 2, value: 6, label: 'Stuck' }
                    ],
                    innerRadius: 42,
                    outerRadius: 78,
                    paddingAngle: 2.5,
                    cornerRadius: 7,
                  }]}
                  height={200}
                  colors={['#06b6d4', '#fb7185', '#b91c1c']}
                  slotProps={{
                    legend: { 
                      hidden: false,
                      position: { vertical: 'bottom', horizontal: 'middle' },
                      padding: 0,
                      itemMarkWidth: 12,
                      itemMarkHeight: 12,
                      markGap: 4,
                      itemGap: 8,
                      labelStyle: {
                        fontSize: 11,
                      }
                    }
                  }}
                  margin={{ top: 10, bottom: 40, left: 10, right: 10 }}
                />
                <div className="mt-4 space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Completed:</span>
                    <span className="font-semibold text-emerald-600">119</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Pending:</span>
                    <span className="font-semibold text-amber-600">9</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Stuck:</span>
                    <span className="font-semibold text-rose-600">6</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Department Summary */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Building2 className="h-5 w-5 text-indigo-600" />
                Department Compliance Summary
              </CardTitle>
              <CardDescription>Overall status across all departments</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-4">
                  <h4 className="font-semibold text-sm text-muted-foreground">Completion Rate Comparison</h4>
                  <MuiBarChart
                    xAxis={[{
                      scaleType: 'band',
                      data: ['Safety', 'Operations', 'Finance', 'Engineering'],
                    }]}
                    series={[{
                      data: [98, 96, 94, 89],
                      label: 'Compliance %',
                      color: '#6366f1'
                    }]}
                    height={250}
                  />
                </div>
                <div className="space-y-4">
                  <h4 className="font-semibold text-sm text-muted-foreground">Stuck Documents Analysis</h4>
                  <div className="space-y-3 pt-8">
                    {[
                      { dept: 'Engineering', stuck: 6, color: 'bg-rose-500' },
                      { dept: 'Finance', stuck: 2, color: 'bg-orange-500' },
                      { dept: 'Operations', stuck: 2, color: 'bg-amber-500' },
                      { dept: 'Safety', stuck: 1, color: 'bg-yellow-500' }
                    ].map((item) => (
                      <div key={item.dept} className="flex items-center gap-3">
                        <div className="w-32 text-sm font-medium">{item.dept}</div>
                        <div className="flex-1 h-8 bg-muted rounded-lg overflow-hidden relative">
                          <div 
                            className={`h-full ${item.color} flex items-center justify-end pr-2 text-white text-xs font-bold transition-all duration-500`}
                            style={{ width: `${(item.stuck / 6) * 100}%` }}
                          >
                            {item.stuck > 0 && item.stuck}
                          </div>
                        </div>
                        <div className="w-16 text-right text-sm font-semibold text-rose-600">
                          {item.stuck} stuck
                        </div>
                      </div>
                    ))}
                  </div>
                  <div className="mt-6 p-4 bg-rose-50 border border-rose-200 rounded-lg">
                    <div className="flex items-center gap-2 text-rose-700">
                      <AlertTriangle className="h-4 w-4" />
                      <span className="text-sm font-semibold">Total Stuck Documents: 11</span>
                    </div>
                    <p className="text-xs text-rose-600 mt-1">Requires immediate intervention</p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Compliance Status Tab */}
        <TabsContent value="status" className="space-y-6">
          {/* Department Performance Bar Chart */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Building2 className="h-5 w-5 text-indigo-600" />
                Department Submission Performance
              </CardTitle>
              <CardDescription>On-time vs delayed submissions across departments</CardDescription>
            </CardHeader>
            <CardContent>
              <MuiBarChart
                xAxis={[{
                  scaleType: 'band',
                  data: departmentPerformance.map(d => d.department),
                }]}
                series={[
                  { data: departmentPerformance.map(d => d.onTime), label: 'On-Time', color: '#10b981' },
                  { data: departmentPerformance.map(d => d.delayed), label: 'Delayed', color: '#f43f5e' }
                ]}
                height={350}
              />
            </CardContent>
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            {/* Compliance Actions - Card Grid */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CheckCircle className="h-5 w-5 text-teal-600" />
                  Action Workflow Status
                </CardTitle>
                <CardDescription>Current state of compliance directives</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  { label: 'Verified', count: 423, percent: 47, color: 'from-emerald-500 to-teal-500', icon: CheckCircle },
                  { label: 'In Progress', count: 289, percent: 32, color: 'from-blue-500 to-cyan-500', icon: Clock },
                  { label: 'Acknowledged', count: 135, percent: 15, color: 'from-amber-500 to-orange-500', icon: FileText },
                  { label: 'Flagged', count: 52, percent: 6, color: 'from-rose-500 to-pink-500', icon: AlertTriangle }
                ].map((item) => (
                  <div key={item.label} className={`p-4 rounded-xl bg-gradient-to-r ${item.color} bg-opacity-10 border border-opacity-20 hover:shadow-md transition-shadow`}>
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <item.icon className="h-4 w-4" />
                        <span className="font-medium">{item.label}</span>
                      </div>
                      <span className="text-2xl font-bold">{item.count}</span>
                    </div>
                    <div className="relative h-2 bg-black/10 rounded-full overflow-hidden">
                      <div 
                        className={`absolute h-full bg-gradient-to-r ${item.color} rounded-full`}
                        style={{ width: `${item.percent}%` }}
                      />
                    </div>
                    <div className="text-xs text-muted-foreground mt-1">{item.percent}% of total</div>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Issue Severity - Card Grid */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <AlertTriangle className="h-5 w-5 text-orange-600" />
                  Issue Severity Levels
                </CardTitle>
                <CardDescription>Distribution of compliance issues by severity</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  { label: 'Critical', count: 26, percent: 3, color: 'bg-rose-500', ring: 'ring-rose-200' },
                  { label: 'Major', count: 72, percent: 8, color: 'bg-orange-500', ring: 'ring-orange-200' },
                  { label: 'Moderate', count: 189, percent: 21, color: 'bg-amber-500', ring: 'ring-amber-200' },
                  { label: 'Minor', count: 612, percent: 68, color: 'bg-emerald-500', ring: 'ring-emerald-200' }
                ].map((item) => (
                  <div key={item.label} className="flex items-center gap-4 p-3 rounded-lg border hover:bg-muted/50 transition-colors">
                    <div className={`w-12 h-12 rounded-full ${item.color} flex items-center justify-center text-white font-bold ring-4 ${item.ring}`}>
                      {item.count}
                    </div>
                    <div className="flex-1">
                      <div className="flex justify-between items-center mb-1">
                        <span className="font-medium">{item.label}</span>
                        <span className="text-sm text-muted-foreground">{item.percent}%</span>
                      </div>
                      <Progress value={item.percent} className="h-1.5" />
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Directive Sources Tab */}
        <TabsContent value="sources" className="space-y-6">
          {/* Directive Source Bar Chart */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Building2 className="h-5 w-5 text-violet-600" />
                Directive Source Distribution
              </CardTitle>
              <CardDescription>Compliance requirements by regulatory authority</CardDescription>
            </CardHeader>
            <CardContent>
              <MuiBarChart
                xAxis={[{
                  scaleType: 'band',
                  data: ['CMRS', 'MoHUA', 'Internal', 'State Govt'],
                }]}
                series={[{
                  data: [342, 289, 171, 97],
                  label: 'Directives',
                  color: '#8b5cf6'
                }]}
                height={320}
              />
            </CardContent>
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            {/* Source Details with Icons */}
            <Card>
              <CardHeader>
                <CardTitle>Regulatory Authority Details</CardTitle>
                <CardDescription>Overview of compliance directive sources</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  { 
                    name: 'CMRS', 
                    full: 'Commissioner Metro Rail Safety',
                    count: 342,
                    color: 'from-blue-500 to-indigo-500',
                    icon: '🚇'
                  },
                  { 
                    name: 'MoHUA', 
                    full: 'Ministry of Housing & Urban Affairs',
                    count: 289,
                    color: 'from-purple-500 to-pink-500',
                    icon: '🏛️'
                  },
                  { 
                    name: 'Internal', 
                    full: 'KMRL Internal Standards',
                    count: 171,
                    color: 'from-teal-500 to-cyan-500',
                    icon: '📋'
                  },
                  { 
                    name: 'State Govt', 
                    full: 'Government of Kerala',
                    count: 97,
                    color: 'from-amber-500 to-orange-500',
                    icon: '🏢'
                  }
                ].map((source) => (
                  <div key={source.name} className={`p-4 rounded-xl bg-gradient-to-r ${source.color} bg-opacity-5 border hover:shadow-lg transition-all`}>
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-3">
                        <span className="text-2xl">{source.icon}</span>
                        <div>
                          <p className="font-semibold">{source.name}</p>
                          <p className="text-xs text-muted-foreground">{source.full}</p>
                        </div>
                      </div>
                      <div className={`px-3 py-1 rounded-full bg-gradient-to-r ${source.color} text-white font-bold text-sm`}>
                        {source.count}
                      </div>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Compliance Progress with Visual Indicators */}
            <Card>
              <CardHeader>
                <CardTitle>Source-wise Compliance Progress</CardTitle>
                <CardDescription>Adherence rate by regulatory authority</CardDescription>
              </CardHeader>
              <CardContent className="space-y-5">
                {[
                  { name: 'CMRS Directives', rate: 96, color: 'bg-blue-500', gradient: 'from-blue-500 to-indigo-500' },
                  { name: 'MoHUA Requirements', rate: 93, color: 'bg-purple-500', gradient: 'from-purple-500 to-pink-500' },
                  { name: 'Internal Standards', rate: 95, color: 'bg-teal-500', gradient: 'from-teal-500 to-cyan-500' },
                  { name: 'State Government', rate: 91, color: 'bg-amber-500', gradient: 'from-amber-500 to-orange-500' }
                ].map((item) => (
                  <div key={item.name} className="space-y-2">
                    <div className="flex justify-between items-center">
                      <span className="text-sm font-medium">{item.name}</span>
                      <span className={`text-sm font-bold px-2 py-0.5 rounded ${item.color} text-white`}>
                        {item.rate}%
                      </span>
                    </div>
                    <div className="relative h-3 bg-muted rounded-full overflow-hidden">
                      <div 
                        className={`absolute h-full bg-gradient-to-r ${item.gradient} rounded-full shadow-lg transition-all duration-700`}
                        style={{ width: `${item.rate}%` }}
                      />
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>

          {/* Summary Cards */}
          <div className="grid gap-4 md:grid-cols-4">
            {[
              { label: 'Total Directives', value: '899', icon: FileText, color: 'text-blue-600 bg-blue-50' },
              { label: 'Avg Compliance', value: '94%', icon: TrendingUp, color: 'text-emerald-600 bg-emerald-50' },
              { label: 'Active Sources', value: '4', icon: Building2, color: 'text-purple-600 bg-purple-50' },
              { label: 'This Month', value: '+47', icon: Clock, color: 'text-amber-600 bg-amber-50' }
            ].map((stat) => (
              <Card key={stat.label}>
                <CardContent className="pt-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-xs text-muted-foreground">{stat.label}</p>
                      <p className="text-2xl font-bold mt-1">{stat.value}</p>
                    </div>
                    <stat.icon className={`h-10 w-10 p-2 rounded-lg ${stat.color}`} />
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        {/* Critical Alerts Tab */}
        <TabsContent value="alerts" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>⚡ Critical Compliance Alerts</CardTitle>
              <CardDescription>Urgent directives requiring immediate attention</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {criticalAlerts.map((alert) => {
                  const AlertIcon = getAlertIcon(alert.type);
                  return (
                    <div 
                      key={alert.id} 
                      className={`flex items-start gap-4 p-4 rounded-lg border ${getAlertColor(alert.type)}`}
                    >
                      <AlertIcon className="h-5 w-5 mt-0.5" />
                      <div className="flex-1">
                        <p className="font-medium">{alert.message}</p>
                        <div className="flex items-center gap-4 mt-2 text-xs">
                          <span className="font-medium">{alert.department}</span>
                          <span>•</span>
                          <Badge variant="outline" className="text-xs">{alert.source}</Badge>
                          <span>•</span>
                          <span className="text-muted-foreground">{alert.timestamp}</span>
                        </div>
                      </div>
                      <Button size="sm" variant={alert.type === 'critical' ? 'default' : 'outline'}>
                        Take Action
                      </Button>
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>

          {/* Quick Stats */}
          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium">Overdue This Week</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-red-600">3</div>
                <p className="text-xs text-muted-foreground mt-1">Requires urgent action</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium">Due This Month</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-yellow-600">17</div>
                <p className="text-xs text-muted-foreground mt-1">Schedule reviews</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium">Completed Today</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-green-600">12</div>
                <p className="text-xs text-muted-foreground mt-1">Successfully verified</p>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default ComplianceDashboardPage;
