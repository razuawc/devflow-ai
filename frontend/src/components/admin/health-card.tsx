"use client"

import { cn } from "@/lib/utils"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { Activity, CheckCircle2, AlertTriangle, XCircle } from "lucide-react"

type HealthStatus = "healthy" | "warning" | "critical" | "unknown"

interface HealthMetric {
  label: string
  value: string | number
  status: HealthStatus
  description?: string
}

interface HealthCardProps {
  title: string
  metrics: HealthMetric[]
  isLoading?: boolean
  icon?: React.ReactNode
}

const statusConfig = {
  healthy: {
    icon: CheckCircle2,
    color: "text-emerald-500",
    bg: "bg-emerald-500/10",
    label: "Healthy",
  },
  warning: {
    icon: AlertTriangle,
    color: "text-amber-500",
    bg: "bg-amber-500/10",
    label: "Warning",
  },
  critical: {
    icon: XCircle,
    color: "text-red-500",
    bg: "bg-red-500/10",
    label: "Critical",
  },
  unknown: {
    icon: Activity,
    color: "text-muted-foreground",
    bg: "bg-muted",
    label: "Unknown",
  },
}

function HealthStatusBadge({ status }: { status: HealthStatus }) {
  const config = statusConfig[status]
  const Icon = config.icon
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium",
        config.bg,
        config.color,
      )}
    >
      <Icon className="h-3 w-3" />
      {config.label}
    </span>
  )
}

export function HealthCard({ title, metrics, isLoading, icon }: HealthCardProps) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between pb-3">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        {icon}
      </CardHeader>
      <CardContent className="space-y-3">
        {isLoading
          ? Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="flex items-center justify-between">
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-4 w-16" />
              </div>
            ))
          : metrics.map((metric) => (
              <div
                key={metric.label}
                className="flex items-center justify-between"
              >
                <div className="flex items-center gap-2">
                  <span className="text-sm text-muted-foreground">
                    {metric.label}
                  </span>
                  {metric.description && (
                    <span className="text-xs text-muted-foreground/60">
                      {metric.description}
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium">{metric.value}</span>
                  <HealthStatusBadge status={metric.status} />
                </div>
              </div>
            ))}
      </CardContent>
    </Card>
  )
}

export function SystemHealthSkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: 3 }).map((_, i) => (
        <Card key={i}>
          <CardHeader>
            <Skeleton className="h-4 w-32" />
          </CardHeader>
          <CardContent className="space-y-3">
            {Array.from({ length: 3 }).map((_, j) => (
              <div key={j} className="flex items-center justify-between">
                <Skeleton className="h-3 w-20" />
                <Skeleton className="h-3 w-14" />
              </div>
            ))}
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
