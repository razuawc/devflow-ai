"use client"

import { useState } from "react"
import Link from "next/link"
import { Check, X, ArrowRight, HelpCircle } from "lucide-react"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"

interface TierFeature {
  name: string
  included: boolean | string
  tooltip?: string
}

interface PricingTier {
  name: string
  description: string
  monthlyPrice: string
  yearlyPrice: string
  features: TierFeature[]
  cta: string
  ctaHref: string
  popular?: boolean
  highlight?: boolean
}

const tiers: PricingTier[] = [
  {
    name: "Free",
    description: "Perfect for getting started with AI",
    monthlyPrice: "$0",
    yearlyPrice: "$0",
    features: [
      { name: "100 AI conversations/month", included: true },
      { name: "Basic document analysis", included: true },
      { name: "1 team member", included: true },
      { name: "Standard AI models", included: true },
      { name: "Community support", included: true },
      { name: "Advanced document analysis", included: false },
      { name: "Custom AI agents", included: false },
      { name: "API access", included: false },
    ],
    cta: "Get Started",
    ctaHref: "/register",
  },
  {
    name: "Starter",
    description: "For growing teams and startups",
    monthlyPrice: "$29",
    yearlyPrice: "$24",
    popular: true,
    features: [
      { name: "1,000 AI conversations/month", included: true },
      { name: "Advanced document analysis", included: true },
      { name: "5 team members", included: true },
      { name: "Priority AI models", included: true },
      { name: "Email support", included: true },
      { name: "Custom knowledge base", included: true },
      { name: "Custom AI agents", included: false },
      { name: "API access", included: "1,000 requests/day" },
    ],
    cta: "Start Free Trial",
    ctaHref: "/register",
  },
  {
    name: "Professional",
    description: "For power users and scaling businesses",
    monthlyPrice: "$99",
    yearlyPrice: "$79",
    highlight: true,
    features: [
      { name: "10,000 AI conversations/month", included: true },
      { name: "Unlimited document analysis", included: true },
      { name: "Unlimited team members", included: true },
      { name: "All AI models", included: true },
      { name: "Priority support", included: true },
      { name: "Custom AI agents", included: true },
      { name: "API access", included: "10,000 requests/day" },
      { name: "Analytics dashboard", included: true },
      { name: "SSO & audit logs", included: true },
    ],
    cta: "Start Free Trial",
    ctaHref: "/register",
  },
  {
    name: "Enterprise",
    description: "For large organizations with custom needs",
    monthlyPrice: "Custom",
    yearlyPrice: "Custom",
    features: [
      { name: "Unlimited conversations", included: true },
      { name: "Everything in Professional", included: true },
      { name: "Dedicated infrastructure", included: true },
      { name: "Custom AI models", included: true },
      { name: "24/7 phone & email support", included: true },
      { name: "SLA guarantees", included: true },
      { name: "On-premise deployment", included: true },
      { name: "Custom integrations", included: true },
      { name: "Dedicated account manager", included: true },
    ],
    cta: "Contact Sales",
    ctaHref: "#",
  },
]

const comparisonFeatures = [
  {
    category: "Conversations",
    items: [
      { name: "Monthly conversations", free: "100", starter: "1,000", pro: "10,000", enterprise: "Unlimited" },
      { name: "Context window", free: "4K", starter: "8K", pro: "32K", enterprise: "128K" },
      { name: "Conversation history", free: "7 days", starter: "30 days", pro: "90 days", enterprise: "Unlimited" },
    ],
  },
  {
    category: "AI Models",
    items: [
      { name: "Standard models", free: true, starter: true, pro: true, enterprise: true },
      { name: "Priority models", free: false, starter: true, pro: true, enterprise: true },
      { name: "Custom fine-tuned models", free: false, starter: false, pro: false, enterprise: true },
      { name: "Multi-model routing", free: false, starter: false, pro: true, enterprise: true },
    ],
  },
  {
    category: "Security",
    items: [
      { name: "Encryption at rest & in transit", free: true, starter: true, pro: true, enterprise: true },
      { name: "SOC 2 compliance", free: true, starter: true, pro: true, enterprise: true },
      { name: "SSO/SAML", free: false, starter: false, pro: true, enterprise: true },
      { name: "Audit logs", free: false, starter: false, pro: true, enterprise: true },
      { name: "Dedicated infrastructure", free: false, starter: false, pro: false, enterprise: true },
    ],
  },
  {
    category: "Support",
    items: [
      { name: "Community support", free: true, starter: true, pro: true, enterprise: true },
      { name: "Email support", free: false, starter: true, pro: true, enterprise: true },
      { name: "Priority support", free: false, starter: false, pro: true, enterprise: true },
      { name: "24/7 phone support", free: false, starter: false, pro: false, enterprise: true },
      { name: "Dedicated account manager", free: false, starter: false, pro: false, enterprise: true },
    ],
  },
]

