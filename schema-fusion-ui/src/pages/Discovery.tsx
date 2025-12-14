import { NotImplemented } from '@/components/not-implemented'

export function Discovery() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Data Sources</h1>
        <p className="text-muted-foreground">
          Browse catalogs, schemas, and tables across all connected data sources
        </p>
      </div>

      <NotImplemented feature="Data Sources Discovery" />
    </div>
  )
}
