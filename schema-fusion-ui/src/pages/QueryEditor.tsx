export function QueryEditor() {
  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="border-b bg-card p-6">
        <h1 className="text-2xl font-bold">Query Editor</h1>
        <p className="text-sm text-muted-foreground">
          Execute SQL queries across multiple data sources
        </p>
      </div>

      {/* Editor Area */}
      <div className="flex flex-1 flex-col p-6">
        <div className="mb-4 flex items-center gap-4">
          <button className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
            Execute Query
          </button>
          <button className="rounded-md border px-4 py-2 text-sm font-medium hover:bg-accent">
            Format
          </button>
          <button className="rounded-md border px-4 py-2 text-sm font-medium hover:bg-accent">
            Clear
          </button>
        </div>

        {/* SQL Editor Placeholder */}
        <div className="flex-1 rounded-lg border bg-muted/50 p-4">
          <textarea
            className="h-full w-full resize-none bg-transparent font-mono text-sm outline-none"
            placeholder="-- Write your SQL query here
SELECT * FROM catalog.schema.table LIMIT 10;"
          />
        </div>

        {/* Results Area */}
        <div className="mt-6">
          <h3 className="mb-2 text-sm font-medium">Results</h3>
          <div className="rounded-lg border bg-card p-6">
            <p className="text-sm text-muted-foreground">
              Query results will appear here after execution.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
