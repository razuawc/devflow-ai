"use client"

import { usePathname, useRouter } from "next/navigation"
import {
  LayoutDashboard,
  Bot,
  FileText,
  BarChart3,
  Settings,
  CreditCard,
  Shield,
  ChevronLeft,
  ChevronRight,
  Users,
  Building2,
  ClipboardList,
} from "lucide-react"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { useAuth } from "@/hooks/use-auth"
import { getInitials } from "@/lib/utils"
import { Separator } from "@/components/ui/separator"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"

interface NavItem {
  title: string
  href: string
  icon: React.ElementType
  roles?: string[]
}

const navItems: NavItem[] = [
  { title: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { title: "AI Chat", href: "/chat", icon: Bot },
  { title: "Documents", href: "/documents", icon: FileText },
  { title: "Analytics", href: "/analytics", icon: BarChart3 },
  { title: "Settings", href: "/settings", icon: Settings },
  { title: "Billing", href: "/billing", icon: CreditCard },
]

const adminNavItems: NavItem[] = [
  { title: "Admin", href: "/admin", icon: Shield, roles: ["super_admin", "org_admin"] },
  { title: "Users", href: "/admin/users", icon: Users, roles: ["super_admin"] },
  { title: "Organizations", href: "/admin/organizations", icon: Building2, roles: ["super_admin"] },
  { title: "Audit Logs", href: "/admin/audit-logs", icon: ClipboardList, roles: ["super_admin", "org_admin"] },
]

interface SidebarProps {
  collapsed: boolean
  onToggle: () => void
}

export function Sidebar({ collapsed, onToggle }: SidebarProps) {
  const pathname = usePathname()
  const router = useRouter()
  const { user } = useAuth()
  const role = user?.role ?? "user"

  const canSee = (roles?: string[]) => {
    if (!roles || roles.length === 0) return true
    return roles.includes(role)
  }

  const allItems = [
    ...navItems,
    ...adminNavItems.filter((item) => canSee(item.roles)),
  ]

  const handleNavigate = (href: string) => {
    router.push(href)
  }

  return (
    <aside
      className={cn(
        "fixed left-0 top-0 z-40 flex h-screen flex-col border-r bg-background transition-all duration-300",
        collapsed ? "w-[68px]" : "w-[240px]",
      )}
    >
      <div
        className={cn(
          "flex h-14 items-center border-b px-4",
          collapsed ? "justify-center" : "justify-between",
        )}
      >
        {!collapsed && (
          <span className="text-lg font-bold tracking-tight">DevFlow</span>
        )}
        {collapsed && <span className="text-lg font-bold">D</span>}
        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7"
          onClick={onToggle}
        >
          {collapsed ? (
            <ChevronRight className="h-4 w-4" />
          ) : (
            <ChevronLeft className="h-4 w-4" />
          )}
        </Button>
      </div>

      <ScrollArea className="flex-1 px-2 py-3">
        <TooltipProvider delayDuration={0}>
          <nav className="space-y-1">
            {allItems.map((item) => {
              const isActive = pathname === item.href || pathname.startsWith(item.href + "/")
              const Icon = item.icon

              if (collapsed) {
                return (
                  <Tooltip key={item.href}>
                    <TooltipTrigger asChild>
                      <button
                        onClick={() => handleNavigate(item.href)}
                        className={cn(
                          "flex h-10 w-full items-center justify-center rounded-lg text-sm font-medium transition-colors",
                          isActive
                            ? "bg-primary text-primary-foreground"
                            : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
                        )}
                      >
                        <Icon className="h-4 w-4" />
                      </button>
                    </TooltipTrigger>
                    <TooltipContent side="right" className="flex items-center gap-2">
                      {item.title}
                    </TooltipContent>
                  </Tooltip>
                )
              }

              return (
                <button
                  key={item.href}
                  onClick={() => handleNavigate(item.href)}
                  className={cn(
                    "flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
                  )}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {item.title}
                </button>
              )
            })}
          </nav>
        </TooltipProvider>
      </ScrollArea>

      <Separator />

      <div
        className={cn(
          "p-3",
          collapsed && "flex justify-center",
        )}
      >
        <div className={cn("flex items-center gap-3", collapsed && "flex-col")}>
          <Avatar className="h-8 w-8">
            <AvatarImage src={undefined} alt={user?.full_name ?? ""} />
            <AvatarFallback className="text-xs">
              {getInitials(user?.full_name ?? "")}
            </AvatarFallback>
          </Avatar>
          {!collapsed && (
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium leading-tight">
                {user?.full_name || "User"}
              </p>
              <p className="truncate text-xs text-muted-foreground leading-tight capitalize">
                {user?.role?.replace("_", " ") || "User"}
              </p>
            </div>
          )}
        </div>
      </div>
    </aside>
  )
}
