/**
 * Catalog selector component
 * Reusable dropdown for selecting a catalog
 */

import { useQuery } from '@tanstack/react-query'
import { Loader2 } from 'lucide-react'
import { fetchCatalogs } from '@/api/discovery'

interface CatalogSelectorProps {
  readonly value: string
  readonly onChange: (catalog: string) => void
  readonly label?: string
  readonly placeholder?: string
  readonly required?: boolean
  readonly disabled?: boolean
  readonly className?: string
}

export function CatalogSelector({
  value,
  onChange,
  label,
  placeholder = 'Select Catalog',
  required = false,
  disabled = false,
  className = '',
}: CatalogSelectorProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['catalogs'],
    queryFn: fetchCatalogs,
  })

  const catalogs = data?.catalogs || []

  return (
    <div className={className}>
      {label && <label className="mb-2 block text-sm font-medium">{label}</label>}
      <div className="relative">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled || isLoading}
          className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary disabled:opacity-50"
          required={required}
        >
          <option value="">{placeholder}</option>
          {catalogs.map((catalog) => (
            <option key={catalog} value={catalog}>
              {catalog}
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
