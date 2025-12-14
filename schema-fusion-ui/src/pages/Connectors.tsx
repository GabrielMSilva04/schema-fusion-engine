export function Connectors() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Connectors</h1>
          <p className="text-muted-foreground">
            Manage data source connectors (PostgreSQL, MongoDB, Kafka, etc.)
          </p>
        </div>
        <button className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
          Add Connector
        </button>
      </div>

      {/* Connectors Grid */}
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {/* Connector Card Template */}
        <div className="rounded-lg border bg-card p-6">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-semibold">PostgreSQL</h3>
            <span className="rounded-full bg-green-500/10 px-2 py-1 text-xs font-medium text-green-500">
              Active
            </span>
          </div>
          <p className="mb-4 text-sm text-muted-foreground">
            Relational database connector
          </p>
          <div className="flex gap-2">
            <button className="flex-1 rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
              Configure
            </button>
            <button className="flex-1 rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
              Disable
            </button>
          </div>
        </div>

        <div className="rounded-lg border bg-card p-6">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-semibold">MongoDB</h3>
            <span className="rounded-full bg-green-500/10 px-2 py-1 text-xs font-medium text-green-500">
              Active
            </span>
          </div>
          <p className="mb-4 text-sm text-muted-foreground">
            NoSQL document database
          </p>
          <div className="flex gap-2">
            <button className="flex-1 rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
              Configure
            </button>
            <button className="flex-1 rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
              Disable
            </button>
          </div>
        </div>

        <div className="rounded-lg border bg-card p-6">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-semibold">Kafka</h3>
            <span className="rounded-full bg-gray-500/10 px-2 py-1 text-xs font-medium text-gray-500">
              Inactive
            </span>
          </div>
          <p className="mb-4 text-sm text-muted-foreground">
            Streaming data connector
          </p>
          <div className="flex gap-2">
            <button className="flex-1 rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
              Configure
            </button>
            <button className="flex-1 rounded-md border px-3 py-1.5 text-xs hover:bg-accent">
              Enable
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
