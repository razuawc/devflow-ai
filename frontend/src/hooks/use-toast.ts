"use client"

import { toast as sonnerToast } from "sonner"

export { sonnerToast as toast }

export function useToast() {
  return {
    toast: sonnerToast,
    success: (message: string, description?: string) => {
      sonnerToast.success(message, { description })
    },
    error: (message: string, description?: string) => {
      sonnerToast.error(message, {
        description,
        duration: 6000,
      })
    },
    warning: (message: string, description?: string) => {
      sonnerToast.warning(message, { description })
    },
    info: (message: string, description?: string) => {
      sonnerToast.info(message, { description })
    },
    loading: (message: string) => {
      return sonnerToast.loading(message)
    },
    dismiss: (toastId?: string) => {
      sonnerToast.dismiss(toastId)
    },
    promise: <T>(
      promise: Promise<T>,
      messages: {
        loading: string
        success: string
        error: string
      },
    ) => {
      return sonnerToast.promise(promise, messages)
    },
  }
}
