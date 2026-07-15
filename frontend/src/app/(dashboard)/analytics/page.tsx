"use client"

import { useState } from "react"
import {
  Users,
  DollarSign,
  Cpu,
  Download,
  Calendar,
  Activity,
} from "lucide-react"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { StatsCard } from "@/components/dashboard/stats-card"
import { useDashboardMetrics } from "@/hooks/use-api"
import { formatCurrency, formatNumber } from "@/lib/utils"
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts"

const revenueChartData = Array.from({ length: 12 }, (_, i) => ({
  month: new Date(2025, i).toLocaleDateString("en-US", { month: "short" }),
  revenue: Math.floor(Math.random() * 15000) + 5000,
}))

const userGrowthData = Array.from({ length: 12 }, (_, i) => ({
  month: new Date(2025, i).toLocaleDateString("en-US", { month: "short" }),
  users: Math.floor(Math.random() * 200) + 50,
}))

const aiUsageBreakdown = [
  { name: "GPT-4", value: 45, color: "#3b82f6" },
  { name: "GPT-3.5", value: 30, color: "#8b5cf6" },
  { name: "Claude", value: 15, color: "#10b981" },
  { name: "Other", value: 10, color: "#f59e0b" },
]

const topUsers = [
  { name: "Sarah Chen", email: "sarah@example.com", requests: 2847, tokens: 1420000 },
  { name: "Alex Rivera", email: "alex@example.com", requests: 2134, tokens: 980000 },
  { name: "Maya Johnson", email: "maya@example.com", requests: 1892, tokens: 875000 },
  { name: "David Kim", email: "david@example.com", requests: 1654, tokens: 720000 },
  { name: "Lisa Patel", email: "lisa@example.com", requests: 1432, tokens: 610000 },
]

export default function AnalyticsPage() {
  const { data: metrics, isLoading: metricsLoading } = useDashboardMetrics()

  const handleExportReport = () => {
    const csv = "Analytics Report\n"
    const blob = new Blob([csv], { type: "text/csv" })
    const url = URL.createObjectURL(blob)
    const a = document.createElement("a")
    a.href = url
    a.download = "analytics-report.csv"
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Analytics</h1>
          <p className="text-muted-foreground">
            Track your platform performance and usage metrics.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-2 text-sm">
            <Calendar className="h-4 w-4 text-muted-foreground" />
            <Input
              type="date"
              className="h-9 w-[140px]"
              defaultValue={new Date(Date.now() - 30 * 86400000).toISOString().split("T")[0]}
            />
            <span className="text-muted-foreground">-</span>
            <Input
              type="date"
              className="h-9 w-[140px]"
              defaultValue={new Date().toISOString().split("T")[0]}
            />
          </div>
          <Button variant="default" size="sm" className="h-9" onClick={handleExportReport}>
            <Download className="mr-2 h-4 w-4" />
            Export Report
          </Button>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatsCard
          title="Total Users"
          value={formatNumber(metrics?.total_users ?? 0)}
          icon={<Users className="h-full w-full" />}
          trend={{ value: metrics?.user_growth ?? 0, positive: (metrics?.user_growth ?? 0) >= 0 }}
          description="vs last month"
        />
        <StatsCard
          title="Active Sessions"
          value={formatNumber(metrics?.active_sessions ?? 0)}
          icon={<Activity className="h-full w-full" />}
          trend={{
            value: metrics?.active_sessions_change ?? 0,
            positive: (metrics?.active_sessions_change ?? 0) >= 0,
          }}
          description="right now"
        />
        <StatsCard
          title="Total Revenue"
          value={formatCurrency(metrics?.total_revenue ?? 0)}
          icon={<DollarSign className="h-full w-full" />}
          trend={{ value: metrics?.revenue_growth ?? 0, positive: (metrics?.revenue_growth ?? 0) >= 0 }}
          description="this month"
        />
        <StatsCard
          title="AI Requests"
          value={formatNumber(metrics?.ai_requests ?? 0)}
          icon={<Cpu className="h-full w-full" />}
          trend={{ value: metrics?.request_growth ?? 0, positive: (metrics?.request_growth ?? 0) >= 0 }}
          description="vs last month"
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-7">
        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle className="text-base">Revenue Overview</CardTitle>
            <CardDescription>Monthly revenue for the current year</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={revenueChartData}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted/30" />
                  <XAxis
                    dataKey="month"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    className="text-muted-foreground"
                  />
                  <YAxis
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    className="text-muted-foreground"
                    tickFormatter={(v) => `$${v}`}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "hsl(var(--popover))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: "8px",
                      fontSize: "12px",
                    }}
                  />
                  <Bar
                    dataKey="revenue"
                    fill="hsl(var(--primary))"
                    radius={[4, 4, 0, 0]}
                    opacity={0.8}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-3">
          <CardHeader>
            <CardTitle className="text-base">User Growth</CardTitle>
            <CardDescription>New user registrations over time</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={userGrowthData}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted/30" />
                  <XAxis
                    dataKey="month"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    className="text-muted-foreground"
                  />
                  <YAxis
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    className="text-muted-foreground"
                  />
                  <Tooltip
                    contentStyle={{
                      background: "hsl(var(--popover))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: "8px",
                      fontSize: "12px",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="users"
                    stroke="hsl(var(--primary))"
                    fill="hsl(var(--primary))"
                    fillOpacity={0.1}
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-7">
        <Card className="lg:col-span-3">
          <CardHeader>
            <CardTitle className="text-base">AI Usage Breakdown</CardTitle>
            <CardDescription>Distribution by model</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={aiUsageBreakdown}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {aiUsageBreakdown.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: "hsl(var(--popover))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: "8px",
                      fontSize: "12px",
                    }}
                  />
                  <Legend
                    verticalAlign="bottom"
                    height={36}
                    formatter={(value) => (
                      <span className="text-xs text-muted-foreground">{value}</span>
                    )}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle className="text-base">Top Users</CardTitle>
            <CardDescription>Users with the most AI requests</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {topUsers.map((user, i) => (
                <div
                  key={user.email}
                  className="flex items-center justify-between"
                >
                  <div className="flex items-center gap-3">
                    <span className="flex h-7 w-7 items-center justify-center rounded-full bg-muted text-xs font-medium">
                      {i + 1}
                    </span>
                    <div>
                      <p className="text-sm font-medium">{user.name}</p>
                      <p className="text-xs text-muted-foreground">{user.email}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-medium">
                      {formatNumber(user.requests)} requests
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {formatNumber(user.tokens)} tokens
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
