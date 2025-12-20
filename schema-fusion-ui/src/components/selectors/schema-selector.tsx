/**
 * Schema selector component
 * Reusable dropdown for selecting a schema from a catalog
 */

import { useQuery } from '@tanstack/react-query'
import { Loader2 } from 'lucide-react'
import { fetchSchemas } from '@/api/discovery'

interface SchemaSelectorProps {
  readonly catalog: string
  readonly value: string
  readonly onChange: (schema: string) => void
  readonly label?: string
  readonly placeholder?: string
  readonly required?: boolean
  readonly disabled?: boolean
  readonly className?: string
}

export function SchemaSelector({
  catalog,
  value,
  onChange,
  label,
  placeholder = 'Select Schema',
  required = false,
  disabled = false,
  className = '',
}: SchemaSelectorProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['schemas', catalog],
    queryFn: () => fetchSchemas(catalog),
    enabled: !!catalog,
  })

  const schemas = data?.schemas || []

  return (
    <div className={className}>
      {label && <label className="mb-2 block text-sm font-medium">{label}</label>}
      <div className="relative">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled || !catalog || isLoading}
          className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary disabled:opacity-50"
          required={required}
        >
          <option value="">{placeholder}</option>
          {schemas.map((schema) => (
            <option key={schema} value={schema}>
              {schema}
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
