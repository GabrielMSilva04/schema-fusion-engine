import { Routes, Route } from 'react-router-dom'

function App() {
  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center gap-3">
            <img src="/logo.png" alt="SchemaFusion" className="h-10 w-10" />
            <div>
              <h1 className="text-xl font-bold">SchemaFusion Engine</h1>
              <p className="text-sm text-muted-foreground">Unified Data Integration Platform</p>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main>
        <Routes>
          <Route path="/" element={
            <div className="container mx-auto p-8">
              <h2 className="text-2xl font-semibold mb-4">Welcome to SchemaFusion</h2>
              <p className="text-muted-foreground">
                Federated query engine and data integration platform
              </p>
            </div>
          } />
        </Routes>
      </main>
    </div>
  )
}

export default App
