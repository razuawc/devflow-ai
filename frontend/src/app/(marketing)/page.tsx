"use client"

import { useRef, useState } from "react"
import Link from "next/link"
import {
  ArrowRight,
  Bot,
  ChevronDown,
  Cpu,
  FileText,
  Layers,
  MessageSquare,
  Shield,
  Sparkles,
  Check,
  Star,
  ChevronUp,
  Play,
} from "lucide-react"
import { motion, useInView } from "framer-motion"

import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { cn } from "@/lib/utils"

const fadeIn = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.5 } },
}

const stagger = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 },
  },
}

function SectionHeading({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <motion.div
      initial="hidden"
      whileInView="visible"
      viewport={{ once: true, margin: "-100px" }}
      variants={fadeIn}
      className="mx-auto max-w-2xl text-center"
    >
      <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">{title}</h2>
      {subtitle && <p className="mt-4 text-lg text-muted-foreground">{subtitle}</p>}
    </motion.div>
  )
}

function AnimateIn({
  children,
  className,
  delay = 0,
}: {
  children: React.ReactNode
  className?: string
  delay?: number
}) {
  const ref = useRef(null)
  const isInView = useInView(ref, { once: true, margin: "-50px" })
  return (
    <div
      ref={ref}
      className={className}
      style={{
        opacity: isInView ? 1 : 0,
        transform: isInView ? "translateY(0)" : "translateY(20px)",
        transition: `all 0.5s ease-out ${delay}s`,
      }}
    >
      {children}
    </div>
  )
}

const features = [
  {
    icon: MessageSquare,
    title: "AI Chat & Conversations",
    description: "Engage in natural conversations with our advanced AI models. Context-aware responses that understand your business.",
    color: "text-blue-500",
    bg: "bg-blue-500/10",
  },
  {
    icon: FileText,
    title: "Document Analysis",
    description: "Upload and analyze documents instantly. Extract insights, summarize content, and generate reports automatically.",
    color: "text-violet-500",
    bg: "bg-violet-500/10",
  },
  {
    icon: Cpu,
    title: "Multi-Model Support",
    description: "Access multiple AI models through a single interface. Choose the best model for each specific task.",
    color: "text-emerald-500",
    bg: "bg-emerald-500/10",
  },
  {
    icon: Shield,
    title: "Enterprise Security",
    description: "SOC 2 compliant with end-to-end encryption. Your data stays private and secure at all times.",
    color: "text-amber-500",
    bg: "bg-amber-500/10",
  },
  {
    icon: Layers,
    title: "Team Collaboration",
    description: "Share conversations, documents, and insights across your team. Built for collaboration from the ground up.",
    color: "text-rose-500",
    bg: "bg-rose-500/10",
  },
  {
    icon: Bot,
    title: "Custom AI Agents",
    description: "Create and deploy custom AI agents trained on your data. Automate complex workflows with ease.",
    color: "text-cyan-500",
    bg: "bg-cyan-500/10",
  },
]

const steps = [
  {
    number: "01",
    title: "Create your workspace",
    description: "Sign up and set up your workspace in minutes. Invite your team and customize your AI agents.",
  },
  {
    number: "02",
    title: "Connect your data",
    description: "Upload documents, connect your knowledge base, and configure your AI models for your specific needs.",
  },
  {
    number: "03",
    title: "Start building",
    description: "Use our powerful AI tools to automate tasks, generate content, and unlock insights from your data.",
  },
]

const tiers = [
  {
    name: "Free",
    price: { monthly: "$0", yearly: "$0" },
    description: "Perfect for getting started",
    features: [
      "100 AI conversations/month",
      "Basic document analysis",
      "1 team member",
      "Community support",
      "Standard AI models",
    ],
    cta: "Get Started",
    popular: false,
  },
  {
    name: "Starter",
    price: { monthly: "$29", yearly: "$24" },
    description: "For growing teams",
    features: [
      "1,000 AI conversations/month",
      "Advanced document analysis",
      "5 team members",
      "Email support",
      "Priority AI models",
      "Custom knowledge base",
    ],
    cta: "Start Free Trial",
    popular: true,
  },
  {
    name: "Professional",
    price: { monthly: "$99", yearly: "$79" },
    description: "For power users",
    features: [
      "10,000 AI conversations/month",
      "Unlimited document analysis",
      "Unlimited team members",
      "Priority support",
      "All AI models",
      "Custom AI agents",
      "API access",
      "Analytics dashboard",
    ],
    cta: "Start Free Trial",
    popular: false,
  },
]

