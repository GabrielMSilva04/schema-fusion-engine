# UI Implementation Guide

This guide outlines what needs to be done to add a web UI to SchemaFusion Engine.

## Current Architecture Status

✅ **Already Ready for UI:**
- Core layer has all business logic (reusable by UI)
- RESTful API with consistent endpoints
- CORS middleware available (currently disabled)
- API key authentication system
- Well-structured response models
- Error handling in place

## Architecture Overview

```
┌─────────────────────────────────────────┐
│         UI Layer (New)                   │
│  - React/Vue/Angular frontend            │
│  - Calls REST API                        │
└─────────────────┬───────────────────────┘
                  │ HTTP/REST
┌─────────────────▼───────────────────────┐
│         API Layer (Existing)            │
│  - FastAPI REST endpoints                │
│  - Thin HTTP wrappers                    │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│         Core Layer (Existing)           │
│  - All business logic                   │
│  - Reusable by API, CLI, and UI         │
└─────────────────────────────────────────┘
```

## Step-by-Step Implementation Plan

### Phase 1: Enable CORS and API Access

1. **Enable CORS in configuration:**
   ```bash
   # In .env or environment
   CORS_ENABLED=true
   CORS_ORIGINS=["http://localhost:3000", "http://localhost:5173"]  # Adjust for your UI port
   ```

2. **Update `src/main.py`** (already supports CORS, just needs to be enabled)

3. **Configure API authentication:**
   - Decide on authentication method:
     - **Option A:** API Key (current system)
     - **Option B:** JWT tokens (recommended for UI)
     - **Option C:** Session-based auth

### Phase 2: Choose UI Technology Stack

**Recommended Options:**

1. **React + TypeScript** (Recommended) ⭐
   - Framework: **Vite** (recommended for admin UIs) or Next.js
   - UI Library: **shadcn/ui** (recommended) or Material-UI, Ant Design
   - State: **React Query** (for API state) + Zustand (for global state)
   - HTTP Client: Axios or fetch
   - **See [UI Tech Stack Recommendation](./ui-tech-stack-recommendation.md) for detailed comparison**

2. **Vue 3 + TypeScript**
   - Framework: Nuxt.js or Vite
   - UI Library: Vuetify or PrimeVue
   - State: Pinia
   - HTTP Client: Axios

3. **SvelteKit + TypeScript**
   - Modern, lightweight
   - Built-in state management
   - HTTP Client: fetch API

### Phase 3: Create UI Project Structure

```
schema-fusion-ui/
├── src/
│   ├── api/              # API client layer
│   │   ├── client.ts     # Axios/fetch setup
│   │   ├── queries.ts    # Query endpoints
│   │   ├── discovery.ts  # Discovery endpoints
│   │   ├── fusion.ts     # Fusion endpoints
│   │   ├── connectors.ts # Connector endpoints
│   │   └── ...
│   ├── components/       # React/Vue components
│   │   ├── QueryEditor/
│   │   ├── DataBrowser/
│   │   ├── ConnectorManager/
│   │   ├── FusionViewBuilder/
│   │   └── ...
│   ├── pages/            # Page components
│   │   ├── Dashboard/
│   │   ├── Query/
│   │   ├── Discovery/
│   │   ├── Connectors/
│   │   └── ...
│   ├── hooks/            # Custom hooks (React) or composables (Vue)
│   ├── store/            # State management
│   └── types/            # TypeScript types (from API models)
└── package.json
```

### Phase 4: Generate TypeScript Types from API

**Option A: Use OpenAPI Generator**
```bash
# Generate types from FastAPI OpenAPI schema
npx @openapitools/openapi-generator-cli generate \
  -i http://localhost:8000/openapi.json \
  -g typescript-axios \
  -o src/api/generated
```

**Option B: Manual Type Definitions**
Create TypeScript interfaces matching your Pydantic models:
```typescript
// src/types/api.ts
export interface QueryRequest {
  query: string;
  catalog?: string;
  schema?: string;
  max_rows?: number;
}

export interface QueryResponse {
  query: string;
  columns: string[] | null;
  rows: any[][] | null;
  row_count: number;
  execution_time_ms: number;
  error: string | null;
}
```

### Phase 5: Implement Core UI Features

#### 5.1 Query Interface
- SQL query editor (Monaco Editor or CodeMirror)
- Query execution with loading states
- Results table with pagination
- Query history
- Export results (CSV, JSON)

#### 5.2 Data Discovery Browser
- Tree view of catalogs → schemas → tables
- Table metadata viewer
- Column information display
- Quick query generation

#### 5.3 Connector Management
- List all connectors with status
- Enable/disable connectors
- Configure connector properties
- Visual feedback for restart requirements

#### 5.4 Fusion View Builder
- Visual schema matching interface
- Drag-and-drop column mapping
- Fusion view creation wizard
- View management (list, edit, delete)

#### 5.5 Star Schema Builder
- Visual fact table and dimension designer
- Measure and attribute configuration
- OLAP query builder

### Phase 6: Add Authentication UI

**If using API Key:**
- Login page with API key input
- Store key in localStorage (or secure cookie)
- Add to all API requests

**If implementing JWT (Recommended):**
1. Add login endpoint to API:
   ```python
   @router.post("/auth/login")
   async def login(credentials: LoginRequest):
       # Validate credentials
       # Return JWT token
   ```

