// API response types for SchemaFusion Engine

export type ApiError = {
  message: string
  code?: string
  statusCode: number
}

export type HealthResponse = {
  status: string
  version?: string
  timestamp?: string
}

export type CatalogResponse = {
  catalogs: string[]
}

export type ConnectorInfo = {
  name: string
  status: 'active' | 'inactive' | 'error'
  type: string
  description?: string
}

export type ConnectorsResponse = {
  connectors: ConnectorInfo[]
}

export type FusionView = {
  name: string
  catalog: string
  schema: string
  sources: number
  columns: number
  created_at?: string
}

export type FusionViewsResponse = {
  views: FusionView[]
}

export type CacheStats = {
  query_cache_size?: number
  query_cache_hits?: number
  query_cache_misses?: number
  hit_rate?: number
}

export type CacheStatsResponse = CacheStats
