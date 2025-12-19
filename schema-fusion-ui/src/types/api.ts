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

export type SchemasResponse = {
  catalog: string
  schemas: string[]
  count: number
}

export type TableInfo = {
  name: string
}

export type TablesResponse = {
  catalog: string
  schema: string
  tables: TableInfo[]
  count: number
}

export type ConnectorInfo = {
  name: string
  enabled: boolean
  has_template: boolean
  description?: string
  required: boolean
  status: 'pending' | 'enabled' | 'disabled' | 'error'
  pending_action?: 'enable' | 'disable' | 'update' | null
  status_message?: string | null
  last_validated_at?: string | null
}

export type ConnectorsResponse = {
  connectors: ConnectorInfo[]
  total: number
}

export type ConnectorConfigResponse = {
  name: string
  enabled: boolean
  properties: Record<string, string>
}

export type ConnectorOperationResponse = {
  status: string
  message: string
  connector_name: string
  enabled: boolean
  restart_required: boolean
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
  backend: string
  query_cache_size: number
  query_cache_hits: number
  query_cache_misses: number
  hit_rate: number
}

export type CacheStatsResponse = CacheStats

export type QueryRequest = {
  query: string
  catalog?: string | null
  schema?: string | null
  max_rows?: number
}

export type QueryResponse = {
  query: string
  columns: string[] | null
  rows: unknown[][] | null
  row_count: number
  execution_time_ms?: number | null
  error?: string | null
}
