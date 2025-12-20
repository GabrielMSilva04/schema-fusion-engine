/**
 * Type definitions for Schema Matching API
 */

export interface MatchRequest {
  source_catalog: string
  source_schema: string
  source_table: string
  target_catalog: string
  target_schema: string
  target_table: string
  threshold: number
  type_aware: boolean
  auto_detect_join_keys: boolean
  instance_based: boolean
  instance_sample_size: number
}

export interface ColumnMatch {
  source_col: string
  target_col: string
  confidence: number
  type_match?: boolean
  similarity_score?: number
}

export interface MatchResponse {
  source: {
    catalog: string
    schema: string
    table: string
    columns: Array<{ name: string; type: string }>
  }
  target: {
    catalog: string
    schema: string
    table: string
    columns: Array<{ name: string; type: string }>
  }
  matches: ColumnMatch[]
  match_count: number
  threshold: number
  detected_join_keys?: Record<string, string>
}

export interface TableReference {
  catalog: string
  schema: string
  table: string
}

export interface BatchMatchRequest {
  source_tables: TableReference[]
  target_tables: TableReference[]
  threshold: number
  type_aware: boolean
  auto_detect_join_keys: boolean
  instance_based: boolean
  instance_sample_size: number
}

export interface BatchMatchResponse {
  results: MatchResponse[]
  total_matches: number
  successful_matches: number
  failed_matches: number
}
