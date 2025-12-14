export function FusionViews() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Fusion Views</h1>
          <p className="text-muted-foreground">
            Create and manage federated views combining multiple data sources
          </p>
        </div>
        <button className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
          Create View
        </button>
      </div>

      {/* Views List */}
      <div className="space-y-4">
        <div className="rounded-lg border bg-card p-6">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="font-semibold">global_customers_fusion</h3>
              <p className="mt-1 text-sm text-muted-foreground">
                Combines customer data from PostgreSQL and MongoDB
              </p>
            </div>
            <div className="flex gap-2">
              <button className="rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
                Edit
              </button>
              <button className="rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
                Query
              </button>
              <button className="rounded-md border border-destructive px-3 py-1.5 text-xs text-destructive hover:bg-destructive/10">
                Delete
              </button>
            </div>
          </div>
          <div className="flex gap-4 text-xs text-muted-foreground">
            <span>Sources: 2</span>
            <span>Columns: 8</span>
            <span>Created: 2024-01-15</span>
          </div>
        </div>

        <div className="rounded-lg border border-dashed bg-card p-12 text-center">
          <p className="text-sm text-muted-foreground">
            No fusion views created yet. Click "Create View" to get started.
          </p>
        </div>
      </div>
    </div>
  )
}
