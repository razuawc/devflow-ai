"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { Search, Menu, Command } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command"
import { NotificationBell } from "./notification-bell"
import { UserNav } from "./user-nav"
import { cn } from "@/lib/utils"

interface HeaderProps {
  onMobileMenuToggle: () => void
}

export function Header({ onMobileMenuToggle }: HeaderProps) {
  const router = useRouter()
  const [commandOpen, setCommandOpen] = useState(false)

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.key === "k" && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        setCommandOpen((open) => !open)
      }
    }
    document.addEventListener("keydown", down)
    return () => document.removeEventListener("keydown", down)
  }, [])

  const commands = [
    { name: "Dashboard", href: "/dashboard", keywords: "home overview" },
    { name: "AI Chat", href: "/chat", keywords: "conversation messages" },
    { name: "Documents", href: "/documents", keywords: "files upload" },
    { name: "Analytics", href: "/analytics", keywords: "stats charts reports" },
    { name: "Settings", href: "/settings", keywords: "preferences profile" },
    { name: "Billing", href: "/billing", keywords: "payment subscription plan" },
    { name: "Admin", href: "/admin", keywords: "management users" },
  ]

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center gap-4 border-b bg-background/95 px-4 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <Button
        variant="ghost"
        size="icon"
        className="h-9 w-9 md:hidden"
        onClick={onMobileMenuToggle}
      >
        <Menu className="h-4 w-4" />
        <span className="sr-only">Toggle menu</span>
      </Button>

      <button
        onClick={() => setCommandOpen(true)}
        className={cn(
          "relative flex h-9 w-full max-w-sm items-center gap-2 rounded-md border bg-muted/50 px-3 py-1.5 text-sm text-muted-foreground transition-colors hover:bg-muted",
        )}
      >
        <Search className="h-4 w-4 shrink-0" />
        <span className="flex-1 text-left">Search...</span>
        <kbd className="pointer-events-none hidden select-none items-center gap-1 rounded border bg-muted px-1.5 font-mono text-[10px] font-medium opacity-100 sm:flex">
          <Command className="h-3 w-3" />
          K
        </kbd>
      </button>

      <div className="flex flex-1 items-center justify-end gap-2">
        <NotificationBell />
        <UserNav />
      </div>

      <CommandDialog open={commandOpen} onOpenChange={setCommandOpen}>
        <CommandInput placeholder="Search pages..." />
        <CommandList>
          <CommandEmpty>No results found.</CommandEmpty>
          <CommandGroup heading="Pages">
            {commands.map((cmd) => (
              <CommandItem
                key={cmd.href}
                value={`${cmd.name} ${cmd.keywords}`}
                onSelect={() => {
                  router.push(cmd.href)
                  setCommandOpen(false)
                }}
              >
                <Search className="mr-2 h-4 w-4" />
                {cmd.name}
              </CommandItem>
            ))}
          </CommandGroup>
        </CommandList>
      </CommandDialog>
    </header>
  )
}
