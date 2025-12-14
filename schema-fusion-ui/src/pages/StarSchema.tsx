export function StarSchema() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Star Schemas</h1>
          <p className="text-muted-foreground">
            Create and manage star schemas for OLAP-style analytical queries
          </p>
        </div>
        <button className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
          Create Star Schema
        </button>
      </div>

      {/* Star Schema List */}
      <div className="space-y-4">
        <div className="rounded-lg border bg-card p-6">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="font-semibold">sales_analytics</h3>
              <p className="mt-1 text-sm text-muted-foreground">
                Star schema for sales data analysis
              </p>
            </div>
            <div className="flex gap-2">
              <button className="rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
                View
              </button>
              <button className="rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
                Query
              </button>
              <button className="rounded-md border border-destructive px-3 py-1.5 text-xs text-destructive hover:bg-destructive/10">
                Delete
              </button>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="font-medium">Fact Table:</span>{' '}
              <span className="text-muted-foreground">sales_facts</span>
            </div>
            <div>
              <span className="font-medium">Dimensions:</span>{' '}
              <span className="text-muted-foreground">4 (customer, product, time, location)</span>
            </div>
          </div>
        </div>

        <div className="rounded-lg border border-dashed bg-card p-12 text-center">
          <p className="text-sm text-muted-foreground">
            No star schemas created yet. Click "Create Star Schema" to get started.
          </p>
        </div>
      </div>

      {/* Info Section */}
      <div className="mt-8 rounded-lg border bg-muted/50 p-6">
        <h3 className="mb-2 text-sm font-semibold">What are Star Schemas?</h3>
        <p className="text-sm text-muted-foreground">
          Star schemas organize data into fact tables (measures) and dimension tables (descriptive attributes),
          optimizing for analytical queries and business intelligence workloads.
        </p>
      </div>
    </div>
  )
}
