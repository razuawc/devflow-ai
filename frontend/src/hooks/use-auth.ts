"use client"

import { create } from "zustand"
import { persist, type PersistOptions } from "zustand/middleware"
import api from "@/lib/axios"
import type { User } from "@/types"

interface LoginPayload {
  email: string
  password: string
  mfa_code?: string
}

interface RegisterPayload {
  email: string
  password: string
  full_name?: string
}

interface AuthState {
  user: User | null
  isLoading: boolean
  isAuthenticated: boolean
  login: (payload: LoginPayload) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
  setUser: (user: User | null) => void
}

export const useAuth = create<AuthState>()(
  persist(
    (set: (partial: Partial<AuthState>) => void, get: () => AuthState) => ({
      user: null,
      isLoading: false,
      isAuthenticated: false,

      login: async ({ email, password, mfa_code }: LoginPayload) => {
        set({ isLoading: true })
        try {
          const payload: Record<string, unknown> = { email, password }
          if (mfa_code) {
            payload.mfa_code = mfa_code
          }

          const response = await api.post("/auth/login", payload)
          const { access_token, refresh_token, user } = response.data

          localStorage.setItem("access_token", access_token)
          if (refresh_token) {
            localStorage.setItem("refresh_token", refresh_token)
          }

          set({ user, isAuthenticated: true, isLoading: false })
        } catch (error) {
          set({ isLoading: false })
          throw error
        }
      },

      register: async ({ email, password, full_name }: RegisterPayload) => {
        set({ isLoading: true })
        try {
          const response = await api.post("/auth/register", {
            email,
            password,
            full_name,
          })
          const { access_token, refresh_token, user } = response.data

          localStorage.setItem("access_token", access_token)
          if (refresh_token) {
            localStorage.setItem("refresh_token", refresh_token)
          }

          set({ user, isAuthenticated: true, isLoading: false })
        } catch (error) {
          set({ isLoading: false })
          throw error
        }
      },

      logout: async () => {
        set({ isLoading: true })
        try {
          await api.post("/auth/logout")
        } catch {
          // Ignore logout API errors
        } finally {
          localStorage.removeItem("access_token")
          localStorage.removeItem("refresh_token")
          set({ user: null, isAuthenticated: false, isLoading: false })
        }
      },

      refreshUser: async () => {
        const token = localStorage.getItem("access_token")
        if (!token) {
          set({ user: null, isAuthenticated: false })
          return
        }

        set({ isLoading: true })
        try {
          const response = await api.get("/auth/me")
          set({ user: response.data, isAuthenticated: true, isLoading: false })
        } catch {
          localStorage.removeItem("access_token")
          localStorage.removeItem("refresh_token")
          set({ user: null, isAuthenticated: false, isLoading: false })
        }
      },

      setUser: (user: User | null) => {
        set({ user, isAuthenticated: !!user })
      },
    }),
    {
      name: "auth-storage",
      partialize: (state: AuthState) => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    },
  ),
)
