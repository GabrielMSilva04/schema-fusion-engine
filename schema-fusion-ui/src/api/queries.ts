// TanStack Query hooks for API calls
import { useQuery } from '@tanstack/react-query'
import { apiClient } from './client'
import type {
  CacheStatsResponse,
  CatalogResponse,
  ConnectorInfo,
  ConnectorsResponse,
  FusionView,
  FusionViewsResponse,
  HealthResponse,
} from '@/types/api'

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

/**
 * Fetch fusion views
 */
export function useFusionViews() {
  return useQuery<FusionView[]>({
    queryKey: ['fusion-views'],
    queryFn: async () => {
      const response = await apiClient.get<FusionViewsResponse>('/fusion/views')
      return response.data.views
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
      const response = await apiClient.get<CacheStatsResponse>('/cache/stats')
      return response.data
    },
    refetchInterval: 10000, // Refetch every 10 seconds
  })
}