const testimonials = [
  {
    name: "Sarah Johnson",
    role: "CTO, TechStart Inc.",
    avatar: "SJ",
    content:
      "DevFlow AI has transformed how our team works. The AI agents handle customer queries instantly, reducing response time by 80%.",
    rating: 5,
  },
  {
    name: "Michael Chen",
    role: "VP Engineering, DataFlow Corp",
    avatar: "MC",
    content:
      "The document analysis feature alone saved us hundreds of hours. We went from manual review to automated insights in days.",
    rating: 5,
  },
  {
    name: "Emily Rodriguez",
    role: "Product Lead, CloudScale",
    avatar: "ER",
    content:
      "Multi-model support is a game-changer. We use different models for different tasks and pay only for what we need.",
    rating: 5,
  },
]

const faqs = [
  {
    question: "What AI models do you support?",
    answer:
      "We support multiple leading AI models including GPT-4, Claude, and our own fine-tuned models. You can choose the best model for each specific task or let our intelligent routing system select the optimal model automatically.",
  },
  {
    question: "How is my data protected?",
    answer:
      "We take security seriously. All data is encrypted at rest and in transit. We are SOC 2 compliant, and your data is never used to train our models. We offer enterprise-grade security with SSO, audit logs, and role-based access control.",
  },
  {
    question: "Can I cancel at any time?",
    answer:
      "Absolutely. You can upgrade, downgrade, or cancel your subscription at any time. There are no long-term contracts or hidden fees. If you cancel, you'll retain access to paid features until the end of your billing period.",
  },
  {
    question: "Do you offer a free trial?",
    answer:
      "Yes! We offer a 14-day free trial on our Starter plan with no credit card required. You get full access to all features during the trial period, and you can upgrade or cancel at any time.",
  },
  {
    question: "How does billing work?",
    answer:
      "Billing is simple and transparent. You can choose monthly or annual billing. Annual plans come with a significant discount. We accept major credit cards and invoice for enterprise plans.",
  },
]

