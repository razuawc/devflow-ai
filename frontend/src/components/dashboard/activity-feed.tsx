"use client"

import { formatDateShort, getInitials } from "@/lib/utils"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Skeleton } from "@/components/ui/skeleton"
import { ScrollArea } from "@/components/ui/scroll-area"
import {
  Activity,
  Upload,
  Download,
  Trash2,
  PlusCircle,
  Edit3,
  LogIn,
  Share2,
  type LucideIcon,
} from "lucide-react"

interface ActivityItem {
  id: string
  user: { name: string; email: string; avatar?: string }
  action: string
  target: string
  timestamp: string
  icon?: LucideIcon
}

interface ActivityFeedProps {
  activities: ActivityItem[]
  isLoading?: boolean
}

const actionIcons: Record<string, LucideIcon> = {
  upload: Upload,
  download: Download,
  delete: Trash2,
  create: PlusCircle,
  update: Edit3,
  login: LogIn,
  share: Share2,
}

function getActionIcon(action: string): LucideIcon {
  const key = Object.keys(actionIcons).find((k) =>
    action.toLowerCase().includes(k),
  )
  return key ? actionIcons[key] : Activity
}

export function ActivityFeed({ activities, isLoading }: ActivityFeedProps) {
  if (isLoading) {
    return (
      <div className="space-y-4">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="flex items-start gap-3">
            <Skeleton className="h-9 w-9 rounded-full" />
            <div className="flex-1 space-y-1">
              <Skeleton className="h-4 w-48" />
              <Skeleton className="h-3 w-32" />
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (!activities?.length) {
    return (
      <div className="flex flex-col items-center gap-2 py-8 text-center">
        <Activity className="h-8 w-8 text-muted-foreground/50" />
        <p className="text-sm text-muted-foreground">No recent activity</p>
      </div>
    )
  }

  return (
    <ScrollArea className="h-[400px] pr-4">
      <div className="space-y-4">
        {activities.map((item) => {
          const Icon = item.icon || getActionIcon(item.action)
          return (
            <div key={item.id} className="flex items-start gap-3">
              <Avatar className="h-9 w-9">
                <AvatarImage src={item.user.avatar} alt={item.user.name} />
                <AvatarFallback className="text-xs">
                  {getInitials(item.user.name)}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 space-y-0.5">
                <p className="text-sm">
                  <span className="font-medium">{item.user.name}</span>{" "}
                  <span className="text-muted-foreground">{item.action}</span>{" "}
                  <span className="font-medium">{item.target}</span>
                </p>
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <Icon className="h-3 w-3" />
                  <span>{formatDateShort(item.timestamp)}</span>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </ScrollArea>
  )
}

export function ActivityFeedCompact({
  activities,
  isLoading,
}: ActivityFeedProps) {
  if (isLoading) {
    return (
      <div className="space-y-3">
        {Array.from({ length: 8 }).map((_, i) => (
          <div key={i} className="flex items-center gap-3">
            <Skeleton className="h-2 w-2 rounded-full" />
            <Skeleton className="h-3 flex-1" />
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {activities?.slice(0, 8).map((item) => {
        const Icon = getActionIcon(item.action)
        return (
          <div key={item.id} className="flex items-center gap-3">
            <div className="flex h-2 w-2 shrink-0 items-center justify-center">
              <Icon className="h-4 w-4 text-muted-foreground" />
            </div>
            <p className="flex-1 text-sm leading-tight">
              <span className="font-medium">{item.user.name}</span>{" "}
              <span className="text-muted-foreground">{item.action}</span>
            </p>
            <span className="shrink-0 text-xs text-muted-foreground">
              {formatDateShort(item.timestamp)}
            </span>
          </div>
        )
      })}
    </div>
  )
}
