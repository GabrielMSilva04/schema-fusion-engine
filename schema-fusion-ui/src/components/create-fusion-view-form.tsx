import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Loader2, AlertCircle, Plus } from 'lucide-react'
import { createFusionView, createMultiSourceView } from '@/api/fusion'
import { SourceCard } from '@/components/source-card'
import { ColumnSelector } from '@/components/selectors'
import type { MultiSourceViewRequest, MultiDataSource, MultiColumnMatch } from '@/types/fusion'

interface CreateFusionViewFormProps {
  readonly onSuccess: () => void
  readonly onCancel: () => void
}

interface SourceState extends MultiDataSource {
  id: string
}

export function CreateFusionViewForm({
  onSuccess,
  onCancel,
}: CreateFusionViewFormProps) {
  // Start with 2 sources minimum
  const [sources, setSources] = useState<SourceState[]>([
    { id: 's1', catalog: '', schema: '', table: '', alias: 's1' },
    { id: 's2', catalog: '', schema: '', table: '', alias: 's2' },
  ])

  const [viewName, setViewName] = useState('')
  const [fusionType, setFusionType] = useState<'join' | 'union'>('join')
  const [enableTypeCoercion, setEnableTypeCoercion] = useState(false)

  // Multi-column matches: { global: "customer_id", mappings: [{source: "s1", column: "id"}, ...] }
  const [matches, setMatches] = useState<MultiColumnMatch[]>([])

  // For adding new match
  const [newMatch, setNewMatch] = useState<{
    global: string
    sourceId: string
    column: string
  }>({
    global: '',
    sourceId: 's1',
    column: '',
  })

  const createMutation = useMutation({
    mutationFn: async (data: MultiSourceViewRequest) => {
      // If exactly 2 sources, could use simple API, but let's use multi-source for consistency
      return createMultiSourceView(data)
    },
    onSuccess: () => {
      onSuccess()
    },
  })

  const handleAddSource = () => {
    const newId = `s${sources.length + 1}`
    setSources([
      ...sources,
      { id: newId, catalog: '', schema: '', table: '', alias: newId },
    ])
  }

  const handleRemoveSource = (id: string) => {
    if (sources.length <= 2) return // Keep minimum 2 sources
    setSources(sources.filter((s) => s.id !== id))
  }

  const updateSource = (
    id: string,
    field: keyof MultiDataSource,
    value: string
  ) => {
    setSources(
      sources.map((s) =>
        s.id === id ? { ...s, [field]: value } : s
      )
    )
  }

  const handleAddMatch = () => {
    if (!newMatch.global || !newMatch.column) return

    // Find if this global column already exists
    const existingMatch = matches.find((m) => m.global === newMatch.global)

    if (existingMatch) {
      // Add mapping to existing match
      setMatches(
        matches.map((m) =>
          m.global === newMatch.global
            ? {
              ...m,
              mappings: [
                ...m.mappings,
                { source: newMatch.sourceId, column: newMatch.column },
              ],
            }
            : m
        )
      )
    } else {
      // Create new match
      setMatches([
        ...matches,
        {
          global: newMatch.global,
          mappings: [{ source: newMatch.sourceId, column: newMatch.column }],
        },
      ])
    }

    setNewMatch({ global: '', sourceId: 's1', column: '' })
  }

  const handleRemoveMapping = (globalName: string, sourceId: string) => {
    setMatches(
      matches
        .map((m) => ({
          ...m,
          mappings: m.mappings.filter((mapping) =>
            !(m.global === globalName && mapping.source === sourceId)
          ),
        }))
        .filter((m) => m.mappings.length > 0) // Remove matches with no mappings
    )
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    const requestData: MultiSourceViewRequest = {
      view_name: viewName,
      sources: sources.map(({ id, ...rest }) => rest), // Remove 'id' field
      matches,
      fusion_type: fusionType,
      enable_type_coercion: enableTypeCoercion,
    }

    await createMutation.mutateAsync(requestData)
  }

  const isValid =
    viewName &&
    sources.every((s) => s.catalog && s.schema && s.table) &&
    matches.length > 0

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
          value={viewName}
          onChange={(e) => setViewName(e.target.value)}
          placeholder="e.g., unified_customer_data"
          className="w-full rounded-md border border-white/20 bg-black/30 px-3 py-2 text-sm text-white placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
          required
        />
      </div>

      {/* Fusion Type */}
      <div>
        <label className="mb-2 block text-sm font-medium">Fusion Type</label>
        <div className="flex gap-4">
          <label className="flex items-center gap-2">
            <input
              type="radio"
              checked={fusionType === 'join'}
              onChange={() => setFusionType('join')}
              className="text-primary"
            />
            <span className="text-sm">Join (match records)</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="radio"
              checked={fusionType === 'union'}
              onChange={() => setFusionType('union')}
              className="text-primary"
            />
            <span className="text-sm">Union (combine all)</span>
          </label>
        </div>
      </div>

      {/* Sources */}
      <div>
        <div className="mb-3 flex items-center justify-between">
          <label className="text-sm font-medium">
            Data Sources ({sources.length})
          </label>
          <button
            type="button"
            onClick={handleAddSource}
            className="flex items-center gap-1 rounded-md bg-primary/20 px-3 py-1.5 text-sm font-medium text-primary hover:bg-primary/30"
          >
            <Plus className="h-4 w-4" />
            Add Source
          </button>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {sources.map((source) => (
            <SourceCard
              key={source.id}
              alias={source.alias}
              catalog={source.catalog}
              schema={source.schema}
              table={source.table}
              onCatalogChange={(catalog) =>
                updateSource(source.id, 'catalog', catalog)
              }
              onSchemaChange={(schema) =>
                updateSource(source.id, 'schema', schema)
              }
              onTableChange={(table) =>
                updateSource(source.id, 'table', table)
              }
              onRemove={() => handleRemoveSource(source.id)}
              canRemove={sources.length > 2}
            />
          ))}
        </div>
      </div>

      {/* Column Matches */}
      <div>
        <label className="mb-2 block text-sm font-medium">
          Column Matches ({matches.reduce((acc, m) => acc + m.mappings.length, 0)} mappings)
        </label>

        {/* Existing Matches */}
        {matches.length > 0 && (
          <div className="mb-3 space-y-3">
            {matches.map((match) => (
              <div
                key={match.global}
                className="rounded-md border border-white/10 bg-black/20 p-3"
              >
                <div className="mb-2 text-sm font-medium text-primary">
                  {match.global}
                </div>
                <div className="space-y-1">
                  {match.mappings.map((mapping) => (
                    <div
                      key={`${match.global}-${mapping.source}`}
                      className="flex items-center justify-between text-xs"
                    >
                      <span className="font-mono">
                        {mapping.source}.{mapping.column}
                      </span>
                      <button
                        type="button"
                        onClick={() =>
                          handleRemoveMapping(match.global, mapping.source)
                        }
                        className="text-muted-foreground hover:text-destructive"
                      >
                        ×
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Add New Match */}
        <div className="grid grid-cols-3 gap-3">
          <input
            type="text"
            value={newMatch.global}
            onChange={(e) =>
              setNewMatch({ ...newMatch, global: e.target.value })
            }
            placeholder="Global column name"
            className="rounded-md border border-white/20 bg-black/30 px-3 py-2 text-sm text-white placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
          />

          <select
            value={newMatch.sourceId}
            onChange={(e) =>
              setNewMatch({ ...newMatch, sourceId: e.target.value })
            }
            className="rounded-md border border-white/20 bg-black/30 px-3 py-2 text-sm text-white focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
          >
            {sources.map((s) => (
              <option key={s.id} value={s.id}>
                {s.alias}
              </option>
            ))}
          </select>

          <ColumnSelector
            catalog={
              sources.find((s) => s.id === newMatch.sourceId)?.catalog || ''
            }
            schema={
              sources.find((s) => s.id === newMatch.sourceId)?.schema || ''
            }
            table={
              sources.find((s) => s.id === newMatch.sourceId)?.table || ''
            }
            value={newMatch.column}
            onChange={(column) => setNewMatch({ ...newMatch, column })}
            placeholder="Source column"
          />
        </div>

        <button
          type="button"
          onClick={handleAddMatch}
          disabled={!newMatch.global || !newMatch.column}
          className="mt-3 w-full rounded-md bg-primary/20 px-4 py-2 text-sm font-medium text-primary hover:bg-primary/30 disabled:opacity-50"
        >
          Add Column Mapping
        </button>
      </div>

      {/* Type Coercion */}
      <label className="flex items-center gap-2">
        <input
          type="checkbox"
          checked={enableTypeCoercion}
          onChange={(e) => setEnableTypeCoercion(e.target.checked)}
          className="text-primary"
        />
        <span className="text-sm">Enable automatic type coercion</span>
      </label>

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
            'Create Fusion View'
          )}
        </button>
      </div>
    </form>
  )
}
