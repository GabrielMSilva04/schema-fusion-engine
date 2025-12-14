export function Settings() {
  return (
    <div className="container mx-auto p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="text-muted-foreground">
          Configure SchemaFusion Engine settings and preferences
        </p>
      </div>

      <div className="space-y-6">
        {/* General Settings */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-lg font-semibold">General</h2>
          <div className="space-y-4">
            <div>
              <label className="mb-2 block text-sm font-medium">API Endpoint</label>
              <input
                type="text"
                className="w-full rounded-md border border-white/30 bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none"
                placeholder="http://localhost:8000"
              />
            </div>
            <div>
              <label className="mb-2 block text-sm font-medium">API Key</label>
              <input
                type="password"
                className="w-full rounded-md border border-white/30 bg-black/80 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none"
                placeholder="Enter your API key"
              />
            </div>
          </div>
        </div>

        {/* Query Settings */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Query Execution</h2>
          <div className="space-y-4">
            <div>
              <label className="mb-2 block text-sm font-medium">Default Query Timeout (seconds)</label>
              <input
                type="number"
                className="w-full rounded-md border border-white/30 bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none"
                placeholder="300"
              />
            </div>
            <div>
              <label className="mb-2 block text-sm font-medium">Max Rows per Query</label>
              <input
                type="number"
                className="w-full rounded-md border border-white/30 bg-black/30 px-3 py-2 text-sm text-white focus:border-white/50 focus:outline-none"
                placeholder="10000"
              />
            </div>
            <div className="flex items-center gap-2">
              <input type="checkbox" id="enable-cache" className="rounded" />
              <label htmlFor="enable-cache" className="text-sm font-medium">
                Enable query result caching
              </label>
            </div>
          </div>
        </div>

        {/* System Info */}
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-lg font-semibold">System Information</h2>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Version</span>
              <span className="font-medium">0.14.0</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">API Status</span>
              <span className="font-medium text-green-500">Connected</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Trino Status</span>
              <span className="font-medium text-green-500">Running</span>
            </div>
          </div>
        </div>

        {/* Actions */}
        <div className="flex gap-4">
          <button className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
            Save Settings
          </button>
          <button className="rounded-md border px-4 py-2 text-sm font-medium hover:bg-accent">
            Reset to Defaults
          </button>
        </div>
      </div>
    </div>
  )
}
