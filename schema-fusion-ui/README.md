# SchemaFusion UI

Modern web interface for SchemaFusion Engine - a unified data integration and federation platform.

## Tech Stack

- **Vite** - Fast build tool and dev server
- **React 18** - UI library with hooks
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first styling
- **React Router** - Client-side routing
- **React Query** - Server state management
- **Axios** - HTTP client
- **Lucide React** - Icon library

## Project Structure

```
schema-fusion-ui/
├── public/              # Static assets (logos, favicons)
├── src/
│   ├── api/            # API client and React Query hooks
│   │   ├── client.ts   # Axios instance
│   │   └── queries.ts  # React Query hooks
│   ├── components/     # Reusable components
│   │   └── layout/     # Layout components
│   │       ├── Layout.tsx   # Main layout wrapper
│   │       └── Sidebar.tsx  # Navigation sidebar
│   ├── pages/          # Page components (routes)
│   │   ├── Dashboard.tsx      # Home dashboard
│   │   ├── QueryEditor.tsx    # SQL query execution
│   │   ├── Discovery.tsx      # Browse data sources
│   │   ├── Connectors.tsx     # Manage connectors
│   │   ├── FusionViews.tsx    # Federated views
│   │   ├── SchemaMatching.tsx # Schema alignment
│   │   ├── StarSchema.tsx     # OLAP star schemas
│   │   └── Settings.tsx       # App configuration
│   ├── App.tsx         # Root component with routes
│   ├── main.tsx        # App entry point
│   └── index.css       # Global styles
├── Dockerfile          # Multi-stage Docker build
├── nginx.conf          # Production nginx config
└── package.json        # Dependencies
```

## Features

### 1. Dashboard
- System overview and metrics
- Active connectors count
- Fusion views count
- Query statistics
- Recent activity feed

### 2. Query Editor
- SQL query execution across data sources
- Syntax highlighting (to be implemented)
- Query history (to be implemented)
- Results table display
- Export functionality (to be implemented)

### 3. Data Discovery
- Browse catalogs (data sources)
- Explore schemas and tables
- View table metadata and columns
- Preview table data (to be implemented)

### 4. Connectors
- List all data source connectors
- Enable/disable connectors
- Configure connector settings
- Monitor connector status

### 5. Fusion Views
- Create federated views
- Combine data from multiple sources
- Edit existing views
- Query fusion views
- Delete views

### 6. Schema Matching
- Compare schemas between data sources
- Automatic column matching
- Manual mapping adjustments (to be implemented)
- Match confidence scores (to be implemented)

### 7. Star Schemas
- Create OLAP star schemas
- Define fact tables and dimensions
- Query star schemas for analytics
- Manage existing star schemas

### 8. Settings
- Configure API endpoint
- Set API key
- Query execution preferences
- System information

## Development

### Prerequisites

- Node.js 20+
- npm or yarn

### Local Setup

1. **Install dependencies:**
   ```bash
   npm install
   ```

2. **Set environment variables (optional):**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

3. **Start dev server:**
   ```bash
   npm run dev
   ```

   The UI will be available at `http://localhost:5173`

4. **Build for production:**
   ```bash
   npm run build
   ```

### Environment Variables

- `VITE_API_URL` - Backend API URL (default: `http://localhost:8000`)
- `VITE_API_KEY` - API key for authentication

## Docker

### Development Mode

```bash
docker compose up ui
```

Runs Vite dev server with hot reload on port 5173.

### Production Mode

```bash
docker compose up --build ui
```

Builds optimized static files and serves them with Nginx on port 5173.

## API Integration

The UI communicates with the SchemaFusion Engine API at `http://localhost:8000`.

### Available Endpoints

- **Discovery**: `/fusion/catalogs`, `/fusion/catalogs/{catalog}/schemas`, etc.
- **Query**: `/fusion/query`
- **Connectors**: `/connectors`, `/connectors/{name}`
- **Fusion Views**: `/fusion/create-view`, `/fusion/views`
- **Matching**: `/fusion/match`
- **Star Schema**: `/star-schema/create`, `/star-schema/list`
- **Cache**: `/cache/stats`, `/cache/clear`

## Current Status

✅ **Completed:**
- Project setup with Vite + React + TypeScript
- Tailwind CSS configuration
- React Router navigation
- Sidebar layout with all pages
- Skeleton UI for all features
- Docker integration (dev and prod)
- Logo and branding

🚧 **In Progress:**
- API integration with React Query
- Form validation
- Error handling
- Loading states

📋 **Planned:**
- Syntax highlighting for SQL editor
- Real-time query execution updates
- WebSocket support
- Data visualization charts
- Export functionality (CSV, JSON)
- Dark/light theme toggle
- User authentication UI
- Advanced filtering and search

## Contributing

This is part of the SchemaFusion Engine project. See the main README for contribution guidelines.

## License

See the main project LICENSE file.
