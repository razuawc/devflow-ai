"use client"

import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryOptions,
  type UseMutationOptions,
} from "@tanstack/react-query"
import api from "@/lib/axios"
import type {
  User,
  Organization,
  Conversation,
  Message,
  Document,
  Subscription,
  PaginatedResponse,
  DashboardMetrics,
  AuditLog,
  FeatureFlag,
  PromptTemplate,
  ApiListParams,
  ApiKey,
  Invitation,
  Webhook,
  BillingInvoice,
} from "@/types"

const defaultParams: ApiListParams = { page: 1, size: 20 }

export function useUsers(
  params: ApiListParams = defaultParams,
  options?: Partial<UseQueryOptions<PaginatedResponse<User>>>,
) {
  return useQuery<PaginatedResponse<User>>({
    queryKey: ["users", params],
    queryFn: async () => {
      const response = await api.get("/admin/users", { params })
      return response.data
    },
    ...options,
  })
}

export function useUser(
  id: string,
  options?: Partial<UseQueryOptions<User>>,
) {
  return useQuery<User>({
    queryKey: ["users", id],
    queryFn: async () => {
      const response = await api.get(`/admin/users/${id}`)
      return response.data
    },
    enabled: !!id,
    ...options,
  })
}

export function useOrganizations(
  options?: Partial<UseQueryOptions<Organization[]>>,
) {
  return useQuery<Organization[]>({
    queryKey: ["organizations"],
    queryFn: async () => {
      const response = await api.get("/organizations")
      return response.data
    },
    ...options,
  })
}

export function useOrganization(
  id: string,
  options?: Partial<UseQueryOptions<Organization>>,
) {
  return useQuery<Organization>({
    queryKey: ["organizations", id],
    queryFn: async () => {
      const response = await api.get(`/organizations/${id}`)
      return response.data
    },
    enabled: !!id,
    ...options,
  })
}

export function useConversations(
  params: ApiListParams = defaultParams,
  options?: Partial<UseQueryOptions<PaginatedResponse<Conversation>>>,
) {
  return useQuery<PaginatedResponse<Conversation>>({
    queryKey: ["conversations", params],
    queryFn: async () => {
      const response = await api.get("/conversations", { params })
      return response.data
    },
    ...options,
  })
}

export function useConversation(
  id: string,
  options?: Partial<UseQueryOptions<Conversation>>,
) {
  return useQuery<Conversation>({
    queryKey: ["conversations", id],
    queryFn: async () => {
      const response = await api.get(`/conversations/${id}`)
      return response.data
    },
    enabled: !!id,
    ...options,
  })
}

export function useConversationMessages(
  conversationId: string,
  options?: Partial<UseQueryOptions<Message[]>>,
) {
  return useQuery<Message[]>({
    queryKey: ["conversations", conversationId, "messages"],
    queryFn: async () => {
      const response = await api.get(
        `/conversations/${conversationId}/messages`,
      )
      return response.data
    },
    enabled: !!conversationId,
    ...options,
  })
}

export function useDocuments(
  params: ApiListParams = defaultParams,
  options?: Partial<UseQueryOptions<PaginatedResponse<Document>>>,
) {
  return useQuery<PaginatedResponse<Document>>({
    queryKey: ["documents", params],
    queryFn: async () => {
      const response = await api.get("/documents", { params })
      return response.data
    },
    ...options,
  })
}

export function useDocument(
  id: string,
  options?: Partial<UseQueryOptions<Document>>,
) {
  return useQuery<Document>({
    queryKey: ["documents", id],
    queryFn: async () => {
      const response = await api.get(`/documents/${id}`)
      return response.data
    },
    enabled: !!id,
    ...options,
  })
}

export function useDashboardMetrics(
  options?: Partial<UseQueryOptions<DashboardMetrics>>,
) {
  return useQuery<DashboardMetrics>({
    queryKey: ["dashboard", "metrics"],
    queryFn: async () => {
      const response = await api.get("/admin/dashboard")
      return response.data
    },
    refetchInterval: 30_000,
    ...options,
  })
}

