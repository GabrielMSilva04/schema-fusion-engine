// TanStack Query hooks for API calls
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { AxiosError } from 'axios'
import { apiClient } from './client'
import type {
  ApiError,
  CacheStatsResponse,
  CatalogResponse,
  ConnectorConfigResponse,
  ConnectorInfo,
  ConnectorOperationResponse,
  ConnectorsResponse,
  FusionView,
  FusionViewsResponse,
  HealthResponse,
  CreateStarSchemaRequest,
  QueryRequest,
  QueryResponse,
  SchemasResponse,
  StarSchemaDetail,
  StarSchemaListResponse,
  StarSchemaQueryRequest,
  StarSchemaResponse,
  StarSchemaSummary,
  TablesResponse,
} from '@/types/api'
import type { ActivityEvent, RecentEventsResponse } from '@/types/events'

/**
 * Fetch system health status
 */
export function useHealth() {
  return useQuery<HealthResponse>({
    queryKey: ['health'],
    queryFn: async () => {
      const response = await apiClient.get<HealthResponse>('/health')
      return response.data
    },
    refetchInterval: 30000, // Refetch every 30 seconds
  })
}

/**
 * Fetch available catalogs
 */
export function useCatalogs() {
  return useQuery<string[]>({
    queryKey: ['catalogs'],
    queryFn: async () => {
      const response = await apiClient.get<CatalogResponse>('/fusion/catalogs')
      return response.data.catalogs
    },
  })
}

/**
 * Fetch schemas for a specific catalog
 */
export function useSchemasList(catalog?: string | null) {
  return useQuery<SchemasResponse>({
    queryKey: ['schemas', catalog],
    queryFn: async () => {
      const response = await apiClient.get<SchemasResponse>(
        `/fusion/catalogs/${catalog}/schemas`,
      )
      return response.data
    },
    enabled: Boolean(catalog),
  })
}

/**
 * Fetch tables for a catalog and schema
 */
export function useTablesList(catalog?: string | null, schema?: string | null) {
  return useQuery<TablesResponse>({
    queryKey: ['tables', catalog, schema],
    queryFn: async () => {
      const response = await apiClient.get<TablesResponse>(
        `/fusion/catalogs/${catalog}/schemas/${schema}/tables`,
      )
      return response.data
    },
    enabled: Boolean(catalog && schema),
  })
}

/**
 * Fetch all connectors
 */
export function useConnectors() {
  return useQuery<ConnectorInfo[]>({
    queryKey: ['connectors'],
    queryFn: async () => {
      const response = await apiClient.get<ConnectorsResponse>('/connectors')
      return response.data.connectors
    },
  })
}

export function useConnectorConfig(connectorName?: string | null) {
  return useQuery<ConnectorConfigResponse>({
    queryKey: ['connector-config', connectorName],
    queryFn: async () => {
      const response = await apiClient.get<ConnectorConfigResponse>(
        `/connectors/${connectorName}`,
      )
      return response.data
    },
    enabled: Boolean(connectorName),
    staleTime: 30_000,
  })
}

type ConnectorMutationPayload = {
  connectorName: string
  properties?: Record<string, string>
}

const invalidateConnectorQueries = (
  queryClient: ReturnType<typeof useQueryClient>,
  connectorName: string,
) => {
  queryClient.invalidateQueries({ queryKey: ['connectors'] })
  queryClient.invalidateQueries({ queryKey: ['connector-config', connectorName] })
  queryClient.invalidateQueries({ queryKey: ['recent-events'] })
}

export function useEnableConnector() {
  const queryClient = useQueryClient()
  return useMutation<ConnectorOperationResponse, AxiosError<ApiError>, ConnectorMutationPayload>({
    mutationFn: async ({ connectorName, properties }) => {
      const response = await apiClient.post<ConnectorOperationResponse>(
        `/connectors/${connectorName}/enable`,
        {
          properties: properties ?? {},
        },
      )
      return response.data
    },
    onSuccess: (_, variables) => {
      invalidateConnectorQueries(queryClient, variables.connectorName)
    },
  })
}

export function useDisableConnector() {
  const queryClient = useQueryClient()
  return useMutation<ConnectorOperationResponse, AxiosError<ApiError>, { connectorName: string }>({
    mutationFn: async ({ connectorName }) => {
      const response = await apiClient.post<ConnectorOperationResponse>(
        `/connectors/${connectorName}/disable`,
      )
      return response.data
    },
    onSuccess: (_, variables) => {
      invalidateConnectorQueries(queryClient, variables.connectorName)
    },
  })
}

export function useUpdateConnector() {
  const queryClient = useQueryClient()
  return useMutation<ConnectorOperationResponse, AxiosError<ApiError>, ConnectorMutationPayload>({
    mutationFn: async ({ connectorName, properties }) => {
      const response = await apiClient.put<ConnectorOperationResponse>(
        `/connectors/${connectorName}`,
        {
          properties: properties ?? {},
        },
      )
      return response.data
    },
    onSuccess: (_, variables) => {
      invalidateConnectorQueries(queryClient, variables.connectorName)
    },
  })
}

export function useValidateConnectors() {
  const queryClient = useQueryClient()
  return useMutation<ConnectorsResponse, AxiosError<ApiError>, void>({
    mutationFn: async () => {
      const response = await apiClient.post<ConnectorsResponse>('/connectors/validate')
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['connectors'] })
      queryClient.invalidateQueries({ queryKey: ['recent-events'] })
    },
  })
}

/**
 * Restart Trino service to reload connector configurations
 */
