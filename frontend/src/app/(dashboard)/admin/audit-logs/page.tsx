"use client"

import { useState } from "react"
import {
  ClipboardList,
  ChevronDown,
  ChevronRight,
  Download,
  Filter,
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { DataTable } from "@/components/dashboard/data-table"
import { formatDate } from "@/lib/utils"
import type { ColumnDef } from "@tanstack/react-table"

interface AuditEntry {
  id: string
  action: string
  resource_type: string
  user: { email: string; full_name: string }
  details: Record<string, unknown>
  created_at: string
  ip_address: string
  severity: "info" | "warning" | "error" | "critical"
}

const mockAuditLogs: AuditEntry[] = Array.from({ length: 50 }, (_, i) => ({
  id: `audit-${i}`,
  action: ["user.login", "user.create", "document.upload", "billing.invoice", "settings.update", "admin.user.delete", "org.update"][i % 7],
  resource_type: ["user", "document", "organization", "billing", "settings"][i % 5],
  user: {
    email: [`admin@devflow.ai`, `sarah@acme.com`, `alex@globex.com`][i % 3],
    full_name: [`Admin User`, `Sarah Chen`, `Alex Rivera`][i % 3],
  },
  details: { ip: "192.168.1.1", user_agent: "Mozilla/5.0" },
  created_at: new Date(Date.now() - i * 3600000).toISOString(),
  ip_address: `192.168.${i % 255}.${(i * 7) % 255}`,
  severity: ["info", "info", "warning", "info", "error", "critical", "warning"][i % 7] as AuditEntry["severity"],
}))

const severityVariants: Record<string, "info" | "warning" | "destructive" | "success"> = {
  info: "info",
  warning: "warning",
  error: "destructive",
  critical: "destructive",
}

export default function AuditLogsPage() {
  const [selectedLog, setSelectedLog] = useState<string | null>(null)
  const [actionFilter, setActionFilter] = useState<string>("all")
  const [severityFilter, setSeverityFilter] = useState<string>("all")

  const filteredLogs = mockAuditLogs.filter((log) => {
    if (actionFilter !== "all" && !log.action.includes(actionFilter)) return false
    if (severityFilter !== "all" && log.severity !== severityFilter) return false
    return true
  })

  const handleExport = () => {
    const headers = ["Action", "User", "Resource", "Severity", "Date", "IP"]
    const rows = filteredLogs.map((log) => [
      log.action,
      log.user.email,
      log.resource_type,
      log.severity,
      log.created_at,
      log.ip_address,
    ])
    const csv = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n")
    const blob = new Blob([csv], { type: "text/csv" })
    const url = URL.createObjectURL(blob)
    const a = document.createElement("a")
    a.href = url
    a.download = "audit-logs.csv"
    a.click()
    URL.revokeObjectURL(url)
  }

  const columns: ColumnDef<AuditEntry>[] = [
    {
      id: "expander",
      header: "",
      cell: ({ row }) => (
        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7"
          onClick={() => setSelectedLog(selectedLog === row.original.id ? null : row.original.id)}
        >
          {selectedLog === row.original.id ? (
            <ChevronDown className="h-4 w-4" />
          ) : (
            <ChevronRight className="h-4 w-4" />
          )}
        </Button>
      ),
    },
    {
      accessorKey: "action",
      header: "Action",
      cell: ({ row }) => (
        <span className="text-sm font-mono text-xs">{row.original.action}</span>
      ),
    },
    {
      accessorKey: "user.email",
      header: "User",
      cell: ({ row }) => (
        <div>
          <p className="text-sm">{row.original.user.full_name}</p>
          <p className="text-xs text-muted-foreground">{row.original.user.email}</p>
        </div>
      ),
    },
    {
      accessorKey: "resource_type",
      header: "Resource",
      cell: ({ row }) => (
        <Badge variant="secondary" className="capitalize">
          {row.original.resource_type}
        </Badge>
      ),
    },
    {
      accessorKey: "severity",
      header: "Severity",
      cell: ({ row }) => (
        <Badge variant={severityVariants[row.original.severity] ?? "info"} className="capitalize">
          {row.original.severity}
        </Badge>
      ),
    },
    {
      accessorKey: "created_at",
      header: "Date",
      cell: ({ row }) => (
        <span className="text-sm text-muted-foreground">
          {formatDate(row.original.created_at)}
        </span>
      ),
    },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <ClipboardList className="h-6 w-6 text-primary" />
            <h1 className="text-2xl font-bold tracking-tight">Audit Logs</h1>
          </div>
          <p className="text-muted-foreground mt-1">
            Review all system activity and changes.
          </p>
        </div>
        <Button variant="outline" onClick={handleExport}>
          <Download className="mr-2 h-4 w-4" /> Export
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-muted-foreground" />
          <span className="text-sm text-muted-foreground">Filters:</span>
        </div>
        <Select value={actionFilter} onValueChange={setActionFilter}>
          <SelectTrigger className="h-9 w-[160px]">
            <SelectValue placeholder="Action" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Actions</SelectItem>
            <SelectItem value="user">User Actions</SelectItem>
            <SelectItem value="document">Document Actions</SelectItem>
            <SelectItem value="billing">Billing Actions</SelectItem>
            <SelectItem value="admin">Admin Actions</SelectItem>
          </SelectContent>
        </Select>
        <Select value={severityFilter} onValueChange={setSeverityFilter}>
          <SelectTrigger className="h-9 w-[140px]">
            <SelectValue placeholder="Severity" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Severities</SelectItem>
            <SelectItem value="info">Info</SelectItem>
            <SelectItem value="warning">Warning</SelectItem>
            <SelectItem value="error">Error</SelectItem>
            <SelectItem value="critical">Critical</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-3">
        <DataTable
          columns={columns}
          data={filteredLogs}
          pageSize={20}
          emptyMessage="No audit logs found."
        />

        {selectedLog && (
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Details</CardTitle>
              <CardDescription>Raw event data</CardDescription>
            </CardHeader>
            <CardContent>
              <pre className="overflow-auto rounded-lg bg-muted p-4 text-xs">
                {JSON.stringify(
                  mockAuditLogs.find((l) => l.id === selectedLog)?.details ?? {},
                  null,
                  2,
                )}
              </pre>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}
