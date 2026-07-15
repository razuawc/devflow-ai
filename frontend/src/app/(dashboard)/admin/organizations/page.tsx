"use client"

import { useState } from "react"
import {
  Building2,
  MoreHorizontal,
  Search,
  Plus,
  ExternalLink,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Label } from "@/components/ui/label"
import { DataTable } from "@/components/dashboard/data-table"
import { formatDate, formatNumber } from "@/lib/utils"
import type { ColumnDef } from "@tanstack/react-table"
import type { Organization } from "@/types"

const mockOrgs: Organization[] = [
  {
    id: "1", name: "Acme Corp", slug: "acme-corp", subscription_tier: "enterprise",
    subscription_status: "active", created_at: "2025-01-15T08:00:00Z", updated_at: "2025-07-01T12:00:00Z",
    member_count: 45, owner_id: "u1",
  },
  {
    id: "2", name: "Globex Inc", slug: "globex-inc", subscription_tier: "team",
    subscription_status: "active", created_at: "2025-02-20T10:00:00Z", updated_at: "2025-07-10T14:00:00Z",
    member_count: 23, owner_id: "u2",
  },
  {
    id: "3", name: "Initech", slug: "initech", subscription_tier: "pro",
    subscription_status: "past_due", created_at: "2025-03-10T09:00:00Z", updated_at: "2025-07-12T16:00:00Z",
    member_count: 8, owner_id: "u3",
  },
  {
    id: "4", name: "Hooli", slug: "hooli", subscription_tier: "enterprise",
    subscription_status: "active", created_at: "2025-04-01T11:00:00Z", updated_at: "2025-07-14T09:00:00Z",
    member_count: 120, owner_id: "u4",
  },
  {
    id: "5", name: "Startup Labs", slug: "startup-labs", subscription_tier: "free",
    subscription_status: "trialing", created_at: "2025-06-01T07:00:00Z", updated_at: "2025-07-15T10:00:00Z",
    member_count: 3, owner_id: "u5",
  },
]

const tierVariants: Record<string, "info" | "success" | "secondary" | "warning"> = {
  enterprise: "info",
  team: "success",
  pro: "secondary",
  free: "warning",
}

const statusVariants: Record<string, "success" | "warning" | "secondary"> = {
  active: "success",
  past_due: "warning",
  trialing: "secondary",
  canceled: "secondary",
}

export default function AdminOrganizationsPage() {
  const [searchQuery, setSearchQuery] = useState("")
  const [tierFilter, setTierFilter] = useState<string>("all")
  const [editDialogOpen, setEditDialogOpen] = useState(false)
  const [selectedOrg, setSelectedOrg] = useState<Organization | null>(null)
  const [editTier, setEditTier] = useState("free")

  const columns: ColumnDef<Organization>[] = [
    {
      accessorKey: "name",
      header: "Organization",
      cell: ({ row }) => (
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-muted">
            <Building2 className="h-4 w-4 text-muted-foreground" />
          </div>
          <div>
            <p className="text-sm font-medium">{row.original.name}</p>
            <p className="text-xs text-muted-foreground">{row.original.slug}</p>
          </div>
        </div>
      ),
    },
    {
      accessorKey: "subscription_tier",
      header: "Tier",
      cell: ({ row }) => {
        const tier = row.original.subscription_tier
        return (
          <Badge variant={tierVariants[tier] ?? "secondary"} className="capitalize">
            {tier}
          </Badge>
        )
      },
    },
    {
      accessorKey: "subscription_status",
      header: "Status",
      cell: ({ row }) => {
        const status = row.original.subscription_status
        return (
          <Badge variant={statusVariants[status] ?? "secondary"}>
            {status.replace("_", " ")}
          </Badge>
        )
      },
    },
    {
      accessorKey: "member_count",
      header: "Members",
      cell: ({ row }) => (
        <span className="text-sm">{formatNumber(row.original.member_count ?? 0)}</span>
      ),
    },
    {
      accessorKey: "created_at",
      header: "Created",
      cell: ({ row }) => (
        <span className="text-sm text-muted-foreground">
          {formatDate(row.original.created_at)}
        </span>
      ),
    },
    {
      id: "actions",
      cell: ({ row }) => (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" className="h-8 w-8">
              <MoreHorizontal className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuLabel>Actions</DropdownMenuLabel>
            <DropdownMenuItem
              onClick={() => {
                setSelectedOrg(row.original)
                setEditTier(row.original.subscription_tier)
                setEditDialogOpen(true)
              }}
            >
              Edit Organization
            </DropdownMenuItem>
            <DropdownMenuItem>View Details</DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="text-destructive">
              Deactivate
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      ),
    },
  ]

  const filteredOrgs = mockOrgs.filter((org) => {
    const matchesSearch = org.name.toLowerCase().includes(searchQuery.toLowerCase())
    const matchesTier = tierFilter === "all" || org.subscription_tier === tierFilter
    return matchesSearch && matchesTier
  })

  const handleSaveEdit = () => {
    setEditDialogOpen(false)
    setSelectedOrg(null)
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Building2 className="h-6 w-6 text-primary" />
            <h1 className="text-2xl font-bold tracking-tight">Organizations</h1>
          </div>
          <p className="text-muted-foreground mt-1">
            Manage all organizations on the platform.
          </p>
        </div>
      </div>

      <DataTable
        columns={columns}
        data={filteredOrgs}
        searchKey="name"
        searchPlaceholder="Search organizations..."
        enableRowSelection
        enableColumnVisibility
        emptyMessage="No organizations found."
      />

      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Organization</DialogTitle>
            <DialogDescription>
              {selectedOrg && `Editing ${selectedOrg.name}`}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            {selectedOrg && (
              <div className="rounded-lg border p-3">
                <div className="flex items-center gap-3">
                  <Building2 className="h-8 w-8 text-muted-foreground" />
                  <div>
                    <p className="font-medium">{selectedOrg.name}</p>
                    <p className="text-sm text-muted-foreground">{selectedOrg.slug}</p>
                  </div>
                </div>
              </div>
            )}
            <div className="space-y-2">
              <Label>Subscription Tier</Label>
              <Select value={editTier} onValueChange={setEditTier}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="free">Free</SelectItem>
                  <SelectItem value="pro">Pro</SelectItem>
                  <SelectItem value="team">Team</SelectItem>
                  <SelectItem value="enterprise">Enterprise</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Subscription Status</Label>
              <Select defaultValue="active">
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="trialing">Trialing</SelectItem>
                  <SelectItem value="past_due">Past Due</SelectItem>
                  <SelectItem value="canceled">Canceled</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleSaveEdit}>Save Changes</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
