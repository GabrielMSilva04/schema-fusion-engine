import { X } from 'lucide-react'
import { DataSourceSelector } from '@/components/data-source-selector'

interface SourceCardProps {
  alias: string
  catalog: string
  schema: string
  table: string
  onCatalogChange: (catalog: string) => void
  onSchemaChange: (schema: string) => void
  onTableChange: (table: string) => void
  onRemove?: () => void
  canRemove: boolean
}

export function SourceCard({
  alias,
  catalog,
  schema,
  table,
  onCatalogChange,
  onSchemaChange,
  onTableChange,
  onRemove,
  canRemove,
}: SourceCardProps) {
  return (
    <div className="rounded-lg border border-white/10 bg-black/20 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold">
          Source <span className="font-mono text-primary">{alias}</span>
        </h3>
        {canRemove && onRemove && (
          <button
            type="button"
            onClick={onRemove}
            className="rounded p-1 text-muted-foreground hover:bg-destructive/20 hover:text-destructive"
            title="Remove source"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      <DataSourceSelector
        catalog={catalog}
        schema={schema}
        table={table}
        onCatalogChange={onCatalogChange}
        onSchemaChange={onSchemaChange}
        onTableChange={onTableChange}
        required
      />
    </div>
  )
}