export function useAuditLogs(
  params: ApiListParams = defaultParams,
  options?: Partial<UseQueryOptions<PaginatedResponse<AuditLog>>>,
) {
  return useQuery<PaginatedResponse<AuditLog>>({
    queryKey: ["audit-logs", params],
    queryFn: async () => {
      const response = await api.get("/admin/audit-logs", { params })
      return response.data
    },
    ...options,
  })
}

export function useSubscription(
  options?: Partial<UseQueryOptions<Subscription>>,
) {
  return useQuery<Subscription>({
    queryKey: ["subscription"],
    queryFn: async () => {
      const response = await api.get("/billing/subscription")
      return response.data
    },
    ...options,
  })
}

export function useBillingInvoices(
  params: ApiListParams = defaultParams,
  options?: Partial<UseQueryOptions<PaginatedResponse<BillingInvoice>>>,
) {
  return useQuery<PaginatedResponse<BillingInvoice>>({
    queryKey: ["billing", "invoices", params],
    queryFn: async () => {
      const response = await api.get("/billing/invoices", { params })
      return response.data
    },
    ...options,
  })
}

export function useFeatureFlags(
  options?: Partial<UseQueryOptions<FeatureFlag[]>>,
) {
  return useQuery<FeatureFlag[]>({
    queryKey: ["feature-flags"],
    queryFn: async () => {
      const response = await api.get("/admin/feature-flags")
      return response.data
    },
    ...options,
  })
}

export function usePromptTemplates(
  options?: Partial<UseQueryOptions<PromptTemplate[]>>,
) {
  return useQuery<PromptTemplate[]>({
    queryKey: ["prompt-templates"],
    queryFn: async () => {
      const response = await api.get("/prompts/templates")
      return response.data
    },
    ...options,
  })
}

export function useApiKeys(
  options?: Partial<UseQueryOptions<ApiKey[]>>,
) {
  return useQuery<ApiKey[]>({
    queryKey: ["api-keys"],
    queryFn: async () => {
      const response = await api.get("/settings/api-keys")
      return response.data
    },
    ...options,
  })
}

export function useInvitations(
  options?: Partial<UseQueryOptions<Invitation[]>>,
) {
  return useQuery<Invitation[]>({
    queryKey: ["invitations"],
    queryFn: async () => {
      const response = await api.get("/organizations/invitations")
      return response.data
    },
    ...options,
  })
}

export function useWebhooks(
  options?: Partial<UseQueryOptions<Webhook[]>>,
) {
  return useQuery<Webhook[]>({
    queryKey: ["webhooks"],
    queryFn: async () => {
      const response = await api.get("/settings/webhooks")
      return response.data
    },
    ...options,
  })
}

// Mutations

export function useUpdateProfile(
  options?: Partial<UseMutationOptions<User, Error, Partial<User>>>,
) {
  const queryClient = useQueryClient()

  return useMutation<User, Error, Partial<User>>({
    mutationFn: async (data) => {
      const response = await api.put("/auth/me", data)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] })
    },
    ...options,
  })
}

