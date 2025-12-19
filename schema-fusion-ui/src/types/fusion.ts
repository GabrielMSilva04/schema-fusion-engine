/**
 * Type definitions for Fusion Views API
 */

export interface DataSource {
  catalog: string
  schema: string
  table: string
}

export interface MultiDataSource extends DataSource {
  alias: string
}

export interface ColumnMatch {
  source_col: string
  target_col: string
  confidence: number
}

export interface MultiColumnMapping {
  source: string
  column: string
}

export interface MultiColumnMatch {
  global: string
  mappings: MultiColumnMapping[]
}

export interface JoinKey {
  source: string
  column: string
}

// Request types
export interface CreateViewRequest {
  view_name: string
  source_a: DataSource
  source_b: DataSource
  matches: ColumnMatch[]
  join_key_a?: string
  join_key_b?: string
}

export interface MultiSourceViewRequest {
  view_name: string
  sources: MultiDataSource[]
  matches: MultiColumnMatch[]
  join_keys?: JoinKey[]
  fusion_type: 'join' | 'union'
  enable_type_coercion?: boolean
}

// Response types
export interface ViewResponse {
  status: string
  message: string
  sql?: string
}

export interface FusionView {
  view_name: string
  description?: string
  fusion_type: string
  source_count: number
  sources: Record<string, unknown>[]
  matches: Record<string, unknown>[]
  join_keys?: JoinKey[]
  view_sql: string
  view_catalog: string
  view_schema: string
  enable_type_coercion: boolean
  created_at?: string
  updated_at?: string
}

export interface FusionViewListResponse {
  views: Record<string, unknown>[]
  total: number
}

export interface FusionViewResponse extends FusionView {}
