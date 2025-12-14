export function SchemaMatching() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Schema Matching</h1>
        <p className="text-muted-foreground">
          Automatically match and align schemas across different data sources
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Source Schema */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Source Schema</h2>
          <div className="space-y-4">
            <div>
              <label className="mb-2 block text-sm font-medium">Catalog</label>
              <select className="w-full rounded-md border border-white bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none">
                <option>Select a catalog...</option>
                <option>postgres</option>
                <option>mongodb</option>
              </select>
            </div>
            <div>
              <label className="mb-2 block text-sm font-medium">Schema</label>
              <select className="w-full rounded-md border border-white/30 bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none">
                <option>Select a schema...</option>
              </select>
            </div>
            <div>
              <label className="mb-2 block text-sm font-medium">Table</label>
              <select className="w-full rounded-md border border-white/30 bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none">
                <option>Select a table...</option>
              </select>
            </div>
          </div>
        </div>

        {/* Target Schema */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Target Schema</h2>
          <div className="space-y-4">
            <div>
              <label className="mb-2 block text-sm font-medium">Catalog</label>
              <select className="w-full rounded-md border border-white/30 bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none">
                <option>Select a catalog...</option>
                <option>postgres</option>
                <option>mongodb</option>
              </select>
            </div>
            <div>
              <label className="mb-2 block text-sm font-medium">Schema</label>
              <select className="w-full rounded-md border border-white/30 bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none">
                <option>Select a schema...</option>
              </select>
            </div>
            <div>
              <label className="mb-2 block text-sm font-medium">Table</label>
              <select className="w-full rounded-md border border-white/30 bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none">
                <option>Select a table...</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Match Button */}
      <div className="mt-6 text-center">
        <button className="rounded-md bg-primary px-6 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
          Match Schemas
        </button>
      </div>

      {/* Results */}
      <div className="mt-8 rounded-lg border bg-card p-6">
        <h2 className="mb-4 text-lg font-semibold">Matching Results</h2>
        <p className="text-sm text-muted-foreground">
          Schema matching results and column mappings will appear here.
        </p>
      </div>
    </div>
  )
}
