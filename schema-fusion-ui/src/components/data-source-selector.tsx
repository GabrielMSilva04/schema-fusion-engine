/**
 * Composite data source selector component
 * Combines catalog, schema, and table selectors with cascading behavior
 */

import { CatalogSelector, SchemaSelector, TableSelector } from './selectors'

interface DataSourceSelectorProps {
  catalog: string
  schema: string
  table: string
  onCatalogChange: (catalog: string) => void
  onSchemaChange: (schema: string) => void
  onTableChange: (table: string) => void
  label?: string
  required?: boolean
  className?: string
}

export function DataSourceSelector({
  catalog,
  schema,
  table,
  onCatalogChange,
  onSchemaChange,
  onTableChange,
  label,
  required = false,
  className = '',
}: DataSourceSelectorProps) {
  return (
    <div className={className}>
      {label && <label className="mb-3 block text-sm font-medium">{label}</label>}

      <div className="space-y-3">
        <CatalogSelector
          value={catalog}
          onChange={onCatalogChange}
          required={required}
        />

        <SchemaSelector
          catalog={catalog}
          value={schema}
          onChange={onSchemaChange}
          required={required}
        />

        <TableSelector
          catalog={catalog}
          schema={schema}
          value={table}
          onChange={onTableChange}
          required={required}
        />
      </div>
    </div>
  )
}