export function useDeleteUser(
  options?: Partial<UseMutationOptions<void, Error, string>>,
) {
  const queryClient = useQueryClient()

  return useMutation<void, Error, string>({
    mutationFn: async (userId) => {
      await api.delete(`/admin/users/${userId}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] })
    },
    ...options,
  })
}

export function useCreatePromptTemplate(
  options?: Partial<
    UseMutationOptions<PromptTemplate, Error, Partial<PromptTemplate>>
  >,
) {
  const queryClient = useQueryClient()

  return useMutation<PromptTemplate, Error, Partial<PromptTemplate>>({
    mutationFn: async (data) => {
      const response = await api.post("/prompts/templates", data)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["prompt-templates"] })
    },
    ...options,
  })
}

export function useUpdatePromptTemplate(
  options?: Partial<
    UseMutationOptions<
      PromptTemplate,
      Error,
      { id: string; data: Partial<PromptTemplate> }
    >
  >,
) {
  const queryClient = useQueryClient()

  return useMutation<
    PromptTemplate,
    Error,
    { id: string; data: Partial<PromptTemplate> }
  >({
    mutationFn: async ({ id, data }) => {
      const response = await api.put(`/prompts/templates/${id}`, data)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["prompt-templates"] })
    },
    ...options,
  })
}

export function useDeletePromptTemplate(
  options?: Partial<UseMutationOptions<void, Error, string>>,
) {
  const queryClient = useQueryClient()

  return useMutation<void, Error, string>({
    mutationFn: async (id) => {
      await api.delete(`/prompts/templates/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["prompt-templates"] })
    },
    ...options,
  })
}

export function useDeleteConversation(
  options?: Partial<UseMutationOptions<void, Error, string>>,
) {
  const queryClient = useQueryClient()

  return useMutation<void, Error, string>({
    mutationFn: async (id) => {
      await api.delete(`/conversations/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversations"] })
    },
    ...options,
  })
}

export function useCreateApiKey(
  options?: Partial<
    UseMutationOptions<ApiKey, Error, { name: string; permissions: string[] }>
  >,
) {
  const queryClient = useQueryClient()

  return useMutation<ApiKey, Error, { name: string; permissions: string[] }>({
    mutationFn: async (data) => {
      const response = await api.post("/settings/api-keys", data)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["api-keys"] })
    },
    ...options,
  })
}

export function useDeleteApiKey(
  options?: Partial<UseMutationOptions<void, Error, string>>,
) {
  const queryClient = useQueryClient()

  return useMutation<void, Error, string>({
    mutationFn: async (id) => {
      await api.delete(`/settings/api-keys/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["api-keys"] })
    },
    ...options,
  })
}

export function useInviteUser(
  options?: Partial<
    UseMutationOptions<Invitation, Error, { email: string; role: string }>
  >,
) {
  const queryClient = useQueryClient()

  return useMutation<Invitation, Error, { email: string; role: string }>({
    mutationFn: async (data) => {
      const response = await api.post("/organizations/invitations", data)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["invitations"] })
    },
    ...options,
  })
}

export function useCancelInvitation(
  options?: Partial<UseMutationOptions<void, Error, string>>,
) {
  const queryClient = useQueryClient()

  return useMutation<void, Error, string>({
    mutationFn: async (id) => {
      await api.delete(`/organizations/invitations/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["invitations"] })
    },
    ...options,
  })
}

export function useUpdateOrganization(
  options?: Partial<
    UseMutationOptions<
      Organization,
      Error,
      { id: string; data: Partial<Organization> }
    >
  >,
) {
  const queryClient = useQueryClient()

  return useMutation<
    Organization,
    Error,
    { id: string; data: Partial<Organization> }
  >({
    mutationFn: async ({ id, data }) => {
      const response = await api.put(`/organizations/${id}`, data)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["organizations"] })
    },
    ...options,
  })
}

export function useDeleteDocument(
  options?: Partial<UseMutationOptions<void, Error, string>>,
) {
  const queryClient = useQueryClient()

  return useMutation<void, Error, string>({
    mutationFn: async (id) => {
      await api.delete(`/documents/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
    },
    ...options,
  })
}

export function useUpdateFeatureFlag(
  options?: Partial<
    UseMutationOptions<
      FeatureFlag,
      Error,
      { key: string; enabled: boolean }
    >
  >,
) {
  const queryClient = useQueryClient()

  return useMutation<
    FeatureFlag,
    Error,
    { key: string; enabled: boolean }
  >({
    mutationFn: async ({ key, enabled }) => {
      const response = await api.put(`/admin/feature-flags/${key}`, {
        enabled,
      })
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["feature-flags"] })
    },
    ...options,
  })
}
