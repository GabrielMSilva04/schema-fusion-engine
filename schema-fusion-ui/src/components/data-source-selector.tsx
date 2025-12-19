/**
 * Composite data source selector component
 * Combines catalog, schema, and table selectors with cascading behavior
 */

import { CatalogSelector, SchemaSelector, TableSelector } from './selectors'

interface DataSourceSelectorProps {
  readonly catalog: string
  readonly schema: string
  readonly table: string
  readonly onCatalogChange: (catalog: string) => void
  readonly onSchemaChange: (schema: string) => void
  readonly onTableChange: (table: string) => void
  readonly label?: string
  readonly required?: boolean
  readonly className?: string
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
