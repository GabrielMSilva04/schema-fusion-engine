# SchemaFusion UI

Modern web UI for SchemaFusion Engine built with Vite, React, TypeScript, Tailwind CSS, and shadcn/ui.

## Tech Stack

- **Vite** - Fast build tool and dev server
- **React 18** - UI framework
- **TypeScript** - Type safety
- **Tailwind CSS v4** - Utility-first CSS
- **shadcn/ui** - Beautiful, accessible components
- **React Query** - Server state management
- **React Router** - Client-side routing
- **Axios** - HTTP client

## Getting Started

### Local Development (Without Docker)

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

The UI will be available at http://localhost:5173

### Docker Development Mode (Hot Reload)

Set `UI_MODE=dev` in your `.env` file:

```env
UI_MODE=dev
UI_PORT=3000
```

Then start the UI service:

```bash
docker compose up ui
```

The UI will be available at http://localhost:3000 with **hot reload** enabled. Changes to source files will automatically refresh in the browser.

### Docker Production Mode

Set `UI_MODE=prod` (or leave unset) in your `.env` file:

```env
UI_MODE=prod
UI_PORT=3000
```

Then build and start:

```bash
docker compose up ui --build
```

The UI will be available at http://localhost:3000 with an optimized production build.

## Environment Variables

Copy `.env.example` to `.env` and configure:

```env
# For local development (npm run dev)
VITE_API_URL=http://localhost:8000

# For Docker development
UI_MODE=dev
UI_PORT=3000
```

## Project Structure

```
schema-fusion-ui/
├── src/
│   ├── api/              # API client and queries
│   │   ├── client.ts     # Axios instance with interceptors
│   │   └── queries.ts    # React Query hooks
│   ├── components/       # React components
│   │   └── ui/          # shadcn/ui components
│   ├── hooks/           # Custom React hooks
│   ├── lib/             # Utilities
│   │   └── utils.ts     # Tailwind class merger
│   ├── pages/           # Page components
│   ├── App.tsx          # Main app component
│   ├── main.tsx         # Entry point
│   └── index.css        # Global styles
├── components.json      # shadcn/ui configuration
├── vite.config.ts      # Vite configuration
└── tsconfig.json       # TypeScript configuration
```

## Available Scripts

- `npm run dev` - Start development server (local)
- `npm run build` - Build for production
- `npm run preview` - Preview production build

## Docker Modes

### Development Mode (`UI_MODE=dev`)

- Runs Vite dev server inside container
- Source code mounted as volumes for hot reload
- Container listens on port 5173 internally
- External port configurable via `UI_PORT` (default: 3000)
- Fast refresh on file changes
- No build step required

### Production Mode (`UI_MODE=prod`)

- Builds optimized production bundle
- Serves static files via nginx
- Container listens on port 5173 internally (same as dev mode)
- External port configurable via `UI_PORT` (default: 3000)
- Smaller image size
- Better performance

## Adding shadcn/ui Components

```bash
npx shadcn@latest add button
npx shadcn@latest add table
npx shadcn@latest add dialog
# ... etc
```

## API Integration

The UI uses React Query for API state management. Example:

```tsx
import { useCatalogs } from '@/api/queries'

function CatalogList() {
  const { data, isLoading, error } = useCatalogs()

  if (isLoading) return <div>Loading...</div>
  if (error) return <div>Error: {error.message}</div>

  return (
    <ul>
      {data?.catalogs.map(catalog => (
        <li key={catalog}>{catalog}</li>
      ))}
    </ul>
  )
}
```

## Development

### Path Aliases

Use `@/` prefix for imports from `src/`:

```tsx
import { cn } from '@/lib/utils'
import { useCatalogs } from '@/api/queries'
```

### API Client

The API client automatically:
- Adds `X-API-Key` header from localStorage
- Handles 401 errors (redirects to login)
- Uses `/api` prefix (proxied to backend in local dev)

### Hot Reload in Docker

When running in dev mode (`UI_MODE=dev`), changes to files in:
- `src/`
- `public/`
- `index.html`
- `vite.config.ts`
- `tsconfig.json`

Will automatically trigger a reload in the browser without rebuilding the container.

## License

Same as SchemaFusion Engine