export default function LandingPage() {
  const [openFaq, setOpenFaq] = useState<number | null>(null)
  const [billingCycle, setBillingCycle] = useState<"monthly" | "yearly">("monthly")

  return (
    <div className="flex flex-col">
      {/* Hero Section */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-grid opacity-[0.02]" />
        <div className="absolute left-1/2 top-0 -translate-x-1/2 w-[800px] h-[800px] rounded-full bg-primary/5 blur-3xl" />

        <div className="relative mx-auto max-w-7xl px-4 pb-20 pt-16 sm:px-6 sm:pb-24 sm:pt-24 lg:px-8 lg:pb-32 lg:pt-32">
          <motion.div
            initial="hidden"
            animate="visible"
            variants={stagger}
            className="mx-auto max-w-3xl text-center"
          >
            <motion.div variants={fadeIn} className="mb-6 flex justify-center">
              <Badge variant="secondary" className="gap-1 rounded-full px-4 py-1.5 text-sm">
                <Sparkles className="h-3.5 w-3.5 text-primary" />
                <span>AI-Powered SaaS Platform</span>
              </Badge>
            </motion.div>

            <motion.h1
              variants={fadeIn}
              className="text-4xl font-bold tracking-tight sm:text-5xl md:text-6xl lg:text-7xl"
            >
              Build Faster with{" "}
              <span className="bg-gradient-to-r from-primary via-primary/80 to-blue-400 bg-clip-text text-transparent">
                AI-Powered
              </span>{" "}
              Intelligence
            </motion.h1>

            <motion.p
              variants={fadeIn}
              className="mt-6 text-lg leading-8 text-muted-foreground sm:text-xl"
            >
              DevFlow AI provides enterprise-grade AI tools to automate workflows, analyze documents, and
              supercharge your team&apos;s productivity.
            </motion.p>

            <motion.div
              variants={fadeIn}
              className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row"
            >
              <Button size="lg" className="gap-2 text-base" asChild>
                <Link href="/register">
                  Get Started Free <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button size="lg" variant="outline" className="gap-2 text-base">
                <Play className="h-4 w-4" />
                Watch Demo
              </Button>
            </motion.div>

            <motion.p variants={fadeIn} className="mt-4 text-sm text-muted-foreground">
              Free plan included. No credit card required.
            </motion.p>
          </motion.div>

          {/* Feature Preview */}
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.8, duration: 0.6 }}
            className="mx-auto mt-16 max-w-5xl"
          >
            <div className="relative overflow-hidden rounded-xl border bg-card shadow-2xl">
              <div className="aspect-[16/9] bg-gradient-to-br from-primary/5 via-background to-primary/5" />
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="glass-card rounded-xl p-6 text-center">
                  <Bot className="mx-auto h-12 w-12 text-primary" />
                  <p className="mt-2 text-sm font-medium">AI Chat Interface Preview</p>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="border-t border-border py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            title="Everything you need to build with AI"
            subtitle="Powerful features designed to help you work smarter, not harder."
          />

          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={stagger}
            className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-3"
          >
            {features.map((feature, index) => (
              <motion.div key={feature.title} variants={fadeIn}>
                <Card className="group h-full transition-shadow hover:shadow-md">
                  <CardHeader>
                    <div
                      className={cn(
                        "flex h-12 w-12 items-center justify-center rounded-lg",
                        feature.bg,
                      )}
                    >
                      <feature.icon className={cn("h-6 w-6", feature.color)} />
                    </div>
                    <CardTitle className="mt-4">{feature.title}</CardTitle>
                    <CardDescription className="mt-2">{feature.description}</CardDescription>
                  </CardHeader>
                </Card>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* How It Works */}
      <section className="border-t border-border bg-muted/30 py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            title="How it works"
            subtitle="Get started in minutes. Three simple steps to AI-powered productivity."
          />

          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={stagger}
            className="relative mt-16 grid gap-8 md:grid-cols-3"
          >
            {steps.map((step, index) => (
              <motion.div key={step.number} variants={fadeIn} className="relative">
                <div className="flex flex-col items-center text-center">
                  <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10 text-2xl font-bold text-primary">
                    {step.number}
                  </div>
                  {index < steps.length - 1 && (
                    <div className="hidden md:block absolute left-[60%] top-8 w-[80%]">
                      <div className="border-t-2 border-dashed border-border" />
                    </div>
                  )}
                  <h3 className="mt-6 text-xl font-semibold">{step.title}</h3>
                  <p className="mt-3 text-muted-foreground">{step.description}</p>
                </div>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Pricing Section */}
      <section id="pricing" className="border-t border-border py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            title="Simple, transparent pricing"
            subtitle="Choose the plan that fits your needs. No hidden fees."
          />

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
              className="flex h-6 w-11 cursor-pointer items-center rounded-full border-2 border-border"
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
                  "h-4 w-4 rounded-full bg-primary transition-transform",
                  billingCycle === "yearly" ? "translate-x-5" : "translate-x-0.5",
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
              Yearly <span className="text-emerald-500">-20%</span>
            </button>
          </div>

          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={stagger}
            className="mt-10 grid gap-6 md:grid-cols-3"
          >
            {tiers.map((tier) => (
              <motion.div key={tier.name} variants={fadeIn}>
                <Card
                  className={cn(
                    "relative flex h-full flex-col",
                    tier.popular && "border-primary shadow-lg",
                  )}
                >
                  {tier.popular && (
                    <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                      <Badge className="rounded-full px-3 py-1">Most Popular</Badge>
                    </div>
                  )}
                  <CardHeader>
                    <CardTitle>{tier.name}</CardTitle>
                    <CardDescription>{tier.description}</CardDescription>
                    <div className="mt-4">
                      <span className="text-4xl font-bold">
                        {billingCycle === "monthly" ? tier.price.monthly : tier.price.yearly}
                      </span>
                      <span className="ml-1 text-sm text-muted-foreground">/month</span>
                    </div>
                  </CardHeader>
                  <CardContent className="flex-1">
                    <ul className="space-y-3">
                      {tier.features.map((feature) => (
                        <li key={feature} className="flex items-start gap-2 text-sm">
                          <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                          <span>{feature}</span>
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                  <CardFooter>
                    <Button
                      className="w-full"
                      variant={tier.popular ? "default" : "outline"}
                      asChild
                    >
                      <Link href="/register">{tier.cta}</Link>
                    </Button>
                  </CardFooter>
                </Card>
              </motion.div>
            ))}
          </motion.div>

          <AnimateIn className="mt-10 text-center">
            <p className="text-sm text-muted-foreground">
              Need a custom plan?{" "}
              <Link href="#" className="font-medium text-primary underline-offset-4 hover:underline">
                Contact us
              </Link>
            </p>
          </AnimateIn>
        </div>
      </section>

      {/* Testimonials */}
      <section className="border-t border-border bg-muted/30 py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            title="Loved by teams worldwide"
            subtitle="See what our customers have to say about DevFlow AI."
          />

          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={stagger}
            className="mt-16 grid gap-6 md:grid-cols-3"
          >
            {testimonials.map((testimonial) => (
              <motion.div key={testimonial.name} variants={fadeIn}>
                <Card className="h-full">
                  <CardHeader>
                    <div className="flex gap-1">
                      {Array.from({ length: testimonial.rating }).map((_, i) => (
                        <Star
                          key={i}
                          className="h-4 w-4 fill-amber-400 text-amber-400"
                        />
                      ))}
                    </div>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm leading-relaxed text-muted-foreground">
                      &ldquo;{testimonial.content}&rdquo;
                    </p>
                  </CardContent>
                  <CardFooter>
                    <div className="flex items-center gap-3">
                      <Avatar className="h-10 w-10">
                        <AvatarImage src="" alt={testimonial.name} />
                        <AvatarFallback>{testimonial.avatar}</AvatarFallback>
                      </Avatar>
                      <div>
                        <p className="text-sm font-medium">{testimonial.name}</p>
                        <p className="text-xs text-muted-foreground">{testimonial.role}</p>
                      </div>
                    </div>
                  </CardFooter>
                </Card>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* FAQ */}
      <section className="border-t border-border py-20 sm:py-28">
        <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            title="Frequently asked questions"
            subtitle="Everything you need to know about DevFlow AI."
          />

          <dl className="mt-12 space-y-4">
            {faqs.map((faq, index) => (
              <AnimateIn key={index} delay={index * 0.05}>
                <div className="rounded-lg border">
                  <dt>
                    <button
                      type="button"
                      onClick={() => setOpenFaq(openFaq === index ? null : index)}
                      className="flex w-full items-center justify-between px-5 py-4 text-left"
                    >
                      <span className="font-medium">{faq.question}</span>
                      {openFaq === index ? (
                        <ChevronUp className="h-4 w-4 shrink-0 text-muted-foreground" />
                      ) : (
                        <ChevronDown className="h-4 w-4 shrink-0 text-muted-foreground" />
                      )}
                    </button>
                  </dt>
                  {openFaq === index && (
                    <dd className="px-5 pb-4 pt-0">
                      <p className="text-sm text-muted-foreground">{faq.answer}</p>
                    </dd>
                  )}
                </div>
              </AnimateIn>
            ))}
          </dl>
        </div>
      </section>

      {/* CTA Section */}
      <section className="border-t border-border py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <AnimateIn>
            <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-primary/20 via-primary/10 to-background p-8 text-center sm:p-16">
              <div className="absolute inset-0 bg-grid opacity-[0.03]" />
              <div className="relative">
                <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
                  Ready to get started?
                </h2>
                <p className="mx-auto mt-4 max-w-xl text-lg text-muted-foreground">
                  Join thousands of teams using DevFlow AI to build faster with AI-powered
                  intelligence.
                </p>
                <div className="mt-8 flex flex-col items-center justify-center gap-4 sm:flex-row">
                  <Button size="lg" className="gap-2 text-base" asChild>
                    <Link href="/register">
                      Start Free Trial <ArrowRight className="h-4 w-4" />
                    </Link>
                  </Button>
                  <Button size="lg" variant="outline" className="text-base" asChild>
                    <Link href="/pricing">View Pricing</Link>
                  </Button>
                </div>
                <p className="mt-4 text-sm text-muted-foreground">
                  Free plan included. No credit card required.
                </p>
              </div>
            </div>
          </AnimateIn>
        </div>
      </section>
    </div>
  )
}
