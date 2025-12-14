import { NotImplemented } from '@/components/not-implemented'

export function Settings() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="text-muted-foreground">
          Configure SchemaFusion Engine settings and preferences
        </p>
      </div>

      <NotImplemented feature="Settings" />
    </div>
  )
}
