import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Loader2, AlertCircle } from 'lucide-react'
import { createFusionView } from '@/api/fusion'
import { DataSourceSelector } from '@/components/data-source-selector'
import { ColumnSelector } from '@/components/selectors'
import type { CreateViewRequest } from '@/types/fusion'

interface CreateFusionViewFormProps {
  readonly onSuccess: () => void
  readonly onCancel: () => void
}

export function CreateFusionViewForm({
  onSuccess,
  onCancel,
}: CreateFusionViewFormProps) {
  const [formData, setFormData] = useState<CreateViewRequest>({
    view_name: '',
    source_a: { catalog: '', schema: '', table: '' },
    source_b: { catalog: '', schema: '', table: '' },
    matches: [],
    join_key_a: 'id',
    join_key_b: 'id',
  })

  const [newMatch, setNewMatch] = useState({
    source_col: '',
    target_col: '',
    confidence: 1,
  })

  const createMutation = useMutation({
    mutationFn: createFusionView,
    onSuccess: () => {
      onSuccess()
    },
  })

  const handleAddMatch = () => {
    if (newMatch.source_col && newMatch.target_col) {
      setFormData({
        ...formData,
        matches: [...formData.matches, { ...newMatch }],
      })
      setNewMatch({ source_col: '', target_col: '', confidence: 1 })
    }
  }

  const handleRemoveMatch = (index: number) => {
    setFormData({
      ...formData,
      matches: formData.matches.filter((_, i) => i !== index),
    })
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    await createMutation.mutateAsync(formData)
  }

  const isValid =
    formData.view_name &&
    formData.source_a.catalog &&
    formData.source_a.schema &&
    formData.source_a.table &&
    formData.source_b.catalog &&
    formData.source_b.schema &&
    formData.source_b.table &&
    formData.matches.length > 0

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* View Name */}
      <div>
        <label htmlFor="view-name" className="mb-2 block text-sm font-medium">
          View Name
        </label>
        <input
          id="view-name"
          type="text"
          value={formData.view_name}
          onChange={(e) =>
            setFormData({ ...formData, view_name: e.target.value })
          }
          placeholder="e.g., global_customers"
          className="w-full rounded-md border border-white/20 bg-black/30 px-3 py-2 text-sm text-white placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
          required
        />
      </div>

      {/* Sources */}
      <div className="grid grid-cols-2 gap-4">
        {/* Source A */}
        <div className="rounded-lg border border-white/10 bg-black/20 p-4">
          <h3 className="mb-3 text-sm font-semibold">Source A</h3>
          <DataSourceSelector
            catalog={formData.source_a.catalog}
            schema={formData.source_a.schema}
            table={formData.source_a.table}
            onCatalogChange={(catalog) =>
              setFormData({
                ...formData,
                source_a: { catalog, schema: '', table: '' },
              })
            }
            onSchemaChange={(schema) =>
              setFormData({
                ...formData,
                source_a: { ...formData.source_a, schema, table: '' },
              })
            }
            onTableChange={(table) =>
              setFormData({
                ...formData,
                source_a: { ...formData.source_a, table },
              })
            }
            required
          />

          <div className="mt-3">
            <ColumnSelector
              catalog={formData.source_a.catalog}
              schema={formData.source_a.schema}
              table={formData.source_a.table}
              value={formData.join_key_a || ''}
              onChange={(join_key_a) => setFormData({ ...formData, join_key_a })}
              label="Join Key"
              placeholder="Select join key"
              required
            />
          </div>
        </div>

        {/* Source B */}
        <div className="rounded-lg border border-white/10 bg-black/20 p-4">
          <h3 className="mb-3 text-sm font-semibold">Source B</h3>
          <DataSourceSelector
            catalog={formData.source_b.catalog}
            schema={formData.source_b.schema}
            table={formData.source_b.table}
            onCatalogChange={(catalog) =>
              setFormData({
                ...formData,
                source_b: { catalog, schema: '', table: '' },
              })
            }
            onSchemaChange={(schema) =>
              setFormData({
                ...formData,
                source_b: { ...formData.source_b, schema, table: '' },
              })
            }
            onTableChange={(table) =>
              setFormData({
                ...formData,
                source_b: { ...formData.source_b, table },
              })
            }
            required
          />

          <div className="mt-3">
            <ColumnSelector
              catalog={formData.source_b.catalog}
              schema={formData.source_b.schema}
              table={formData.source_b.table}
              value={formData.join_key_b || ''}
              onChange={(join_key_b) => setFormData({ ...formData, join_key_b })}
              label="Join Key"
              placeholder="Select join key"
              required
            />
          </div>
        </div>
      </div>

      {/* Column Matches */}
      <div>
        <label className="mb-2 block text-sm font-medium">
          Column Matches ({formData.matches.length})
        </label>

        {/* Existing Matches */}
        {formData.matches.length > 0 && (
          <div className="mb-3 space-y-2">
            {formData.matches.map((match, index) => (
              <div
                key={`${match.source_col}-${match.target_col}-${index}`}
                className="flex items-center gap-2 rounded-md border border-white/10 bg-black/20 p-3 text-sm"
              >
                <div className="flex-1">
                  <span className="font-mono">{match.source_col}</span>
                  <span className="mx-2 text-muted-foreground">→</span>
                  <span className="font-mono">{match.target_col}</span>
                  <span className="ml-2 text-xs text-muted-foreground">
                    ({Math.round(match.confidence * 100)}%)
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => handleRemoveMatch(index)}
                  className="rounded p-1 text-muted-foreground hover:bg-destructive/20 hover:text-destructive"
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Add New Match */}
        <div className="grid grid-cols-2 gap-3">
          <ColumnSelector
            catalog={formData.source_a.catalog}
            schema={formData.source_a.schema}
            table={formData.source_a.table}
            value={newMatch.source_col}
            onChange={(source_col) => setNewMatch({ ...newMatch, source_col })}
            placeholder="Source A column"
          />

          <ColumnSelector
            catalog={formData.source_b.catalog}
            schema={formData.source_b.schema}
            table={formData.source_b.table}
            value={newMatch.target_col}
            onChange={(target_col) => setNewMatch({ ...newMatch, target_col })}
            placeholder="Source B column"
          />
        </div>

        <button
          type="button"
          onClick={handleAddMatch}
          disabled={!newMatch.source_col || !newMatch.target_col}
          className="mt-3 w-full rounded-md bg-primary/20 px-4 py-2 text-sm font-medium text-primary hover:bg-primary/30 disabled:opacity-50"
        >
          Add Column Match
        </button>
      </div>

      {/* Error Display */}
      {createMutation.isError && (
        <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-4 text-sm text-destructive">
          <AlertCircle className="h-5 w-5" />
          <div>
            <div className="font-medium">Failed to create fusion view</div>
            <div className="text-xs">
              {(createMutation.error as Error).message}
            </div>
          </div>
        </div>
      )}

      {/* Actions */}
      <div className="flex justify-end gap-3">
        <button
          type="button"
          onClick={onCancel}
          disabled={createMutation.isPending}
          className="rounded-md border border-white/20 px-4 py-2 text-sm font-medium hover:bg-white/5 disabled:opacity-50"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={!isValid || createMutation.isPending}
          className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
        >
          {createMutation.isPending ? (
            <>
              <Loader2 className="mr-2 inline-block h-4 w-4 animate-spin" />
              Creating...
            </>
          ) : (
            'Create View'
          )}
        </button>
      </div>
    </form>
  )
}
