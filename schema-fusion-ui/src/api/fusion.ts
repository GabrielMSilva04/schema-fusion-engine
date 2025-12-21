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
  const response = await apiClient.get<{ views: Array<{ name: string }> }>('/fusion/views', {
    params: { catalog: 'memory', schema: 'default' },
  })

  // Fetch view SQL for each view
  const viewsWithSQL = await Promise.all(
    (response.data.views || []).map(async (v) => {
      let viewSQL = ''
      try {
        const sqlResponse = await apiClient.post('/fusion/query', {
          query: `SHOW CREATE VIEW memory.default.${v.name}`,
        })
        if (sqlResponse.data.rows && sqlResponse.data.rows[0]) {
          viewSQL = sqlResponse.data.rows[0][0]
        }
      } catch (error) {
        console.warn(`Failed to fetch SQL for view ${v.name}:`, error)
      }

      return {
        view_name: v.name,
        view_catalog: 'memory',
        view_schema: 'default',
        description: `Demo fusion view: ${v.name}`,
        fusion_type: 'union',
        source_count: 2,
        sources: [],
        view_sql: viewSQL,
        enable_type_coercion: false,
        created_at: new Date().toISOString(),
      }
    })
  )

  return { views: viewsWithSQL, total: viewsWithSQL.length }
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
