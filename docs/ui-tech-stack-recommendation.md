# UI Technology Stack Recommendation

## Recommendation: **Vite + React + TypeScript + Tailwind + shadcn/ui**

For SchemaFusion Engine's admin/management UI, **Vite is the better choice** over Next.js.

## Vite vs Next.js Comparison

### Why Vite is Better for This Project

#### ✅ **1. Simpler Architecture**
- **Vite**: Single-page application (SPA) - perfect for admin dashboards
- **Next.js**: Full-stack framework with SSR/SSG - overkill for internal tools
- **Your use case**: Admin UI that talks to existing FastAPI backend
- **Result**: Vite = simpler, faster development

#### ✅ **2. Faster Development Experience**
- **Vite**: Instant HMR (Hot Module Replacement), lightning-fast dev server
- **Next.js**: Good HMR but more complex build system
- **Your benefit**: Faster iteration when building query editor, data browser, etc.

#### ✅ **3. No SSR Complexity**
- **Vite**: Pure client-side rendering (perfect for admin UIs)
- **Next.js**: SSR/SSG adds complexity you don't need
- **Your use case**: All data comes from API, no SEO needed
- **Result**: Simpler deployment, no server-side concerns

#### ✅ **4. Better for API-Heavy Applications**
- **Vite**: Designed for SPAs that consume APIs
- **Next.js**: Better for content-heavy sites with server-side rendering
- **Your architecture**: FastAPI backend + React frontend (perfect Vite use case)

#### ✅ **5. Smaller Bundle Size**
- **Vite**: Only bundles what you need
- **Next.js**: Includes Next.js runtime (~50KB+)
- **Your benefit**: Faster load times for users

#### ✅ **6. Easier Docker Integration**
- **Vite**: Build static files, serve with nginx
- **Next.js**: Can run standalone or need Node.js server
- **Your setup**: Simpler deployment in docker-compose

### When Next.js Would Be Better

❌ **Not your case:**
- Public-facing website needing SEO
- Content-heavy marketing site
- Server-side rendering requirements
- Blog/documentation site

## Recommended Stack: Vite + React + TypeScript + Tailwind + shadcn/ui

### Why This Stack is Perfect

#### ✅ **Vite** - Build Tool
```bash
npm create vite@latest schema-fusion-ui -- --template react-ts
```
- Fastest dev experience
- Optimized production builds
- Great TypeScript support
- Plugin ecosystem

#### ✅ **React 18** - UI Framework
- Most popular, largest ecosystem
- Excellent TypeScript support
- Hooks for state management
- Great component libraries

#### ✅ **TypeScript** - Type Safety
- Generate types from FastAPI OpenAPI schema
- Catch errors at compile time
- Better IDE autocomplete
- Safer refactoring

#### ✅ **Tailwind CSS** - Styling
- Utility-first CSS
- Rapid UI development
- Consistent design system
- Small production bundle

#### ✅ **shadcn/ui** - Component Library
- Built on Radix UI (accessible)
- Tailwind-based (matches your choice)
- Copy-paste components (not a dependency)
- Fully customizable
- Beautiful default styles

### shadcn/ui Benefits

1. **Not a dependency** - Copy components into your project
2. **Fully customizable** - Own the code, modify as needed
3. **Accessible** - Built on Radix UI primitives
4. **Tailwind-native** - Perfect match with your styling choice
5. **TypeScript** - Full type safety
6. **Modern** - Uses latest React patterns

### Example shadcn/ui Components You'll Need

```bash
npx shadcn-ui@latest init
npx shadcn-ui@latest add button
npx shadcn-ui@latest add table
npx shadcn-ui@latest add dialog
npx shadcn-ui@latest add form
npx shadcn-ui@latest add input
npx shadcn-ui@latest add select
npx shadcn-ui@latest add card
npx shadcn-ui@latest add tabs
npx shadcn-ui@latest add toast
npx shadcn-ui@latest add dropdown-menu
```

## Project Structure