export function useRestartTrino() {
  const queryClient = useQueryClient()
  return useMutation<{ status: string; message: string; trino_status: string }, AxiosError<ApiError>, void>({
    mutationFn: async () => {
      const response = await apiClient.post<{ status: string; message: string; trino_status: string }>(
        '/system/trino/restart',
      )
      return response.data
    },
    onSuccess: () => {
      // Invalidate connectors after restart to refresh status
      queryClient.invalidateQueries({ queryKey: ['connectors'] })
      queryClient.invalidateQueries({ queryKey: ['catalogs'] })
      queryClient.invalidateQueries({ queryKey: ['recent-events'] })
    },
  })
}

/**
 * Test connector connectivity (via Trino)
 */
export function useTestConnector() {
  const queryClient = useQueryClient()
  return useMutation<
    { success: boolean; message: string; error?: string; connector: string;[key: string]: any },
    AxiosError<ApiError>,
    string
  >({
    mutationFn: async (connectorName: string) => {
      const response = await apiClient.post<{
        success: boolean
        message: string
        error?: string
        connector: string
        [key: string]: any
      }>(`/connectors/${connectorName}/test`)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['connectors'] })
    },
  })
}

/**
 * Test service connectivity (direct connection test before enabling connector)
 */
export function useTestService() {
  return useMutation<
    { success: boolean; message: string; error?: string; connector: string;[key: string]: any },
    AxiosError<ApiError>,
    { connectorName: string; properties: Record<string, string> }
  >({
    mutationFn: async ({ connectorName, properties }) => {
      const response = await apiClient.post<{
        success: boolean
        message: string
        error?: string
        connector: string
        [key: string]: any
      }>(`/connectors/${connectorName}/test-service`, { properties })
      return response.data
    },
  })
}

/**
 * Fetch fusion views
 */
export function useFusionViews() {
  return useQuery<FusionView[]>({
    queryKey: ['fusion-views'],
    queryFn: async () => {
      const response = await apiClient.get<FusionViewsResponse>('/fusion/views', {
        params: { catalog: 'memory', schema: 'default' },
      })
      return response.data.views || []
    },
  })
}

export function useStarSchemas() {
  return useQuery<StarSchemaSummary[]>({
    queryKey: ['star-schemas'],
    queryFn: async () => {
      const response = await apiClient.get<StarSchemaListResponse>('/star-schema/list')
      return response.data.star_schemas
    },
  })
}

export function useStarSchemaDetails(starSchemaName?: string | null) {
  return useQuery<StarSchemaDetail>({
    queryKey: ['star-schema', starSchemaName],
    queryFn: async () => {
      const response = await apiClient.get<StarSchemaDetail>(`/star-schema/${starSchemaName}`)
      return response.data
    },
    enabled: Boolean(starSchemaName),
  })
}

export function useCreateStarSchema() {
  const queryClient = useQueryClient()
  return useMutation<StarSchemaResponse, AxiosError<ApiError>, CreateStarSchemaRequest>({
    mutationFn: async (payload) => {
      const response = await apiClient.post<StarSchemaResponse>('/star-schema/create', payload)
      return response.data
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['star-schemas'] })
      const name = variables.star_schema?.name
      if (name) {
        queryClient.invalidateQueries({ queryKey: ['star-schema', name] })
      }
    },
  })
}

export function useDeleteStarSchema() {
  const queryClient = useQueryClient()
  return useMutation<StarSchemaResponse, AxiosError<ApiError>, { name: string }>({
    mutationFn: async ({ name }) => {
      const response = await apiClient.delete<StarSchemaResponse>(`/star-schema/${name}`)
      return response.data
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['star-schemas'] })
      queryClient.removeQueries({ queryKey: ['star-schema', variables.name] })
    },
  })
}

export function useStarSchemaQuery() {
  return useMutation<StarSchemaResponse, AxiosError<ApiError>, StarSchemaQueryRequest>({
    mutationFn: async (payload) => {
      const response = await apiClient.post<StarSchemaResponse>('/star-schema/query', payload)
      return response.data
    },
  })
}

/**
 * Fetch cache statistics
 */
export function useCacheStats() {
  return useQuery<CacheStatsResponse>({
    queryKey: ['cache-stats'],
    queryFn: async () => {
      const response = await apiClient.get('/cache/stats')
      const raw = response.data as any
      const hits = Number(raw?.hits ?? 0)
      const misses = Number(raw?.misses ?? 0)
      const size = Number(
        raw?.size ??
        // Redis backend exposes key_count under redis.key_count
        raw?.redis?.key_count ??
        0,
      )
      const hitRate = typeof raw?.hit_rate === 'number' ? raw.hit_rate : 0
      const backend = typeof raw?.backend === 'string' ? raw.backend : 'unknown'
      return {
        backend,
        query_cache_hits: hits,
        query_cache_misses: misses,
        query_cache_size: size,
        hit_rate: hitRate,
      }
    },
    refetchInterval: 10000, // Refetch every 10 seconds
  })
}

/**
 * Fetch recent activity events for the dashboard.
 */
export function useRecentEvents(limit = 20) {
  return useQuery<ActivityEvent[]>({
    queryKey: ['recent-events', limit],
    queryFn: async () => {
      const response = await apiClient.get<RecentEventsResponse>(
        `/events/recent`,
        {
          params: { limit },
        },
      )
      return response.data.events
    },
    refetchInterval: 10000, // keep fairly fresh
  })
}

/**
 * Execute ad-hoc SQL queries.
 */
export function useExecuteQuery() {
  return useMutation<QueryResponse, AxiosError<ApiError>, QueryRequest>({
    mutationFn: async (payload: QueryRequest) => {
      const response = await apiClient.post<QueryResponse>('/fusion/query', payload)
      return response.data
    },
  })
}