function renderFeatureValue(value: boolean | string) {
  if (typeof value === "boolean") {
    return value ? (
      <Check className="mx-auto h-4 w-4 text-emerald-500" />
    ) : (
      <X className="mx-auto h-4 w-4 text-muted-foreground/50" />
    )
  }
  return <span className="text-sm">{value}</span>
}

export default function PricingPage() {
  const [billingCycle, setBillingCycle] = useState<"monthly" | "yearly">("monthly")

  return (
    <div className="flex flex-col">
      {/* Header */}
      <section className="py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 text-center sm:px-6 lg:px-8">
          <Badge variant="secondary" className="mb-4 rounded-full px-4 py-1.5">
            Pricing
          </Badge>
          <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
            Simple, transparent pricing
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-lg text-muted-foreground">
            Choose the perfect plan for your team. No hidden fees, no surprises. Upgrade or
            downgrade at any time.
          </p>

          {/* Billing Toggle */}
          <div className="mt-8 flex items-center justify-center gap-4">
            <button
              type="button"
              onClick={() => setBillingCycle("monthly")}
              className={cn(
                "text-sm font-medium transition-colors",
                billingCycle === "monthly" ? "text-foreground" : "text-muted-foreground",
              )}
            >
              Monthly
            </button>
            <div
              className="flex h-7 w-12 cursor-pointer items-center rounded-full border-2 border-border"
              onClick={() =>
                setBillingCycle(billingCycle === "monthly" ? "yearly" : "monthly")
              }
              role="switch"
              aria-checked={billingCycle === "yearly"}
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  setBillingCycle(billingCycle === "monthly" ? "yearly" : "monthly")
                }
              }}
            >
              <div
                className={cn(
                  "h-5 w-5 rounded-full bg-primary transition-transform",
                  billingCycle === "yearly" ? "translate-x-5.5" : "translate-x-0.5",
                )}
              />
            </div>
            <button
              type="button"
              onClick={() => setBillingCycle("yearly")}
              className={cn(
                "text-sm font-medium transition-colors",
                billingCycle === "yearly" ? "text-foreground" : "text-muted-foreground",
              )}
            >
              Yearly{" "}
              <Badge variant="success" className="ml-1 text-xs">
                Save 20%
              </Badge>
            </button>
          </div>
        </div>
      </section>

      {/* Pricing Cards */}
      <section className="pb-20 sm:pb-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid gap-6 lg:grid-cols-4">
            {tiers.map((tier) => {
              const price =
                billingCycle === "monthly" ? tier.monthlyPrice : tier.yearlyPrice
              const isCustom = price === "Custom"

              return (
                <Card
                  key={tier.name}
                  className={cn(
                    "relative flex flex-col",
                    tier.popular && "border-primary shadow-lg",
                    tier.highlight &&
                      "border-2 border-primary shadow-xl scale-[1.02] lg:scale-105",
                  )}
                >
                  {(tier.popular || tier.highlight) && (
                    <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                      <Badge className="rounded-full px-3 py-1">
                        {tier.highlight ? "Best Value" : "Most Popular"}
                      </Badge>
                    </div>
                  )}
                  <CardHeader className="text-center">
                    <CardTitle className="text-xl">{tier.name}</CardTitle>
                    <CardDescription>{tier.description}</CardDescription>
                    <div className="mt-4">
                      {isCustom ? (
                        <span className="text-4xl font-bold">{price}</span>
                      ) : (
                        <>
                          <span className="text-4xl font-bold">{price}</span>
                          <span className="ml-1 text-sm text-muted-foreground">/month</span>
                          {billingCycle === "yearly" && !isCustom && (
                            <p className="mt-1 text-xs text-muted-foreground line-through">
                              {tier.monthlyPrice}/mo
                            </p>
                          )}
                        </>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent className="flex-1">
                    <ul className="space-y-3">
                      {tier.features.map((feature) => (
                        <li key={feature.name} className="flex items-center gap-2">
                          {feature.included ? (
                            <Check className="h-4 w-4 shrink-0 text-emerald-500" />
                          ) : (
                            <X className="h-4 w-4 shrink-0 text-muted-foreground/50" />
                          )}
                          <span
                            className={cn(
                              "text-sm",
                              !feature.included && "text-muted-foreground/50",
                            )}
                          >
                            {feature.name}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                  <CardFooter>
                    <Button
                      className="w-full"
                      variant={tier.popular || tier.highlight ? "default" : "outline"}
                      size="lg"
                      asChild
                    >
                      <Link href={tier.ctaHref}>
                        {tier.cta}{" "}
                        <ArrowRight className="ml-1 h-4 w-4" />
                      </Link>
                    </Button>
                  </CardFooter>
                </Card>
              )
            })}
          </div>
        </div>
      </section>

      {/* Feature Comparison Table */}
      <section className="border-t border-border bg-muted/30 py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Compare plans in detail
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              See exactly what each plan includes.
            </p>
          </div>

          <div className="mt-12 overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b">
                  <th className="py-4 pr-4 text-left text-sm font-medium text-muted-foreground">
                    Feature
                  </th>
                  <th className="p-4 text-center text-sm font-medium">Free</th>
                  <th className="p-4 text-center text-sm font-medium">Starter</th>
                  <th className="p-4 text-center text-sm font-medium text-primary">Professional</th>
                  <th className="p-4 text-center text-sm font-medium">Enterprise</th>
                </tr>
              </thead>
              <tbody>
                {comparisonFeatures.map((group) => (
                  <>
                    <tr key={group.category} className="border-b">
                      <td
                        colSpan={5}
                        className="py-4 pr-4 text-sm font-semibold"
                      >
                        {group.category}
                      </td>
                    </tr>
                    {group.items.map((item) => (
                      <tr key={item.name} className="border-b last:border-0">
                        <td className="flex items-center gap-1 py-3 pr-4 text-sm">
                          {item.name}
                        </td>
                        <td className="p-3 text-center">
                          {renderFeatureValue(item.free)}
                        </td>
                        <td className="p-3 text-center">
                          {renderFeatureValue(item.starter)}
                        </td>
                        <td className="p-3 text-center">
                          {renderFeatureValue(item.pro)}
                        </td>
                        <td className="p-3 text-center">
                          {renderFeatureValue(item.enterprise)}
                        </td>
                      </tr>
                    ))}
                  </>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Enterprise CTA */}
      <section className="py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-primary/20 via-primary/10 to-background p-8 text-center sm:p-16">
            <div className="relative">
              <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
                Need a custom plan?
              </h2>
              <p className="mx-auto mt-4 max-w-xl text-lg text-muted-foreground">
                Get a tailored plan with custom pricing, dedicated support, and enterprise-grade
                infrastructure.
              </p>
              <div className="mt-8 flex flex-col items-center justify-center gap-4 sm:flex-row">
                <Button size="lg" className="gap-2 text-base">
                  Contact Sales <ArrowRight className="h-4 w-4" />
                </Button>
                <Button size="lg" variant="outline" className="text-base" asChild>
                  <Link href="/register">Start Free Trial</Link>
                </Button>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
