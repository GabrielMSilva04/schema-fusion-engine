import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Plus,
  Loader2,
  AlertCircle,
  Search,
  Eye,
  Trash2,
  Database,
  Code2,
  X,
  Layers,
} from 'lucide-react'
import { listGlobalSchemas, deleteGlobalSchema } from '@/api/fusion'
import type { FusionView, FusionViewListResponse } from '@/types/fusion'
import { CreateFusionViewForm } from '@/components/create-fusion-view-form'

export function FusionViews() {
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedView, setSelectedView] = useState<FusionView | null>(null)
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false)
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  // Fetch fusion views
  const {
    data: viewsData,
    isLoading,
    error,
  } = useQuery<FusionViewListResponse>({
    queryKey: ['fusion-views'],
    queryFn: listGlobalSchemas,
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: deleteGlobalSchema,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fusion-views'] })
      setSelectedView(null)
    },
  })

  // Filter views based on search
  const filteredViews =
    viewsData?.views.filter((view) =>
      view.view_name.toLowerCase().includes(searchQuery.toLowerCase())
    ) || []

  const handleDelete = async (viewName: string) => {
    if (confirm(`Are you sure you want to delete the view "${viewName}"?`)) {
      await deleteMutation.mutateAsync(viewName)
    }
  }

  const handleQueryInEditor = (view: FusionView) => {
    // Navigate to Query Editor with pre-populated query
    navigate(`/query?table=${view.view_name}&catalog=${view.view_catalog}&schema=${view.view_schema}`)
  }

  const handleCreateStarSchema = (view: FusionView) => {
    // Navigate to Star Schemas page with pre-selected view
    navigate(`/star-schema?sourceView=${view.view_catalog}.${view.view_schema}.${view.view_name}`)
  }

  return (
    <div className="container mx-auto p-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Fusion Views</h1>
          <p className="text-muted-foreground">
            Create and manage federated views combining multiple data sources
          </p>
        </div>
        <button
          onClick={() => setIsCreateDialogOpen(true)}
          className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          <Plus className="mr-2 inline-block h-4 w-4" />
          Create View
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Views List */}
        <div className="rounded-lg border border-border bg-card p-6">
          <div className="mb-4">
            <h2 className="mb-3 text-lg font-semibold">Views</h2>

            {/* Search */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                type="text"
                placeholder="Search views..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full rounded-md border border-border bg-background py-2 pl-9 pr-3 text-sm placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>
          </div>

          {/* Loading State */}
          {isLoading && (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
          )}

          {/* Error State */}
          {error && (
            <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-4 text-sm text-destructive">
              <AlertCircle className="h-5 w-5" />
              <div>
                <div className="font-medium">Failed to load fusion views</div>
                <div className="text-xs">{(error as Error).message}</div>
              </div>
            </div>
          )}

          {/* Empty State */}
          {!isLoading && !error && filteredViews.length === 0 && (
            <div className="py-12 text-center">
              <Database className="mx-auto mb-3 h-12 w-12 text-muted-foreground opacity-50" />
              <p className="text-sm text-muted-foreground">
                {searchQuery ? 'No views found' : 'No fusion views created yet'}
              </p>
            </div>
          )}

          {/* Views List */}
          {!isLoading && !error && filteredViews.length > 0 && (
            <div className="space-y-2">
              {filteredViews.map((view: FusionView) => (
                <div
                  key={view.view_name}
                  className={`rounded-md border border-border p-4 transition-colors ${selectedView?.view_name === view.view_name
                    ? 'border-primary bg-primary/10'
                    : 'hover:border-border hover:bg-muted'
                    }`}
                >
                  <div className="mb-2 flex items-start justify-between">
                    <div className="flex-1">
                      <h3 className="font-medium">{view.view_name}</h3>
                      {view.description && (
                        <p className="mt-1 text-xs text-muted-foreground">
                          {view.description}
                        </p>
                      )}
                    </div>
                    <div className="flex gap-1">
                      <button
                        onClick={() => setSelectedView(view)}
                        className="rounded p-1.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                        title="View details"
                      >
                        <Eye className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(view.view_name)}
                        disabled={deleteMutation.isPending}
                        className="rounded p-1.5 text-muted-foreground transition-colors hover:bg-destructive/20 hover:text-destructive disabled:opacity-50"
                        title="Delete view"
                      >
                        {deleteMutation.isPending &&
                          deleteMutation.variables === view.view_name ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Trash2 className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-2 text-xs">
                    <span className="rounded-full bg-primary/20 px-2 py-0.5 text-primary">
                      {view.fusion_type.toUpperCase()}
                    </span>
                    <span className="rounded-full bg-muted px-2 py-0.5 text-muted-foreground">
                      {view.source_count} sources
                    </span>
                    {view.enable_type_coercion && (
                      <span className="rounded-full bg-white/10 px-2 py-0.5 text-muted-foreground">
                        Type coercion
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* View Details */}
        <div className="rounded-lg border border-border bg-card p-6">
          {selectedView ? (
            <div className="space-y-6">
              <div>
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="text-lg font-semibold">View Details</h2>
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleQueryInEditor(selectedView)}
                      className="flex items-center gap-2 rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
                    >
                      <Code2 className="h-4 w-4" />
                      Query in Editor
                    </button>
                    <button
                      onClick={() => handleCreateStarSchema(selectedView)}
                      className="flex items-center gap-2 rounded-md border border-primary bg-transparent px-3 py-1.5 text-sm font-medium text-primary hover:bg-primary/10 transition-colors"
                    >
                      <Layers className="h-4 w-4" />
                      Create Star Schema
                    </button>
                  </div>
                </div>

                <div className="space-y-4">
                  {/* Basic Info */}
                  <div>
                    <h3 className="mb-2 text-sm font-medium text-muted-foreground">
                      Basic Information
                    </h3>
                    <div className="space-y-2 rounded-md border border-border bg-muted p-3 text-sm">
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Name:</span>
                        <span className="font-mono">{selectedView.view_name}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Type:</span>
                        <span className="uppercase">{selectedView.fusion_type}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Location:</span>
                        <span className="font-mono">
                          {selectedView.view_catalog}.{selectedView.view_schema}
                        </span>
                      </div>
                      {selectedView.created_at && (
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Created:</span>
                          <span>
                            {new Date(selectedView.created_at).toLocaleDateString()}
                          </span>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Sources */}
                  <div>
                    <h3 className="mb-2 text-sm font-medium text-muted-foreground">
                      Data Sources ({selectedView.source_count})
                    </h3>
                    <div className="space-y-2">
                      {selectedView.sources.map((source) => (
                        <div
                          key={`${source.catalog}-${source.schema}-${source.table}-${source.alias || ''}`}
                          className="rounded-md border border-white/10 bg-black/20 p-3 text-sm"
                        >
                          <div className="font-mono">
                            {source.catalog}.{source.schema}.{source.table}
                          </div>
                          {source.alias && (
                            <div className="mt-1 text-xs text-muted-foreground">
                              Alias: {source.alias}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* SQL */}
                  <div>
                    <h3 className="mb-2 text-sm font-medium text-muted-foreground">
                      Generated SQL
                    </h3>
                    <div className="max-h-64 overflow-auto rounded-md border border-border bg-muted p-4">
                      <pre className="text-xs font-mono text-white">
                        {selectedView.view_sql}
                      </pre>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex h-full items-center justify-center py-12">
              <div className="text-center">
                <Code2 className="mx-auto mb-3 h-12 w-12 text-muted-foreground opacity-50" />
                <p className="text-sm text-muted-foreground">
                  Select a view to see details
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      {isCreateDialogOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4">
          <div className="relative w-full max-w-4xl max-h-[90vh] overflow-y-auto rounded-lg border border-white/10 bg-zinc-900 p-6 shadow-2xl">
            <button
              onClick={() => setIsCreateDialogOpen(false)}
              className="absolute right-4 top-4 rounded-md p-2 text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              <X className="h-5 w-5" />
            </button>

            <h2 className="mb-6 text-2xl font-bold">Create Fusion View</h2>

            <CreateFusionViewForm
              onSuccess={() => {
                queryClient.invalidateQueries({ queryKey: ['fusion-views'] })
                setIsCreateDialogOpen(false)
              }}
              onCancel={() => setIsCreateDialogOpen(false)}
            />
          </div>
        </div>
      )}
    </div>
  )
}
