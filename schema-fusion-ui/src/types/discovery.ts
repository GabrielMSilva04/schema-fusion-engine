/**
 * Type definitions for Discovery API
 */

export interface Catalog {
  name: string
}

export interface CatalogsResponse {
  catalogs: string[]
  count: number
}

export interface Schema {
  name: string
}

export interface SchemasResponse {
  catalog: string
  schemas: string[]
  count: number
}

export interface Table {
  name: string
  type: 'table' | 'view'
  columns?: Column[]
}

export interface Column {
  name: string
  type: string
  nullable?: boolean
  comment?: string
}

export interface TablesResponse {
  catalog: string
  schema: string
  tables: Table[]
  count: number
}

export interface TableInfo {
  catalog: string
  schema: string
  table: string
  type: 'table' | 'view'
  columns: Column[]
  row_count?: number
  size_bytes?: number
  comment?: string
}
