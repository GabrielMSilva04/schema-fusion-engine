import { Routes, Route } from 'react-router-dom'
import { Layout } from './components/layout/Layout'
import {
  Dashboard,
  QueryEditor,
  Discovery,
  Connectors,
  FusionViews,
  SchemaMatching,
  StarSchema,
  Settings,
} from './pages'

function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="query" element={<QueryEditor />} />
        <Route path="discovery" element={<Discovery />} />
        <Route path="connectors" element={<Connectors />} />
        <Route path="fusion" element={<FusionViews />} />
        <Route path="matching" element={<SchemaMatching />} />
        <Route path="star-schema" element={<StarSchema />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  )
}

export default App
