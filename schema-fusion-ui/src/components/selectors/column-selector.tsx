/**
 * Column selector component
 * Reusable dropdown for selecting a column from a table
 */

import { useQuery } from '@tanstack/react-query'
import { Loader2 } from 'lucide-react'
import { fetchTableInfo } from '@/api/discovery'

interface ColumnSelectorProps {
  readonly catalog: string
  readonly schema: string
  readonly table: string
  readonly value: string
  readonly onChange: (column: string) => void
  readonly label?: string
  readonly placeholder?: string
  readonly required?: boolean
  readonly disabled?: boolean
  readonly showType?: boolean
  readonly className?: string
}

export function ColumnSelector({
  catalog,
  schema,
  table,
  value,
  onChange,
  label,
  placeholder = 'Select column',
  required = false,
  disabled = false,
  showType = true,
  className = '',
}: ColumnSelectorProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['table-info', catalog, schema, table],
    queryFn: () => fetchTableInfo(catalog, schema, table),
    enabled: !!catalog && !!schema && !!table,
  })

  const columns = data?.columns || []

  // Extract nested fields from MongoDB row type
  const extractNestedFields = (
    colName: string,
    rowType: string,
  ): Array<{ name: string; type: string }> => {
    const rowRegex = /row\(([^)]+)\)/
    const rowMatch = rowRegex.exec(rowType)
    if (!rowMatch) return []

    const fields = rowMatch[1].split(',').map((f) => f.trim())
    return fields
      .map((field) => {
        const [fieldName, fieldType] = field.split(/\s+/)
        return fieldName && fieldType
          ? { name: `${colName}.${fieldName}`, type: fieldType }
          : null
      })
      .filter((f): f is { name: string; type: string } => f !== null)
  }

  // Flatten nested columns (for MongoDB row types)
  const flattenColumns = (cols: typeof columns): Array<{ name: string; type: string }> => {
    const result: Array<{ name: string; type: string }> = []

    for (const col of cols) {
      if (col.type.startsWith('row(')) {
        // Extract nested fields from row type
        result.push(...extractNestedFields(col.name, col.type))
      } else {
        // Regular column
        result.push(col)
      }
    }

    return result
  }

  const flatColumns = flattenColumns(columns)

  return (
    <div className={className}>
      {label && <label className="mb-2 block text-sm font-medium">{label}</label>}
      <div className="relative">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled || !table || isLoading}
          className="w-full rounded-md border border-white/20 bg-black/30 px-3 py-2 text-sm text-white focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary disabled:opacity-50"
          required={required}
        >
          <option value="">{placeholder}</option>
          {flatColumns.map((col) => (
            <option key={col.name} value={col.name}>
              {showType ? `${col.name} (${col.type})` : col.name}
            </option>
          ))}
        </select>
        {isLoading && (
          <Loader2 className="absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 animate-spin text-muted-foreground" />
        )}
      </div>
    </div>
  )
}
