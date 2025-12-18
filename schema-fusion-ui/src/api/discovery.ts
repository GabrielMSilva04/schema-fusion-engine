/**
 * Discovery API service functions
 */

import { apiClient } from './client'
import type {
  CatalogsResponse,
  SchemasResponse,
  TablesResponse,
  TableInfo,
} from '@/types/discovery'

/**
 * Fetch all available catalogs
 */
export async function fetchCatalogs(): Promise<CatalogsResponse> {
  const response = await apiClient.get<CatalogsResponse>('/fusion/catalogs')
  return response.data
}

/**
 * Fetch schemas for a specific catalog
 */
export async function fetchSchemas(catalog: string): Promise<SchemasResponse> {
  const response = await apiClient.get<SchemasResponse>(
    `/fusion/catalogs/${encodeURIComponent(catalog)}/schemas`
  )
  return response.data
}

/**
 * Fetch tables for a specific catalog and schema
 */
export async function fetchTables(
  catalog: string,
  schema: string
): Promise<TablesResponse> {
  const response = await apiClient.get<TablesResponse>(
    `/fusion/catalogs/${encodeURIComponent(catalog)}/schemas/${encodeURIComponent(schema)}/tables`
  )
  return response.data
}

/**
 * Fetch detailed information about a specific table
 */
export async function fetchTableInfo(
  catalog: string,
  schema: string,
  table: string
): Promise<TableInfo> {
  const response = await apiClient.get<TableInfo>(
    `/fusion/catalogs/${encodeURIComponent(catalog)}/schemas/${encodeURIComponent(schema)}/tables/${encodeURIComponent(table)}`
  )
  return response.data
}
