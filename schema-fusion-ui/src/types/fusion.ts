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

export interface FusionViewSource {
  catalog: string
  schema: string
  table: string
  alias?: string | null
}

export interface FusionViewMatch {
  source?: string
  column?: string
  target?: string
  target_column?: string
  confidence?: number
}

export interface FusionView {
  view_name: string
  description?: string | null
  fusion_type: string
  source_count: number
  sources: FusionViewSource[]
  matches?: FusionViewMatch[]
  join_keys?: JoinKey[]
  view_sql: string
  view_catalog: string
  view_schema: string
  enable_type_coercion?: boolean
  created_at?: string | null
  updated_at?: string | null
}

export interface FusionViewListResponse {
  views: FusionView[]
  total: number
}

export interface FusionViewResponse extends FusionView {}
