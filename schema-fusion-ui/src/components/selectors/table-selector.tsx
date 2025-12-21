/**
 * Table selector component
 * Reusable dropdown for selecting a table from a schema
 */

import { useQuery } from '@tanstack/react-query'
import { Loader2 } from 'lucide-react'
import { fetchTables } from '@/api/discovery'

interface TableSelectorProps {
  readonly catalog: string
  readonly schema: string
  readonly value: string
  readonly onChange: (table: string) => void
  readonly label?: string
  readonly placeholder?: string
  readonly required?: boolean
  readonly disabled?: boolean
  readonly className?: string
}

export function TableSelector({
  catalog,
  schema,
  value,
  onChange,
  label,
  placeholder = 'Select Table',
  required = false,
  disabled = false,
  className = '',
}: TableSelectorProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['tables', catalog, schema],
    queryFn: () => fetchTables(catalog, schema),
    enabled: !!catalog && !!schema,
  })

  const tables = data?.tables || []

  return (
    <div className={className}>
      {label && <label className="mb-2 block text-sm font-medium">{label}</label>}
      <div className="relative">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled || !schema || isLoading}
          className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary disabled:opacity-50"
          required={required}
        >
          <option value="">{placeholder}</option>
          {tables.map((table) => (
            <option key={table.name} value={table.name}>
              {table.name}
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