2. Store token securely
3. Add token to Authorization header
4. Implement token refresh

### Phase 7: Real-time Features (Optional)

**WebSocket Support:**
- Query execution progress
- Real-time cache statistics
- System health monitoring

**Implementation:**
```python
# src/api/websocket.py
from fastapi import WebSocket

@router.websocket("/ws/query/{query_id}")
async def websocket_query(websocket: WebSocket, query_id: str):
    await websocket.accept()
    # Stream query progress
```

### Phase 8: Docker Integration

**Add UI to docker-compose.yml:**
```yaml
ui:
  build:
    context: ./schema-fusion-ui
    dockerfile: Dockerfile
  ports:
    - "3000:3000"
  environment:
    - REACT_APP_API_URL=http://api:8000
  depends_on:
    - api
```

## API Endpoints Summary

All endpoints are already available and UI-ready:

### Discovery
- `GET /fusion/catalogs` - List catalogs
- `GET /fusion/catalogs/{catalog}/schemas` - List schemas
- `GET /fusion/catalogs/{catalog}/schemas/{schema}/tables` - List tables
- `GET /fusion/catalogs/{catalog}/schemas/{schema}/tables/{table}` - Table info

### Query Execution
- `POST /fusion/query` - Execute SQL query

### Connectors
- `GET /connectors` - List connectors
- `GET /connectors/{name}` - Get connector config
- `POST /connectors/{name}/enable` - Enable connector
- `POST /connectors/{name}/disable` - Disable connector
- `PUT /connectors/{name}` - Update connector

### Fusion Views
- `POST /fusion/create-view` - Create fusion view
- `GET /fusion/views` - List views
- `DELETE /fusion/views/{name}` - Delete view
- `PUT /fusion/views/{name}` - Update view
- `GET /fusion/global-schemas` - List persisted views

### Matching
- `POST /fusion/match` - Match schemas
- `POST /fusion/match/batch` - Batch matching

### Star Schema
- `POST /star-schema/create` - Create star schema
- `GET /star-schema/list` - List star schemas
- `GET /star-schema/{name}` - Get star schema
- `POST /star-schema/query` - Query star schema
- `DELETE /star-schema/{name}` - Delete star schema

### Cache
- `DELETE /fusion/cache` - Clear cache
- `GET /fusion/cache/stats` - Cache statistics
- `DELETE /fusion/cache/invalidate` - Invalidate by pattern

## Additional Considerations

### 1. Error Handling
- API already returns consistent error formats
- UI should handle:
  - Network errors
  - Validation errors
  - Timeout errors
  - Authentication errors

### 2. Loading States
- Query execution can take time
- Show progress indicators
- Implement request cancellation

### 3. Data Visualization
- Consider integrating:
  - Chart.js or Recharts for query results
  - D3.js for complex visualizations
  - Cube.js UI (already integrated) for OLAP

### 4. Responsive Design
- Mobile-friendly interface
- Tablet optimization
- Desktop-first with mobile support

### 5. Accessibility
- WCAG 2.1 compliance
- Keyboard navigation
- Screen reader support

## Quick Start Example (React + TypeScript)

```typescript
// src/api/client.ts
import axios from 'axios';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add API key from localStorage
apiClient.interceptors.request.use((config) => {
  const apiKey = localStorage.getItem('api_key');
  if (apiKey) {
    config.headers['X-API-Key'] = apiKey;
  }
  return config;
});

export default apiClient;
```

```typescript
// src/api/queries.ts
import apiClient from './client';
import type { QueryRequest, QueryResponse } from '../types';

export const executeQuery = async (request: QueryRequest): Promise<QueryResponse> => {
  const response = await apiClient.post<QueryResponse>('/fusion/query', request);
  return response.data;
};
```

```tsx
// src/components/QueryEditor.tsx
import { useState } from 'react';
import { executeQuery } from '../api/queries';

export function QueryEditor() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const handleExecute = async () => {
    setLoading(true);
    try {
      const response = await executeQuery({ query, max_rows: 1000 });
      setResults(response);
    } catch (error) {
      console.error('Query failed:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <textarea value={query} onChange={(e) => setQuery(e.target.value)} />
      <button onClick={handleExecute} disabled={loading}>
        {loading ? 'Executing...' : 'Execute'}
      </button>
      {results && <ResultsTable data={results} />}
    </div>
  );
}
```

## Next Steps

1. ✅ **Enable CORS** - Set `CORS_ENABLED=true`
2. ✅ **Choose UI framework** - React/Vue/Svelte
3. ✅ **Set up project** - Initialize with Vite/Next.js
4. ✅ **Generate types** - From OpenAPI schema
5. ✅ **Build API client** - Axios/fetch wrapper
6. ✅ **Implement core features** - Query, Discovery, Connectors
7. ✅ **Add authentication** - API key or JWT
8. ✅ **Deploy** - Add to docker-compose

## Benefits of Current Architecture

✅ **No code changes needed in core** - All business logic is already reusable
✅ **API is UI-ready** - RESTful, consistent, well-documented
✅ **Type safety** - Generate TypeScript types from Pydantic models
✅ **Scalable** - UI can be separate service or integrated
✅ **Maintainable** - Changes in core automatically available to UI

The refactoring we did makes adding a UI straightforward - just build the frontend and call the existing API!