```
schema-fusion-ui/
├── index.html
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tailwind.config.js
├── components.json          # shadcn config
├── public/
└── src/
    ├── main.tsx
    ├── App.tsx
    ├── api/                 # API client
    │   ├── client.ts
    │   ├── queries.ts
    │   ├── discovery.ts
    │   ├── connectors.ts
    │   └── fusion.ts
    ├── components/
    │   ├── ui/              # shadcn components
    │   │   ├── button.tsx
    │   │   ├── table.tsx
    │   │   └── ...
    │   ├── QueryEditor/
    │   │   ├── QueryEditor.tsx
    │   │   ├── ResultsTable.tsx
    │   │   └── QueryHistory.tsx
    │   ├── DataBrowser/
    │   │   ├── CatalogTree.tsx
    │   │   ├── TableView.tsx
    │   │   └── ColumnInfo.tsx
    │   ├── ConnectorManager/
    │   │   ├── ConnectorList.tsx
    │   │   ├── ConnectorConfig.tsx
    │   │   └── EnableDialog.tsx
    │   └── FusionBuilder/
    │       ├── SchemaMatcher.tsx
    │       ├── ViewBuilder.tsx
    │       └── ViewList.tsx
    ├── pages/
    │   ├── Dashboard.tsx
    │   ├── Query.tsx
    │   ├── Discovery.tsx
    │   ├── Connectors.tsx
    │   └── Fusion.tsx
    ├── hooks/
    │   ├── useQuery.ts
    │   ├── useConnectors.ts
    │   └── useDiscovery.ts
    ├── store/               # Zustand or React Query
    │   └── authStore.ts
    ├── lib/
    │   ├── utils.ts
    │   └── cn.ts            # Tailwind class merger
    └── types/
        └── api.ts           # Generated from OpenAPI
```

## Quick Start Commands

```bash
# 1. Create Vite project
npm create vite@latest schema-fusion-ui -- --template react-ts
cd schema-fusion-ui

# 2. Install dependencies
npm install

# 3. Install Tailwind
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p

# 4. Install shadcn/ui
npm install class-variance-authority clsx tailwind-merge
npx shadcn-ui@latest init

# 5. Install additional dependencies
npm install axios react-query @tanstack/react-query
npm install react-router-dom
npm install @monaco-editor/react  # For SQL editor
npm install lucide-react          # Icons (shadcn uses these)

# 6. Install dev dependencies
npm install -D @types/node
```

## Vite Configuration

```typescript
// vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
```

## Tailwind Configuration

```javascript
// tailwind.config.js
/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      // shadcn/ui theme customization
    },
  },
  plugins: [require("tailwindcss-animate")],
}
```

## State Management Recommendation

### Option 1: React Query (Recommended)
```bash
npm install @tanstack/react-query
```

**Why:**
- Perfect for API-heavy apps
- Built-in caching, refetching, loading states
- DevTools for debugging
- Works great with TypeScript

**Example:**
```typescript
import { useQuery } from '@tanstack/react-query'
import { listConnectors } from '@/api/connectors'

export function useConnectors() {
  return useQuery({
    queryKey: ['connectors'],
    queryFn: listConnectors,
  })
}
```

### Option 2: Zustand (For Global State)
```bash
npm install zustand
```

**Why:**
- Simple, lightweight
- Great TypeScript support
- Perfect for auth state, UI state

**Example:**
```typescript
import { create } from 'zustand'

interface AuthStore {
  apiKey: string | null
  setApiKey: (key: string) => void
  clearAuth: () => void
}

export const useAuthStore = create<AuthStore>((set) => ({
  apiKey: localStorage.getItem('api_key'),
  setApiKey: (key) => {
    localStorage.setItem('api_key', key)
    set({ apiKey: key })
  },
  clearAuth: () => {
    localStorage.removeItem('api_key')
    set({ apiKey: null })
  },
}))
```

## Routing Recommendation

```bash
npm install react-router-dom
```

```typescript
// src/App.tsx
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import Dashboard from './pages/Dashboard'
import Query from './pages/Query'
import Discovery from './pages/Discovery'
import Connectors from './pages/Connectors'
import Fusion from './pages/Fusion'

const queryClient = new QueryClient()

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/query" element={<Query />} />
          <Route path="/discovery" element={<Discovery />} />
          <Route path="/connectors" element={<Connectors />} />
          <Route path="/fusion" element={<Fusion />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
```

## Docker Integration

```dockerfile
# Dockerfile
FROM node:20-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

```yaml
# docker-compose.yml addition
ui:
  build:
    context: ./schema-fusion-ui
    dockerfile: Dockerfile
  ports:
    - "3000:80"
  environment:
    - VITE_API_URL=http://api:8000
  depends_on:
    - api
```

## Final Recommendation

✅ **Use Vite** - Perfect for your admin UI use case
✅ **React + TypeScript** - Industry standard, great ecosystem
✅ **Tailwind CSS** - Rapid development, consistent design
✅ **shadcn/ui** - Beautiful, accessible, customizable components
✅ **React Query** - Perfect for API state management
✅ **React Router** - Simple client-side routing

This stack gives you:
- ⚡ Fastest development experience
- 🎨 Beautiful, consistent UI
- 🔒 Type safety throughout
- 📦 Small bundle size
- 🚀 Easy deployment
- 🛠️ Great developer experience

## Next Steps

1. Create Vite project: `npm create vite@latest schema-fusion-ui -- --template react-ts`
2. Set up Tailwind + shadcn/ui
3. Generate TypeScript types from FastAPI OpenAPI schema
4. Build API client layer
5. Start with Query Editor component
6. Add other features incrementally
