import { NotImplemented } from '@/components/not-implemented'

export function QueryEditor() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Query Editor</h1>
        <p className="text-muted-foreground">
          Execute SQL queries across multiple data sources
        </p>
      </div>
      <NotImplemented feature="Query Editor" />
    </div>
  )
}
