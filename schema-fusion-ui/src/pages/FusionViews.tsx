import { NotImplemented } from '@/components/not-implemented'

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

      <NotImplemented feature="Fusion Views" />
    </div>
  )
}
