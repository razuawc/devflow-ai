"use client"

import { useRouter } from "next/navigation"
import {
  Shield,
  Users,
  Building2,
  DollarSign,
  Activity,
  Clock,
  CheckCircle2,
  AlertTriangle,
  ExternalLink,
} from "lucide-react"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { StatsCard } from "@/components/dashboard/stats-card"
import { HealthCard, SystemHealthSkeleton } from "@/components/admin/health-card"
import { ActivityFeedCompact } from "@/components/dashboard/activity-feed"
import { useDashboardMetrics } from "@/hooks/use-api"
import { formatCurrency, formatNumber } from "@/lib/utils"
import { useAuth } from "@/hooks/use-auth"

const systemHealth = [
  {
    title: "API Services",
    icon: <Activity className="h-4 w-4 text-emerald-500" />,
    metrics: [
      { label: "API Gateway", value: "99.9%", status: "healthy" as const },
      { label: "Auth Service", value: "99.8%", status: "healthy" as const },
      { label: "AI Engine", value: "99.5%", status: "healthy" as const },
      { label: "Document Processor", value: "98.2%", status: "warning" as const },
    ],
  },
  {
    title: "Infrastructure",
    icon: <Activity className="h-4 w-4 text-sky-500" />,
    metrics: [
      { label: "CPU Usage", value: "34%", status: "healthy" as const },
      { label: "Memory", value: "62%", status: "healthy" as const },
      { label: "Storage", value: "71%", status: "warning" as const },
      { label: "Database", value: "45%", status: "healthy" as const },
    ],
  },
  {
    title: "Background Jobs",
    icon: <Activity className="h-4 w-4 text-amber-500" />,
    metrics: [
      { label: "Queue Depth", value: "12", status: "healthy" as const },
      { label: "Processing Rate", value: "45/s", status: "healthy" as const },
      { label: "Failed Jobs (24h)", value: "3", status: "warning" as const },
      { label: "Avg Latency", value: "1.2s", status: "healthy" as const },
    ],
  },
]

const recentRegistrations = [
  {
    id: "1",
    user: { name: "Emily Watson", email: "emily@example.com" },
    action: "registered",
    target: "",
    timestamp: new Date(Date.now() - 2 * 60000).toISOString(),
  },
  {
    id: "2",
    user: { name: "James Park", email: "james@example.com" },
    action: "registered",
    target: "",
    timestamp: new Date(Date.now() - 10 * 60000).toISOString(),
  },
  {
    id: "3",
    user: { name: "Sofia Rodriguez", email: "sofia@example.com" },
    action: "registered",
    target: "",
    timestamp: new Date(Date.now() - 25 * 60000).toISOString(),
  },
  {
    id: "4",
    user: { name: "Liam Chen", email: "liam@example.com" },
    action: "registered",
    target: "",
    timestamp: new Date(Date.now() - 45 * 60000).toISOString(),
  },
]

const quickLinks = [
  { title: "Manage Users", href: "/admin/users", description: "View, edit, and manage all users" },
  { title: "Organizations", href: "/admin/organizations", description: "Manage organizations and tiers" },
  { title: "Audit Logs", href: "/admin/audit-logs", description: "Review system activity" },
  { title: "Feature Flags", href: "/admin/feature-flags", description: "Toggle platform features" },
]

export default function AdminPage() {
  const router = useRouter()
  const { user } = useAuth()
  const { data: metrics, isLoading } = useDashboardMetrics()

  if (user?.role !== "super_admin" && user?.role !== "org_admin") {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <Shield className="h-12 w-12 text-muted-foreground/30" />
        <h2 className="mt-4 text-xl font-semibold">Access Denied</h2>
        <p className="text-muted-foreground">
          You don&apos;t have permission to access this page.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-8">
      <div>
        <div className="flex items-center gap-2">
          <Shield className="h-6 w-6 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Admin Dashboard</h1>
        </div>
        <p className="text-muted-foreground mt-1">
          System overview and management controls.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatsCard
          title="Total Users"
          value={formatNumber(metrics?.total_users ?? 0)}
          icon={<Users className="h-full w-full" />}
          trend={{ value: metrics?.user_growth ?? 0, positive: true }}
        />
        <StatsCard
          title="Organizations"
          value="24"
          icon={<Building2 className="h-full w-full" />}
          description="Across all tiers"
        />
        <StatsCard
          title="Monthly Revenue"
          value={formatCurrency(metrics?.total_revenue ?? 0)}
          icon={<DollarSign className="h-full w-full" />}
          trend={{ value: metrics?.revenue_growth ?? 0, positive: true }}
        />
        <StatsCard
          title="System Uptime"
          value="99.7%"
          icon={<Activity className="h-full w-full" />}
          description="Last 30 days"
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-7">
        <div className="lg:col-span-4 space-y-4">
          {isLoading ? (
            <SystemHealthSkeleton />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {systemHealth.map((health) => (
                <HealthCard
                  key={health.title}
                  title={health.title}
                  icon={health.icon}
                  metrics={health.metrics}
                />
              ))}
            </div>
          )}

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Quick Links</CardTitle>
              <CardDescription>Common admin tasks</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-3 sm:grid-cols-2">
                {quickLinks.map((link) => (
                  <Button
                    key={link.href}
                    variant="outline"
                    className="h-auto justify-between p-4"
                    onClick={() => router.push(link.href)}
                  >
                    <div className="text-left">
                      <p className="text-sm font-medium">{link.title}</p>
                      <p className="text-xs text-muted-foreground">
                        {link.description}
                      </p>
                    </div>
                    <ExternalLink className="h-4 w-4 shrink-0 text-muted-foreground" />
                  </Button>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-3 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Recent Registrations</CardTitle>
            </CardHeader>
            <CardContent>
              <ActivityFeedCompact activities={recentRegistrations} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Job Queue Status</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  <span className="text-sm">Document Processing</span>
                </div>
                <Badge variant="success">Running</Badge>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Clock className="h-4 w-4 text-amber-500" />
                  <span className="text-sm">AI Summary Generation</span>
                </div>
                <Badge variant="warning">Queued (24)</Badge>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  <span className="text-sm">Data Export</span>
                </div>
                <Badge variant="success">Completed</Badge>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-red-500" />
                  <span className="text-sm">Billing Sync</span>
                </div>
                <Badge variant="destructive">Failed</Badge>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
