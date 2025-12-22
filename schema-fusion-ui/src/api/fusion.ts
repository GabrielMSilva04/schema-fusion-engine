/**
 * Fusion Views API service functions
 */

import { apiClient } from './client'
import type {
  CreateViewRequest,
  MultiSourceViewRequest,
  ViewResponse,
  FusionViewListResponse,
  FusionViewResponse,
} from '@/types/fusion'

/**
 * Create a 2-source fusion view
 */
export async function createFusionView(
  request: CreateViewRequest
): Promise<ViewResponse> {
  const response = await apiClient.post<ViewResponse>('/fusion/create-view', request)
  return response.data
}

/**
 * Create a multi-source fusion view (3+ sources)
 */
export async function createMultiSourceView(
  request: MultiSourceViewRequest
): Promise<ViewResponse> {
  const response = await apiClient.post<ViewResponse>(
    '/fusion/create-multi-view',
    request
  )
  return response.data
}

/**
 * List all fusion views
 */
export async function listViews(catalog?: string): Promise<FusionViewListResponse> {
  const params = catalog ? { catalog } : undefined
  const response = await apiClient.get<FusionViewListResponse>('/fusion/views', {
    params,
  })
  return response.data
}

/**
 * Get fusion view details by name
 */
export async function getView(viewName: string): Promise<FusionViewResponse> {
  const response = await apiClient.get<FusionViewResponse>(
    `/fusion/global-schemas/${encodeURIComponent(viewName)}`
  )
  return response.data
}

/**
 * Update an existing fusion view
 */
export async function updateView(
  viewName: string,
  request: CreateViewRequest
): Promise<ViewResponse> {
  const response = await apiClient.put<ViewResponse>(
    `/fusion/views/${encodeURIComponent(viewName)}`,
    request
  )
  return response.data
}

/**
 * Delete a fusion view
 */
export async function deleteView(viewName: string): Promise<ViewResponse> {
  const response = await apiClient.delete<ViewResponse>(
    `/fusion/views/${encodeURIComponent(viewName)}`
  )
  return response.data
}

/**
 * List all global schemas (persisted fusion views)
 */
export async function listGlobalSchemas(): Promise<FusionViewListResponse> {
  // Call the global-schemas endpoint which returns full metadata
  const response = await apiClient.get<FusionViewListResponse>('/fusion/global-schemas')
  return response.data
}

/**
 * Delete a global schema
 */
export async function deleteGlobalSchema(viewName: string): Promise<ViewResponse> {
  const response = await apiClient.delete<ViewResponse>(
    `/fusion/global-schemas/${encodeURIComponent(viewName)}`
  )
  return response.data
}
