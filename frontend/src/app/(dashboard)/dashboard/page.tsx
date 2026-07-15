"use client"

import { useState } from "react"
import {
  Users,
  Activity,
  DollarSign,
  Cpu,
  ArrowRight,
  Bot,
  FileText,
  MessageSquare,
  BarChart3,
  Sparkles,
} from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { useAuth } from "@/hooks/use-auth"
import { useDashboardMetrics } from "@/hooks/use-api"
import { formatCurrency, formatNumber } from "@/lib/utils"
import { StatsCard, StatsCardSkeleton } from "@/components/dashboard/stats-card"
import { ActivityFeedCompact } from "@/components/dashboard/activity-feed"
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts"

const revenueData = Array.from({ length: 30 }, (_, i) => ({
  date: new Date(Date.now() - (29 - i) * 86400000).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
  }),
  revenue: Math.floor(Math.random() * 5000) + 1000,
}))

const aiUsageData = Array.from({ length: 7 }, (_, i) => ({
  day: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][i],
  requests: Math.floor(Math.random() * 200) + 50,
  tokens: Math.floor(Math.random() * 500000) + 100000,
}))

const recentActivity = [
  {
    id: "1",
    user: { name: "Sarah Chen", email: "sarah@example.com" },
    action: "uploaded",
    target: "Q4 Report.pdf",
    timestamp: new Date(Date.now() - 5 * 60000).toISOString(),
  },
  {
    id: "2",
    user: { name: "Alex Rivera", email: "alex@example.com" },
    action: "created",
    target: "New Chat Session",
    timestamp: new Date(Date.now() - 15 * 60000).toISOString(),
  },
  {
    id: "3",
    user: { name: "You", email: "user@example.com" },
    action: "generated",
    target: "Summary for Contract_v3",
    timestamp: new Date(Date.now() - 30 * 60000).toISOString(),
  },
  {
    id: "4",
    user: { name: "Maya Johnson", email: "maya@example.com" },
    action: "downloaded",
    target: "Market Analysis.xlsx",
    timestamp: new Date(Date.now() - 60 * 60000).toISOString(),
  },
  {
    id: "5",
    user: { name: "System", email: "system@devflow.ai" },
    action: "completed",
    target: "Document Processing Batch",
    timestamp: new Date(Date.now() - 120 * 60000).toISOString(),
  },
]

const quickActions = [
  { title: "New Chat", icon: MessageSquare, href: "/chat", color: "text-sky-500" },
  { title: "Upload Document", icon: FileText, href: "/documents", color: "text-violet-500" },
  { title: "View Analytics", icon: BarChart3, href: "/analytics", color: "text-emerald-500" },
  { title: "AI Playground", icon: Sparkles, href: "/chat", color: "text-amber-500" },
]

export default function DashboardPage() {
  const { user } = useAuth()
  const { data: metrics, isLoading: metricsLoading } = useDashboardMetrics()

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            Welcome back, {user?.full_name?.split(" ")[0] || "User"}
          </h1>
          <p className="text-muted-foreground">
            Here&apos;s what&apos;s happening with your platform today.
          </p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {metricsLoading ? (
          <>
            <StatsCardSkeleton />
            <StatsCardSkeleton />
            <StatsCardSkeleton />
            <StatsCardSkeleton />
          </>
        ) : (
          <>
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
              title="Revenue"
              value={formatCurrency(metrics?.total_revenue ?? 0)}
              icon={<DollarSign className="h-full w-full" />}
              trend={{
                value: metrics?.revenue_growth ?? 0,
                positive: (metrics?.revenue_growth ?? 0) >= 0,
              }}
              description="this month"
            />
            <StatsCard
              title="AI Requests"
              value={formatNumber(metrics?.ai_requests ?? 0)}
              icon={<Cpu className="h-full w-full" />}
              trend={{
                value: metrics?.request_growth ?? 0,
                positive: (metrics?.request_growth ?? 0) >= 0,
              }}
              description="vs last month"
            />
          </>
        )}
      </div>

      <div className="grid gap-4 lg:grid-cols-7">
        <Card className="lg:col-span-4">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-base">Revenue Overview</CardTitle>
            <span className="text-xs text-muted-foreground">Last 30 days</span>
          </CardHeader>
          <CardContent>
            {metricsLoading ? (
              <Skeleton className="h-[300px] w-full" />
            ) : (
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={revenueData}>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted/30" />
                    <XAxis
                      dataKey="date"
                      fontSize={12}
                      tickLine={false}
                      axisLine={false}
                      className="text-muted-foreground"
                      interval="preserveStartEnd"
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
                    <Line
                      type="monotone"
                      dataKey="revenue"
                      stroke="hsl(var(--primary))"
                      strokeWidth={2}
                      dot={false}
                      activeDot={{ r: 4, className: "fill-primary" }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-base">AI Usage</CardTitle>
            <span className="text-xs text-muted-foreground">This week</span>
          </CardHeader>
          <CardContent>
            {metricsLoading ? (
              <Skeleton className="h-[300px] w-full" />
            ) : (
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={aiUsageData}>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted/30" />
                    <XAxis
                      dataKey="day"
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
                    <Bar
                      dataKey="requests"
                      fill="hsl(var(--primary))"
                      radius={[4, 4, 0, 0]}
                      opacity={0.8}
                    />
                    <Bar
                      dataKey="tokens"
                      fill="hsl(var(--primary))"
                      radius={[4, 4, 0, 0]}
                      opacity={0.3}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-7">
        <Card className="lg:col-span-4">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-base">Recent Activity</CardTitle>
            <Button variant="ghost" size="sm" className="text-xs">
              View all <ArrowRight className="ml-1 h-3 w-3" />
            </Button>
          </CardHeader>
          <CardContent>
            <ActivityFeedCompact activities={recentActivity} />
          </CardContent>
        </Card>

        <Card className="lg:col-span-3">
          <CardHeader>
            <CardTitle className="text-base">Quick Actions</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-3">
              {quickActions.map((action) => {
                const Icon = action.icon
                return (
                  <Button
                    key={action.title}
                    variant="outline"
                    className="flex h-20 flex-col items-center justify-center gap-2"
                    onClick={() => window.location.href = action.href}
                  >
                    <Icon className={`h-5 w-5 ${action.color}`} />
                    <span className="text-xs font-medium">{action.title}</span>
                  </Button>
                )
              })}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
