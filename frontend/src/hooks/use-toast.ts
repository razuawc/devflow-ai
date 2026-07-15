"use client"

import { toast } from "sonner"

export { toast as useToast }

export function useToast() {
  return {
    toast: toast,
    success: (message: string, description?: string) => {
      toast.success(message, { description })
    },
    error: (message: string, description?: string) => {
      toast.error(message, {
        description,
        duration: 6000,
      })
    },
    warning: (message: string, description?: string) => {
      toast.warning(message, { description })
    },
    info: (message: string, description?: string) => {
      toast.info(message, { description })
    },
    loading: (message: string) => {
      return toast.loading(message)
    },
    dismiss: (toastId?: string) => {
      toast.dismiss(toastId)
    },
    promise: <T>(
      promise: Promise<T>,
      messages: {
        loading: string
        success: string
        error: string
      },
    ) => {
      return toast.promise(promise, messages)
    },
  }
}
