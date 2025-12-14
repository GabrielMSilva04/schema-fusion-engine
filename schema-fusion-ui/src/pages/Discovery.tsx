export function Discovery() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Data Sources</h1>
        <p className="text-muted-foreground">
          Browse catalogs, schemas, and tables across all connected data sources
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Catalogs */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Catalogs</h2>
          <div className="space-y-2">
            <p className="text-sm text-muted-foreground">
              Connected data source catalogs will appear here.
            </p>
          </div>
        </div>

        {/* Schemas */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Schemas</h2>
          <div className="space-y-2">
            <p className="text-sm text-muted-foreground">
              Select a catalog to view its schemas.
            </p>
          </div>
        </div>

        {/* Tables */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Tables</h2>
          <div className="space-y-2">
            <p className="text-sm text-muted-foreground">
              Select a schema to view its tables.
            </p>
          </div>
        </div>
      </div>

      {/* Table Details */}
      <div className="mt-6 rounded-lg border bg-card p-6">
        <h2 className="mb-4 text-lg font-semibold">Table Details</h2>
        <p className="text-sm text-muted-foreground">
          Select a table to view its columns and metadata.
        </p>
      </div>
    </div>
  )
}
