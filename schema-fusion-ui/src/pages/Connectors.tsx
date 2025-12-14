import { NotImplemented } from '@/components/not-implemented'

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

      <NotImplemented feature="Connector Management" />
    </div>
  )
}
