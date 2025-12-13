import { Routes, Route } from 'react-router-dom'

function App() {
  return (
    <div className="min-h-screen bg-background">
      <Routes>
        <Route path="/" element={<div className="container mx-auto p-8">SchemaFusion UI</div>} />
      </Routes>
    </div>
  )
}

export default App
