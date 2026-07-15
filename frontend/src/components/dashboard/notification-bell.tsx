"use client"

import { useState } from "react"
import { Bell, CheckCheck, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { ScrollArea } from "@/components/ui/scroll-area"
import { cn, formatDateShort } from "@/lib/utils"
import { Badge } from "@/components/ui/badge"

interface Notification {
  id: string
  title: string
  description: string
  timestamp: string
  read: boolean
  type: "info" | "warning" | "success" | "error"
}

const sampleNotifications: Notification[] = [
  {
    id: "1",
    title: "New user registered",
    description: "John Doe created an account",
    timestamp: new Date(Date.now() - 5 * 60000).toISOString(),
    read: false,
    type: "info",
  },
  {
    id: "2",
    title: "API limit warning",
    description: "You've used 80% of your monthly API quota",
    timestamp: new Date(Date.now() - 60 * 60000).toISOString(),
    read: false,
    type: "warning",
  },
  {
    id: "3",
    title: "Payment successful",
    description: "Invoice #INV-0042 has been paid",
    timestamp: new Date(Date.now() - 120 * 60000).toISOString(),
    read: true,
    type: "success",
  },
  {
    id: "4",
    title: "Document processed",
    description: "Your document 'Q4 Report' is ready",
    timestamp: new Date(Date.now() - 240 * 60000).toISOString(),
    read: true,
    type: "info",
  },
]

const typeStyles = {
  info: "border-l-sky-500",
  warning: "border-l-amber-500",
  success: "border-l-emerald-500",
  error: "border-l-red-500",
}

export function NotificationBell() {
  const [notifications, setNotifications] = useState(sampleNotifications)
  const unreadCount = notifications.filter((n) => !n.read).length

  const markAllRead = () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })))
  }

  const markRead = (id: string) => {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, read: true } : n)),
    )
  }

  const removeNotification = (id: string) => {
    setNotifications((prev) => prev.filter((n) => n.id !== id))
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" className="relative h-9 w-9">
          <Bell className="h-4 w-4" />
          {unreadCount > 0 && (
            <span className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-destructive text-[10px] font-bold text-destructive-foreground">
              {unreadCount}
            </span>
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent className="w-[380px]" align="end">
        <DropdownMenuLabel className="flex items-center justify-between">
          <span>Notifications</span>
          {unreadCount > 0 && (
            <Button
              variant="ghost"
              size="sm"
              className="h-auto px-2 py-1 text-xs font-normal"
              onClick={markAllRead}
            >
              <CheckCheck className="mr-1 h-3 w-3" />
              Mark all read
            </Button>
          )}
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <ScrollArea className="h-[320px]">
          <DropdownMenuGroup>
            {notifications.length === 0 ? (
              <div className="flex flex-col items-center gap-1 py-8 text-center">
                <Bell className="h-6 w-6 text-muted-foreground/50" />
                <p className="text-sm text-muted-foreground">No notifications</p>
              </div>
            ) : (
              notifications.map((notification) => (
                <DropdownMenuItem
                  key={notification.id}
                  className={cn(
                    "flex cursor-default items-start gap-3 border-l-2 px-4 py-3",
                    !notification.read && "bg-muted/50",
                    typeStyles[notification.type],
                  )}
                  onSelect={(e) => e.preventDefault()}
                >
                  <div
                    className="flex-1"
                    onClick={() => markRead(notification.id)}
                  >
                    <div className="flex items-center gap-2">
                      <p
                        className={cn(
                          "text-sm",
                          !notification.read && "font-medium",
                        )}
                      >
                        {notification.title}
                      </p>
                      {!notification.read && (
                        <Badge variant="info" className="h-1.5 w-1.5 rounded-full p-0" />
                      )}
                    </div>
                    <p className="mt-0.5 text-xs text-muted-foreground">
                      {notification.description}
                    </p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {formatDateShort(notification.timestamp)}
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-6 w-6 shrink-0"
                    onClick={() => removeNotification(notification.id)}
                  >
                    <X className="h-3 w-3" />
                  </Button>
                </DropdownMenuItem>
              ))
            )}
          </DropdownMenuGroup>
        </ScrollArea>
        <DropdownMenuSeparator />
        <DropdownMenuItem className="justify-center text-sm font-medium text-primary">
          View all notifications
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
