/**
 * Discovery API service functions
 */

import { useQuery } from '@tanstack/react-query'
import type { UseQueryOptions } from '@tanstack/react-query'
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

/**
 * TanStack Query Hooks
 */

/**
 * Hook to fetch all available catalogs
 */
export function useCatalogs(
  options?: Omit<UseQueryOptions<CatalogsResponse>, 'queryKey' | 'queryFn'>
) {
  return useQuery({
    queryKey: ['catalogs'],
    queryFn: fetchCatalogs,
    ...options,
  })
}

/**
 * Hook to fetch schemas for a specific catalog
 */
export function useSchemas(
  catalog: string,
  options?: Omit<UseQueryOptions<SchemasResponse>, 'queryKey' | 'queryFn'>
) {
  return useQuery({
    queryKey: ['schemas', catalog],
    queryFn: () => fetchSchemas(catalog),
    enabled: !!catalog,
    ...options,
  })
}

/**
 * Hook to fetch tables for a specific catalog and schema
 */
export function useTables(
  catalog: string,
  schema: string,
  options?: Omit<UseQueryOptions<TablesResponse>, 'queryKey' | 'queryFn'>
) {
  return useQuery({
    queryKey: ['tables', catalog, schema],
    queryFn: () => fetchTables(catalog, schema),
    enabled: !!catalog && !!schema,
    ...options,
  })
}

/**
 * Hook to fetch detailed information about a specific table
 */
export function useTableInfo(
  catalog: string,
  schema: string,
  table: string,
  options?: Omit<UseQueryOptions<TableInfo>, 'queryKey' | 'queryFn'>
) {
  return useQuery({
    queryKey: ['table-info', catalog, schema, table],
    queryFn: () => fetchTableInfo(catalog, schema, table),
    enabled: !!catalog && !!schema && !!table,
    ...options,
  })
}
