"use client"

import { useState } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { Eye, EyeOff, Loader2 } from "lucide-react"
import { z } from "zod"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Checkbox } from "@/components/ui/checkbox"
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form"
import { useToast } from "@/hooks/use-toast"
import { useAuth } from "@/hooks/use-auth"
import { loginSchema } from "@/lib/validations"
import { OAuthButtons } from "./oauth-buttons"
import { MfaDialog } from "./mfa-dialog"

type LoginFormValues = z.infer<typeof loginSchema> & {
  remember_me: boolean
}

export function LoginForm() {
  const router = useRouter()
  const { login } = useAuth()
  const { success: toastSuccess, error: toastError } = useToast()
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [showMfa, setShowMfa] = useState(false)
  const [pendingCredentials, setPendingCredentials] = useState<{
    email: string
    password: string
  } | null>(null)

  const form = useForm<LoginFormValues>({
    resolver: zodResolver(
      loginSchema.extend({
        remember_me: z.boolean().default(false),
      }),
    ),
    defaultValues: {
      email: "",
      password: "",
      remember_me: false,
    },
  })

  async function onSubmit(values: LoginFormValues) {
    setIsLoading(true)
    try {
      await login({
        email: values.email,
        password: values.password,
      })
      toastSuccess("Welcome back!", "You have been signed in successfully.")
      router.push("/dashboard")
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string; mfa_required?: boolean } } }
      if (err.response?.data?.mfa_required) {
        setPendingCredentials({ email: values.email, password: values.password })
        setShowMfa(true)
        return
      }
      const message = err.response?.data?.detail || "Invalid email or password. Please try again."
      toastError("Authentication failed", message)
    } finally {
      setIsLoading(false)
    }
  }

  async function handleMfaVerify(code: string) {
    if (!pendingCredentials) return
    setIsLoading(true)
    try {
      await login({
        email: pendingCredentials.email,
        password: pendingCredentials.password,
        mfa_code: code,
      })
      setShowMfa(false)
      toastSuccess("Welcome back!", "Two-factor authentication successful.")
      router.push("/dashboard")
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } } }
      toastError("Verification failed", err.response?.data?.detail || "Invalid verification code.")
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="space-y-2 text-center">
        <h1 className="text-2xl font-bold tracking-tight">Welcome back</h1>
        <p className="text-sm text-muted-foreground">
          Sign in to your account to continue
        </p>
      </div>

      <OAuthButtons mode="login" />

      <div className="relative">
        <div className="absolute inset-0 flex items-center">
          <span className="w-full border-t" />
        </div>
        <div className="relative flex justify-center text-xs uppercase">
          <span className="bg-background px-2 text-muted-foreground">Or continue with</span>
        </div>
      </div>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
          <FormField
            control={form.control}
            name="email"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Email</FormLabel>
                <FormControl>
                  <Input
                    type="email"
                    placeholder="name@example.com"
                    autoComplete="email"
                    autoFocus
                    {...field}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="password"
            render={({ field }) => (
              <FormItem>
                <div className="flex items-center justify-between">
                  <FormLabel>Password</FormLabel>
                  <Link
                    href="/reset-password"
                    className="text-xs text-muted-foreground underline-offset-4 hover:text-primary hover:underline"
                  >
                    Forgot password?
                  </Link>
                </div>
                <FormControl>
                  <div className="relative">
                    <Input
                      type={showPassword ? "text" : "password"}
                      placeholder="Enter your password"
                      autoComplete="current-password"
                      {...field}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="absolute right-0 top-0 h-full px-3"
                      onClick={() => setShowPassword(!showPassword)}
                    >
                      {showPassword ? (
                        <EyeOff className="h-4 w-4 text-muted-foreground" />
                      ) : (
                        <Eye className="h-4 w-4 text-muted-foreground" />
                      )}
                    </Button>
                  </div>
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="remember_me"
            render={({ field }) => (
              <FormItem>
                <div className="flex items-center gap-2">
                  <FormControl>
                    <Checkbox
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                  <Label
                    htmlFor="remember_me"
                    className="text-sm font-normal leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                  >
                    Remember me
                  </Label>
                </div>
              </FormItem>
            )}
          />

          <Button type="submit" className="w-full" loading={isLoading}>
            {isLoading ? "Signing in..." : "Sign in"}
          </Button>
        </form>
      </Form>

      <p className="text-center text-sm text-muted-foreground">
        Don&apos;t have an account?{" "}
        <Link
          href="/register"
          className="font-medium text-primary underline-offset-4 hover:underline"
        >
          Create one
        </Link>
      </p>

      <MfaDialog
        open={showMfa}
        onOpenChange={setShowMfa}
        onVerify={handleMfaVerify}
        isLoading={isLoading}
      />
    </div>
  )
}
