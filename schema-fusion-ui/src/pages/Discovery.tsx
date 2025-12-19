import { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Database, Table2, Loader2, AlertCircle, ChevronRight, Search } from 'lucide-react'
import { fetchCatalogs, fetchSchemas, fetchTables, fetchTableInfo } from '@/api/discovery'

export function Discovery() {
  const [selectedCatalog, setSelectedCatalog] = useState<string | null>(null)
  const [selectedSchema, setSelectedSchema] = useState<string | null>(null)
  const [selectedTable, setSelectedTable] = useState<string | null>(null)
  const [catalogSearch, setCatalogSearch] = useState('')
  const [schemaSearch, setSchemaSearch] = useState('')
  const [tableSearch, setTableSearch] = useState('')

  // Fetch catalogs
  const {
    data: catalogsData,
    isLoading: catalogsLoading,
    error: catalogsError,
  } = useQuery({
    queryKey: ['catalogs'],
    queryFn: fetchCatalogs,
  })

  // Fetch schemas for selected catalog
  const {
    data: schemasData,
    isLoading: schemasLoading,
    error: schemasError,
  } = useQuery({
    queryKey: ['schemas', selectedCatalog],
    queryFn: () => fetchSchemas(selectedCatalog!),
    enabled: !!selectedCatalog,
  })

  // Fetch tables for selected schema
  const {
    data: tablesData,
    isLoading: tablesLoading,
    error: tablesError,
  } = useQuery({
    queryKey: ['tables', selectedCatalog, selectedSchema],
    queryFn: () => fetchTables(selectedCatalog!, selectedSchema!),
    enabled: !!selectedCatalog && !!selectedSchema,
  })

  // Fetch table details
  const {
    data: tableInfo,
    isLoading: tableInfoLoading,
    error: tableInfoError,
  } = useQuery({
    queryKey: ['table-info', selectedCatalog, selectedSchema, selectedTable],
    queryFn: () => fetchTableInfo(selectedCatalog!, selectedSchema!, selectedTable!),
    enabled: !!selectedCatalog && !!selectedSchema && !!selectedTable,
  })

  const handleCatalogSelect = (catalog: string) => {
    setSelectedCatalog(catalog)
    setSelectedSchema(null)
    setSelectedTable(null)
  }

  const handleSchemaSelect = (schema: string) => {
    setSelectedSchema(schema)
    setSelectedTable(null)
  }

  const handleTableSelect = (table: string) => {
    setSelectedTable(table)
  }

  // Filter catalogs based on search
  const filteredCatalogs = useMemo(() => {
    if (!catalogsData?.catalogs || !Array.isArray(catalogsData.catalogs)) return []
    return catalogsData.catalogs.filter((catalog) =>
      catalog.toLowerCase().includes(catalogSearch.toLowerCase())
    )
  }, [catalogsData, catalogSearch])

  // Filter schemas based on search
  const filteredSchemas = useMemo(() => {
    if (!schemasData?.schemas || !Array.isArray(schemasData.schemas)) return []
    return schemasData.schemas.filter((schema) =>
      schema.toLowerCase().includes(schemaSearch.toLowerCase())
    )
  }, [schemasData, schemaSearch])

  // Filter tables based on search
  const filteredTables = useMemo(() => {
    if (!tablesData?.tables || !Array.isArray(tablesData.tables)) return []
    return tablesData.tables.filter((table) =>
      table.name.toLowerCase().includes(tableSearch.toLowerCase())
    )
  }, [tablesData, tableSearch])

  return (
    <div className="container mx-auto p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Data Sources</h1>
        <p className="text-muted-foreground">
          Browse catalogs, schemas, and tables across all connected data sources
        </p>
      </div>

      <div className="grid grid-cols-4 gap-4">
        {/* Catalogs Panel */}
        <div className="rounded-lg border border-white/10 bg-black/30 p-4">
          <div className="mb-4 flex items-center gap-2">
            <Database className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Catalogs</h2>
          </div>

          {/* Search Input */}
          <div className="relative mb-3">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              placeholder="Search catalogs..."
              value={catalogSearch}
              onChange={(e) => setCatalogSearch(e.target.value)}
              className="w-full rounded-md border border-white/20 bg-black/30 py-2 pl-9 pr-3 text-sm text-white placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
            />
          </div>

          {catalogsLoading && (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          )}

          {catalogsError && (
            <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              <AlertCircle className="h-4 w-4" />
              <span>Failed to load catalogs</span>
            </div>
          )}

          {catalogsData && (
            <div className="space-y-1">
              {filteredCatalogs.length === 0 && (
                <p className="py-4 text-center text-sm text-muted-foreground">
                  No catalogs found
                </p>
              )}
              {filteredCatalogs.map((catalog) => (
                <button
                  key={catalog}
                  onClick={() => handleCatalogSelect(catalog)}
                  className={`w-full rounded-md px-3 py-2 text-left text-sm transition-colors ${
                    selectedCatalog === catalog
                      ? 'bg-primary text-primary-foreground'
                      : 'hover:bg-white/5'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span>{catalog}</span>
                    {selectedCatalog === catalog && (
                      <ChevronRight className="h-4 w-4" />
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Schemas Panel */}
        <div className="rounded-lg border border-white/10 bg-black/30 p-4">
          <div className="mb-4 flex items-center gap-2">
            <Database className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Schemas</h2>
          </div>

          {selectedCatalog && (
            <div className="relative mb-3">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                type="text"
                placeholder="Search schemas..."
                value={schemaSearch}
                onChange={(e) => setSchemaSearch(e.target.value)}
                className="w-full rounded-md border border-white/20 bg-black/30 py-2 pl-9 pr-3 text-sm text-white placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>
          )}

          {!selectedCatalog && (
            <p className="text-sm text-muted-foreground">
              Select a catalog to view schemas
            </p>
          )}

          {schemasLoading && (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          )}

          {schemasError && (
            <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              <AlertCircle className="h-4 w-4" />
              <span>Failed to load schemas</span>
            </div>
          )}

          {schemasData && (
            <div className="space-y-1">
              {filteredSchemas.length === 0 && (
                <p className="py-4 text-center text-sm text-muted-foreground">
                  No schemas found
                </p>
              )}
              {filteredSchemas.map((schema) => (
                <button
                  key={schema}
                  onClick={() => handleSchemaSelect(schema)}
                  className={`w-full rounded-md px-3 py-2 text-left text-sm transition-colors ${
                    selectedSchema === schema
                      ? 'bg-primary text-primary-foreground'
                      : 'hover:bg-white/5'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span>{schema}</span>
                    {selectedSchema === schema && (
                      <ChevronRight className="h-4 w-4" />
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Tables Panel */}
        <div className="rounded-lg border border-white/10 bg-black/30 p-4">
          <div className="mb-4 flex items-center gap-2">
            <Table2 className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Tables</h2>
          </div>

          {selectedSchema && (
            <div className="relative mb-3">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                type="text"
                placeholder="Search tables..."
                value={tableSearch}
                onChange={(e) => setTableSearch(e.target.value)}
                className="w-full rounded-md border border-white/20 bg-black/30 py-2 pl-9 pr-3 text-sm text-white placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>
          )}

          {!selectedSchema && (
            <p className="text-sm text-muted-foreground">
              Select a schema to view tables
            </p>
          )}

          {tablesLoading && (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          )}

          {tablesError && (
            <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              <AlertCircle className="h-4 w-4" />
              <span>Failed to load tables</span>
            </div>
          )}

          {tablesData && (
            <div className="space-y-1">
              {filteredTables.length === 0 && (
                <p className="py-4 text-center text-sm text-muted-foreground">
                  No tables found
                </p>
              )}
              {filteredTables.map((table) => (
                <button
                  key={table.name}
                  onClick={() => handleTableSelect(table.name)}
                  className={`w-full rounded-md px-3 py-2 text-left text-sm transition-colors ${
                    selectedTable === table.name
                      ? 'bg-primary text-primary-foreground'
                      : 'hover:bg-white/5'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span>{table.name}</span>
                    {selectedTable === table.name && (
                      <ChevronRight className="h-4 w-4" />
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Table Details Panel */}
        <div className="rounded-lg border border-white/10 bg-black/30 p-4">
          <div className="mb-4 flex items-center gap-2">
            <Table2 className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Details</h2>
          </div>

          {!selectedTable && (
            <p className="text-sm text-muted-foreground">
              Select a table to view details
            </p>
          )}

          {tableInfoLoading && (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          )}

          {tableInfoError && (
            <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              <AlertCircle className="h-4 w-4" />
              <span>Failed to load table details</span>
            </div>
          )}

          {tableInfo && (
            <div className="space-y-4">
              <div>
                <h3 className="mb-2 text-sm font-semibold">Table Info</h3>
                <div className="space-y-1 text-xs text-muted-foreground">
                  <div>
                    <span className="font-medium">Catalog:</span> {tableInfo.catalog}
                  </div>
                  <div>
                    <span className="font-medium">Schema:</span> {tableInfo.schema}
                  </div>
                  <div>
                    <span className="font-medium">Table:</span> {tableInfo.table}
                  </div>
                  <div>
                    <span className="font-medium">Type:</span> {tableInfo.type}
                  </div>
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-sm font-semibold">
                  Columns ({tableInfo.columns.length})
                </h3>
                <div className="max-h-96 space-y-2 overflow-y-auto">
                  {tableInfo.columns.map((column) => (
                    <div
                      key={column.name}
                      className="rounded-md border border-white/10 bg-black/20 p-2"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium">{column.name}</span>
                        <span className="text-xs text-muted-foreground">
                          {column.type}
                        </span>
                      </div>
                      {column.comment && (
                        <p className="mt-1 text-xs text-muted-foreground">
                          {column.comment}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
