"use client"

import { useState } from "react"
import {
  CreditCard,
  Check,
  X,
  ArrowUpCircle,
  ExternalLink,
  Download,
  Loader2,
} from "lucide-react"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { Separator } from "@/components/ui/separator"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useSubscription, useBillingInvoices } from "@/hooks/use-api"
import { formatCurrency, formatDate } from "@/lib/utils"
import { DataTable } from "@/components/dashboard/data-table"
import { Skeleton } from "@/components/ui/skeleton"
import type { ColumnDef } from "@tanstack/react-table"
import type { BillingInvoice } from "@/types"

const planFeatures: Record<string, string[]> = {
  free: ["100 AI requests/mo", "5 documents", "Basic analytics", "Community support"],
  pro: ["1,000 AI requests/mo", "50 documents", "Advanced analytics", "Priority support", "API access", "Custom prompts"],
  team: ["5,000 AI requests/mo", "500 documents", "Real-time analytics", "Dedicated support", "API access", "Custom prompts", "Team collaboration", "SSO"],
  enterprise: ["Unlimited AI requests", "Unlimited documents", "Custom analytics", "24/7 support", "API access", "Custom prompts", "Dedicated infra", "SSO + SAML", "SLA guarantee"],
}

const usageData = [
  { label: "API Calls", used: 847, total: 1000, unit: "calls" },
  { label: "AI Tokens", used: 450000, total: 1000000, unit: "tokens" },
  { label: "Storage", used: 2.4, total: 10, unit: "GB" },
]

export default function BillingPage() {
  const { data: subscription, isLoading: subLoading } = useSubscription()
  const { data: invoicesData, isLoading: invoicesLoading } = useBillingInvoices()

  const [showPortalLoading, setShowPortalLoading] = useState(false)

  const handleManageSubscription = async () => {
    setShowPortalLoading(true)
    await new Promise((r) => setTimeout(r, 1500))
    setShowPortalLoading(false)
  }

  const tier = subscription?.tier ?? "free"
  const features = planFeatures[tier] ?? planFeatures.free

  const invoiceColumns: ColumnDef<BillingInvoice>[] = [
    {
      accessorKey: "id",
      header: "Invoice",
      cell: ({ row }) => (
        <span className="font-mono text-xs">
          {row.original.id.slice(0, 8).toUpperCase()}
        </span>
      ),
    },
    {
      accessorKey: "period_start",
      header: "Period",
      cell: ({ row }) => (
        <span className="text-sm">
          {formatDate(row.original.period_start)} - {formatDate(row.original.period_end)}
        </span>
      ),
    },
    {
      accessorKey: "amount",
      header: "Amount",
      cell: ({ row }) => (
        <span className="font-medium">
          {formatCurrency(row.original.amount)}
        </span>
      ),
    },
    {
      accessorKey: "status",
      header: "Status",
      cell: ({ row }) => {
        const status = row.original.status
        const variant =
          status === "paid" ? "success" : status === "open" ? "warning" : "secondary"
        return <Badge variant={variant}>{status}</Badge>
      },
    },
    {
      id: "actions",
      cell: ({ row }) => (
        <Button
          variant="ghost"
          size="icon"
          className="h-8 w-8"
          disabled={!row.original.pdf_url}
          onClick={() => row.original.pdf_url && window.open(row.original.pdf_url)}
        >
          <Download className="h-4 w-4" />
        </Button>
      ),
    },
  ]

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Billing</h1>
        <p className="text-muted-foreground">
          Manage your subscription and billing information.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="capitalize">{tier} Plan</CardTitle>
                <CardDescription>
                  {subscription?.status === "trialing"
                    ? "Your trial period is active"
                    : "Your current subscription plan"}
                </CardDescription>
              </div>
              <Badge
                variant={
                  subscription?.status === "active" || subscription?.status === "trialing"
                    ? "success"
                    : subscription?.status === "past_due"
                      ? "warning"
                      : "secondary"
                }
                className="capitalize"
              >
                {subscription?.status?.replace("_", " ") ?? "active"}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg border p-4">
              <div className="mb-3 text-sm font-medium">Plan Features</div>
              <div className="grid gap-2 sm:grid-cols-2">
                {features.map((feature) => (
                  <div key={feature} className="flex items-center gap-2 text-sm">
                    <Check className="h-4 w-4 text-emerald-500" />
                    <span>{feature}</span>
                  </div>
                ))}
              </div>
            </div>

            <Separator />

            <div className="space-y-4">
              <h3 className="text-sm font-medium">Usage</h3>
              {usageData.map((item) => (
                <div key={item.label}>
                  <div className="mb-1 flex items-center justify-between text-sm">
                    <span>{item.label}</span>
                    <span className="text-muted-foreground">
                      {item.unit === "GB"
                        ? `${item.used} / ${item.total} ${item.unit}`
                        : `${item.used.toLocaleString()} / ${item.total.toLocaleString()} ${item.unit}`}
                    </span>
                  </div>
                  <Progress
                    value={(item.used / item.total) * 100}
                    indicatorClassName={
                      (item.used / item.total) > 0.8
                        ? "bg-amber-500"
                        : (item.used / item.total) > 0.95
                          ? "bg-red-500"
                          : "bg-primary"
                    }
                  />
                </div>
              ))}
            </div>
          </CardContent>
          <CardFooter className="flex gap-3">
            <Button
              variant="default"
              onClick={handleManageSubscription}
              loading={showPortalLoading}
            >
              <ArrowUpCircle className="mr-2 h-4 w-4" />
              Upgrade Plan
            </Button>
            <Button variant="outline" onClick={handleManageSubscription}>
              <ExternalLink className="mr-2 h-4 w-4" />
              Manage Subscription
            </Button>
          </CardFooter>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Payment Method</CardTitle>
            <CardDescription>Your default payment method</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center gap-3 rounded-lg border p-3">
              <div className="flex h-9 w-14 items-center justify-center rounded bg-muted text-xs font-bold">
                VISA
              </div>
              <div>
                <p className="text-sm font-medium">Visa ending in 4242</p>
                <p className="text-xs text-muted-foreground">Expires 12/26</p>
              </div>
              <Badge variant="success" className="ml-auto text-[10px]">
                Default
              </Badge>
            </div>
            <Button variant="outline" size="sm" className="w-full">
              <CreditCard className="mr-2 h-4 w-4" />
              Update Payment Method
            </Button>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Invoices</CardTitle>
          <CardDescription>View and download your invoices.</CardDescription>
        </CardHeader>
        <CardContent>
          <DataTable
            columns={invoiceColumns}
            data={invoicesData?.items ?? []}
            isLoading={invoicesLoading}
            emptyMessage="No invoices found."
          />
        </CardContent>
      </Card>
    </div>
  )
}
