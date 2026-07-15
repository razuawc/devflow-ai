"use client"

import { useState, useCallback } from "react"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useToast } from "@/hooks/use-toast"

interface MfaDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onVerify: (code: string) => Promise<void>
  isLoading: boolean
}

export function MfaDialog({ open, onOpenChange, onVerify, isLoading }: MfaDialogProps) {
  const [code, setCode] = useState(["", "", "", "", "", ""])
  const { error: toastError } = useToast()

  const handleChange = useCallback((index: number, value: string) => {
    if (value.length > 1) return
    if (value && !/^\d$/.test(value)) return

    setCode((prev) => {
      const next = [...prev]
      next[index] = value
      return next
    })

    if (value && index < 5) {
      const nextInput = document.getElementById(`mfa-${index + 1}`)
      if (nextInput) {
        ;(nextInput as HTMLInputElement).focus()
      }
    }
  }, [])

  const handleKeyDown = (index: number, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Backspace" && !code[index] && index > 0) {
      const prevInput = document.getElementById(`mfa-${index - 1}`)
      if (prevInput) {
        ;(prevInput as HTMLInputElement).focus()
      }
    }
  }

  const handlePaste = (e: React.ClipboardEvent) => {
    e.preventDefault()
    const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6)
    if (pasted.length === 6) {
      setCode(pasted.split(""))
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const fullCode = code.join("")
    if (fullCode.length !== 6) {
      toastError("Please enter all 6 digits")
      return
    }
    await onVerify(fullCode)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Two-Factor Authentication</DialogTitle>
          <DialogDescription>
            Enter the 6-digit verification code from your authenticator app.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="space-y-2">
            <Label>Verification Code</Label>
            <div className="flex items-center justify-center gap-2">
              {code.map((digit, index) => (
                <Input
                  key={index}
                  id={`mfa-${index}`}
                  type="text"
                  inputMode="numeric"
                  maxLength={1}
                  value={digit}
                  onChange={(e) => handleChange(index, e.target.value)}
                  onKeyDown={(e) => handleKeyDown(index, e)}
                  onPaste={index === 0 ? handlePaste : undefined}
                  className="h-12 w-12 text-center text-lg font-bold tabular-nums"
                  autoFocus={index === 0}
                  autoComplete="one-time-code"
                />
              ))}
            </div>
          </div>

          <Button type="submit" className="w-full" loading={isLoading}>
            Verify
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}
