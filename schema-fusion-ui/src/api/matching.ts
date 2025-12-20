/**
 * API service functions for Schema Matching
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { AxiosError } from 'axios'

import { apiClient } from './client'
import type { ApiError } from '@/types/api'
import type {
  BatchMatchRequest,
  BatchMatchResponse,
  MatchRequest,
  MatchResponse,
} from '@/types/matching'

/**
 * Match schemas between two tables
 */
export function useMatchSchemas() {
  const queryClient = useQueryClient()
  return useMutation<MatchResponse, AxiosError<ApiError>, MatchRequest>({
    mutationFn: async (request: MatchRequest) => {
      const response = await apiClient.post<MatchResponse>('/fusion/match', request)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['matching'] })
    },
  })
}

/**
 * Batch match multiple tables
 */
export function useBatchMatchSchemas() {
  const queryClient = useQueryClient()
  return useMutation<BatchMatchResponse, AxiosError<ApiError>, BatchMatchRequest>({
    mutationFn: async (request: BatchMatchRequest) => {
      const response = await apiClient.post<BatchMatchResponse>('/fusion/match/batch', request)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['matching'] })
    },
  })
}

/**
 * Clear match cache
 */
export function useClearMatchCache() {
  const queryClient = useQueryClient()
  return useMutation<{ status: string; message: string }, AxiosError<ApiError>, void>({
    mutationFn: async () => {
      const response = await apiClient.delete<{ status: string; message: string }>(
        '/fusion/match/cache'
      )
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['matching'] })
    },
  })
}
