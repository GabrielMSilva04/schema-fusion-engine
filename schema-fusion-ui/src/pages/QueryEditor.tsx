import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { isAxiosError } from 'axios'
import { autocompletion, type Completion, type CompletionContext } from '@codemirror/autocomplete'
import { sql } from '@codemirror/lang-sql'
import CodeMirror from '@uiw/react-codemirror'
import {
  ArrowDownUp,
  Download,
  Eraser,
  History,
  Play,
  RefreshCcw,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useTheme } from '@/components/theme-provider'
import { useCatalogs, useExecuteQuery, useSchemasList, useTablesList } from '@/api/queries'
import type { ApiError, QueryRequest, QueryResponse } from '@/types/api'

const DEFAULT_QUERY = 'SELECT 1'
const HISTORY_STORAGE_KEY = 'sf_query_history'
const HISTORY_LIMIT = 8
const SQL_KEYWORDS = [
  'SELECT',
  'FROM',
  'WHERE',
  'JOIN',
  'INNER',
  'LEFT',
  'RIGHT',
  'FULL',
  'OUTER',
  'ON',
  'GROUP',
  'BY',
  'HAVING',
  'ORDER',
  'LIMIT',
  'OFFSET',
  'AS',
  'AND',
  'OR',
  'NOT',
  'COUNT',
  'SUM',
  'AVG',
  'MIN',
  'MAX',
  'DISTINCT',
]

const KEYWORD_COMPLETIONS: Completion[] = SQL_KEYWORDS.map((keyword) => ({
  label: keyword,
  type: 'keyword',
  apply: keyword,
}))

const IDENTIFIER_PATTERN = /^[A-Za-z_][A-Za-z0-9_]*$/

const formatIdentifier = (value: string) =>
  IDENTIFIER_PATTERN.test(value) ? value : `"${value.replace(/"/g, '""')}"`

type QueryHistoryEntry = {
  id: string
  query: string
  catalog?: string | null
  schema?: string | null
  maxRows: number
  status: 'success' | 'error'
  error?: string
  rowCount?: number
  durationMs?: number | null
  createdAt: string
}

const safeParseHistory = (): QueryHistoryEntry[] => {
  if (globalThis.window === undefined) {
    return []
  }
  try {
    const stored = globalThis.localStorage?.getItem(HISTORY_STORAGE_KEY)
    return stored ? (JSON.parse(stored) as QueryHistoryEntry[]) : []
  } catch {
    return []
  }
}

const persistHistory = (entries: QueryHistoryEntry[]) => {
  if (globalThis.window === undefined) {
    return
  }
  try {
    globalThis.localStorage?.setItem(HISTORY_STORAGE_KEY, JSON.stringify(entries))
  } catch {
    /* no-op */
  }
}

const historyId = () =>
  typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`

const formatCell = (value: unknown) => {
  if (value === null || value === undefined) {
    return 'NULL'
  }
  if (typeof value === 'object') {
    return JSON.stringify(value)
  }
  return String(value)
}

const escapeCsvValue = (value: unknown) => {
  if (value === null || value === undefined) {
    return ''
  }
  const raw = typeof value === 'object' ? JSON.stringify(value) : String(value)
  return /[",\n]/.test(raw) ? `"${raw.replace(/"/g, '""')}"` : raw
}

type QueryOverrides = {
  query?: string
  catalog?: string
  schema?: string
  maxRows?: number
}

export function QueryEditor() {
  const { theme } = useTheme()
  const [searchParams, setSearchParams] = useSearchParams()
  const [query, setQuery] = useState(DEFAULT_QUERY)
  const [catalog, setCatalog] = useState('')
  const [schema, setSchema] = useState('')
  const [maxRows, setMaxRows] = useState(1000)
  const [result, setResult] = useState<QueryResponse | null>(null)
  const [history, setHistory] = useState<QueryHistoryEntry[]>([])
  const [serverError, setServerError] = useState<string | null>(null)

  const { data: catalogs, isLoading: catalogsLoading, error: catalogsError } =
    useCatalogs()
  const {
    data: schemasData,
    isLoading: schemasLoading,
    error: schemasError,
  } = useSchemasList(catalog || null)
  const {
    data: tablesData,
    isLoading: tablesLoading,
    error: tablesError,
  } = useTablesList(catalog || null, schema || null)
  const executeQuery = useExecuteQuery()
  const schemaOptions = schemasData?.schemas ?? []
  const tableOptions = tablesData?.tables ?? []
  const schemasErrorMessage =
    schemasError && schemasError instanceof Error
      ? schemasError.message
      : null
  const tablesErrorMessage =
    tablesError && tablesError instanceof Error ? tablesError.message : null

  useEffect(() => {
    setHistory(safeParseHistory())
  }, [])

  // Handle URL parameters for deep linking and table clicks
  useEffect(() => {
    const urlQuery = searchParams.get('query')
    const urlCatalog = searchParams.get('catalog')
    const urlSchema = searchParams.get('schema')
    const urlTable = searchParams.get('table')

    // If table parameter is provided, generate SELECT query
    if (urlTable && urlCatalog && urlSchema) {
      const generatedQuery = `SELECT * FROM ${urlCatalog}.${urlSchema}.${urlTable} LIMIT 100`
      setQuery(generatedQuery)
      setCatalog(urlCatalog)
      setSchema(urlSchema)
      // Clear URL parameters after applying them
      setSearchParams({})
      return
    }

    // Otherwise apply individual parameters if provided
    if (urlQuery) {
      setQuery(urlQuery)
    }
    if (urlCatalog) {
      setCatalog(urlCatalog)
    }
    if (urlSchema) {
      setSchema(urlSchema)
    }

    // Clear URL parameters after applying them
    if (urlQuery || urlCatalog || urlSchema) {
      setSearchParams({})
    }
  }, [searchParams, setSearchParams])

  const addHistoryEntry = useCallback((entry: Omit<QueryHistoryEntry, 'id'>) => {
    setHistory((prev) => {
      const next = [{ id: historyId(), ...entry }, ...prev].slice(0, HISTORY_LIMIT)
      persistHistory(next)
      return next
    })
  }, [])

  const clearHistory = () => {
    setHistory([])
    persistHistory([])
  }

  const extractErrorMessage = (error: unknown) => {
    if (isAxiosError<ApiError>(error)) {
      return (
        error.response?.data?.message ??
        // Some FastAPI errors use `detail`
        (error.response?.data as { detail?: string })?.detail ??
        error.message
      )
    }
    if (error instanceof Error) {
      return error.message
    }
    return 'Unknown error while executing query'
  }

  const runQuery = useCallback(
    async (overrides?: QueryOverrides) => {
      const nextQuery = overrides?.query ?? query
      if (!nextQuery.trim()) {
        return
      }
      const nextCatalog = overrides?.catalog ?? catalog
      const nextSchema = overrides?.schema ?? schema
      const nextMaxRows = overrides?.maxRows ?? maxRows

      const payload: QueryRequest = {
        query: nextQuery,
        max_rows: nextMaxRows,
      }

      if (nextCatalog) {
        payload.catalog = nextCatalog
      }
      if (nextSchema) {
        payload.schema = nextSchema
      }

      setServerError(null)

      const startedAt = performance.now()

      try {
        const response = await executeQuery.mutateAsync(payload)
        setResult(response)

        const duration =
          typeof response.execution_time_ms === 'number'
            ? response.execution_time_ms
            : Math.round(performance.now() - startedAt)

        addHistoryEntry({
          query: nextQuery,
          catalog: payload.catalog ?? null,
          schema: payload.schema ?? null,
          maxRows: nextMaxRows,
          rowCount: response.row_count,
          durationMs: duration,
          status: response.error ? 'error' : 'success',
          error: response.error ?? undefined,
          createdAt: new Date().toISOString(),
        })
      } catch (error) {
        const message = extractErrorMessage(error)
        setServerError(message)

        const duration = Math.round(performance.now() - startedAt)

        addHistoryEntry({
          query: nextQuery,
          catalog: payload.catalog ?? null,
          schema: payload.schema ?? null,
          maxRows: nextMaxRows,
          rowCount: 0,
          durationMs: duration,
          status: 'error',
          error: message,
          createdAt: new Date().toISOString(),
        })
      }
    },
    [addHistoryEntry, catalog, executeQuery, maxRows, query, schema]
  )

  const handleReset = () => {
    setQuery(DEFAULT_QUERY)
    setCatalog('')
    setSchema('')
    setMaxRows(1000)
    setServerError(null)
    setResult(null)
  }

  const handleHistoryLoad = (entry: QueryHistoryEntry) => {
    setQuery(entry.query)
    setCatalog(entry.catalog ?? '')
    setSchema(entry.schema ?? '')
    setMaxRows(entry.maxRows)
  }

  const handleHistoryRun = (entry: QueryHistoryEntry) => {
    handleHistoryLoad(entry)
    runQuery({
      query: entry.query,
      catalog: entry.catalog ?? undefined,
      schema: entry.schema ?? undefined,
      maxRows: entry.maxRows,
    })
  }

  const canExport = Boolean(result?.rows?.length && result.columns?.length)

  const handleExportCsv = () => {
    if (!result?.rows || !result.columns) {
      return
    }
    const csvLines = [result.columns.map(escapeCsvValue).join(',')]
    for (const row of result.rows) {
      csvLines.push(row.map(escapeCsvValue).join(','))
    }

    const blob = new Blob([csvLines.join('\n')], {
      type: 'text/csv;charset=utf-8;',
    })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `schema-fusion-query-${new Date().toISOString()}.csv`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  const catalogCompletions = useMemo<Completion[]>(() => {
    if (!Array.isArray(catalogs) || !catalogs.length) {
      return []
    }
    return catalogs.map((name) => ({
      label: name,
      type: 'variable',
      detail: 'catalog',
      apply: formatIdentifier(name),
    }))
  }, [catalogs])

  const schemaCompletions = useMemo<Completion[]>(() => {
    if (!schemaOptions.length) {
      return []
    }
    return schemaOptions.map((name) => ({
      label: name,
      type: 'namespace',
      detail: catalog || 'schema',
      apply: formatIdentifier(name),
    }))
  }, [schemaOptions, catalog])

  const tableCompletions = useMemo<Completion[]>(() => {
    if (!tableOptions.length) {
      return []
    }
    return tableOptions.flatMap((table) => {
      const scopedLabel = schema ? `${schema}.${table.name}` : table.name
      const qualifiedLabel =
        catalog && schema ? `${catalog}.${schema}.${table.name}` : scopedLabel
      const completions: Completion[] = [
        {
          label: table.name,
          type: 'table',
          detail: qualifiedLabel,
          apply: formatIdentifier(table.name),
        },
      ]
      if (catalog && schema) {
        completions.push({
          label: qualifiedLabel,
          type: 'table',
          detail: 'Fully qualified name',
          apply: `${formatIdentifier(catalog)}.${formatIdentifier(schema)}.${formatIdentifier(table.name)}`,
        })
      }
      return completions
    })
  }, [tableOptions, catalog, schema])

  const completionOptions = useMemo<Completion[]>(() => {
    return [
      ...KEYWORD_COMPLETIONS,
      ...catalogCompletions,
      ...schemaCompletions,
      ...tableCompletions,
    ]
  }, [catalogCompletions, schemaCompletions, tableCompletions])

  const completionSource = useCallback(
    (context: CompletionContext) => {
      if (!completionOptions.length) {
        return null
      }
      const word = context.matchBefore(/[\w."]*/)
      if (!word || (word.from === word.to && !context.explicit)) {
        return null
      }
      return {
        from: word.from,
        options: completionOptions,
      }
    },
    [completionOptions]
  )

  const autocompleteExtension = useMemo(
    () =>
      autocompletion({
        override: [completionSource],
        activateOnTyping: true,
      }),
    [completionSource]
  )

  const sqlExtension = useMemo(() => sql({ upperCaseKeywords: true }), [])
  const editorExtensions = useMemo(
    () => [sqlExtension, autocompleteExtension],
    [sqlExtension, autocompleteExtension]
  )

  const queryPlaceholder = useMemo(
    () =>
      `SELECT id, name\nFROM ${catalog ? `${catalog}.` : ''}${schema ? `${schema}.` : ''}users\nWHERE active = true\nLIMIT ${maxRows};`,
    [catalog, schema, maxRows]
  )

  return (
    <div className="container mx-auto space-y-8 p-8">
      <div>
        <h1 className="text-3xl font-bold">Query Editor</h1>
        <p className="text-muted-foreground">
          Run SQL across every data source connected to SchemaFusion.
        </p>
      </div>

      {serverError && (
        <div className="rounded-md border border-destructive bg-destructive/10 p-4 text-sm text-destructive">
          {serverError}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
        <section className="rounded-lg border bg-card p-6">
          <div className="space-y-4">
            <div className="grid gap-4 md:grid-cols-3">
              <label className="text-sm font-medium">
                <span className="mb-1 block">Catalog</span>
                <select
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  value={catalog}
                  onChange={(event) => setCatalog(event.target.value)}
                  disabled={catalogsLoading || Boolean(catalogsError)}
                >
                  <option value="">Auto-detect</option>
                  {Array.isArray(catalogs) && catalogs.map((item) => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
                {catalogsError && (
                  <p className="mt-1 text-xs text-destructive">
                    Unable to load catalogs.
                  </p>
                )}
              </label>
              <label className="text-sm font-medium">
                <span className="mb-1 block">Schema</span>
                <input
                  list="schema-options"
                  autoComplete="off"
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  placeholder="public"
                  value={schema}
                  onChange={(event) => setSchema(event.target.value)}
                />
                {schemaOptions.length > 0 && (
                  <datalist id="schema-options">
                    {schemaOptions.map((item) => (
                      <option key={item} value={item} />
                    ))}
                  </datalist>
                )}
                {catalog && schemasLoading && (
                  <p className="mt-1 text-xs text-muted-foreground">
                    Loading schemas...
                  </p>
                )}
                {catalog && schemasError && (
                  <p className="mt-1 text-xs text-destructive">
                    Unable to load schemas{schemasErrorMessage ? `: ${schemasErrorMessage}` : '.'}
                  </p>
                )}
              </label>
              <label className="text-sm font-medium">
                <span className="mb-1 block">Max Rows</span>
                <input
                  type="number"
                  min={1}
                  max={10000}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  value={maxRows}
                  onChange={(event) => {
                    const nextValue = Number(event.target.value)
                    if (Number.isNaN(nextValue)) {
                      setMaxRows(1000)
                      return
                    }
                    setMaxRows(Math.min(10000, Math.max(1, Math.floor(nextValue))))
                  }}
                />
              </label>
            </div>

            <div>
              <div className="mb-2 flex items-center justify-between">
                <label className="text-sm font-medium" htmlFor="query-editor">
                  SQL Query
                </label>
                <span className="text-xs text-muted-foreground">
                  SELECT, SHOW, DESCRIBE, EXPLAIN
                </span>
              </div>
              <div className="rounded-lg border bg-background focus-within:ring-2 focus-within:ring-primary">
                <CodeMirror
                  id="query-editor"
                  value={query}
                  height="16rem"
                  theme={theme === 'light' ? 'light' : 'dark'}
                  basicSetup={{
                    lineNumbers: true,
                    highlightActiveLine: true,
                    highlightActiveLineGutter: true,
                    history: true,
                  }}
                  extensions={editorExtensions}
                  onChange={(value) => setQuery(value)}
                  placeholder={queryPlaceholder}
                />
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <Button
                onClick={() => runQuery()}
                disabled={!query.trim() || executeQuery.isPending}
              >
                {executeQuery.isPending ? (
                  <RefreshCcw className="h-4 w-4 animate-spin" />
                ) : (
                  <Play className="h-4 w-4" />
                )}
                {executeQuery.isPending ? 'Running Query' : 'Run Query'}
              </Button>
              <Button variant="ghost" onClick={handleReset} disabled={executeQuery.isPending}>
                <Eraser className="h-4 w-4" />
                Clear Editor
              </Button>
              <Button
                variant="outline"
                onClick={handleExportCsv}
                disabled={!canExport}
              >
                <Download className="h-4 w-4" />
                Export CSV
              </Button>
              <span className="text-xs text-muted-foreground">
                Queries are routed through Trino with caching and safety limits.
              </span>
            </div>
          </div>
        </section>

        <div className="space-y-6">
          <section className="rounded-lg border bg-card p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Available Objects</h2>
              <span className="text-xs text-muted-foreground">
                {catalog ? `${catalog}${schema ? ` · ${schema}` : ''}` : 'All catalogs'}
              </span>
            </div>
            <div className="mt-4 space-y-5 text-sm">
              <div>
                <div className="flex items-center justify-between font-medium">
                  <span>Schemas</span>
                  {catalog && (
                    <span className="text-xs text-muted-foreground">
                      {schemaOptions.length} available
                    </span>
                  )}
                </div>
                {!catalog && (
                  <p className="mt-2 text-xs text-muted-foreground">
                    Choose a catalog to list its schemas.
                  </p>
                )}
                {catalog && schemasLoading && (
                  <p className="mt-2 text-xs text-muted-foreground">Loading schemas...</p>
                )}
                {catalog && schemasError && (
                  <p className="mt-2 text-xs text-destructive">
                    Unable to load schemas
                    {schemasErrorMessage ? `: ${schemasErrorMessage}` : ''}
                  </p>
                )}
                {catalog && !schemasLoading && !schemasError && schemaOptions.length > 0 && (
                  <ul className="mt-2 max-h-40 overflow-y-auto rounded-md border bg-background/60 font-mono text-xs">
                    {schemaOptions.map((option) => (
                      <li key={option} className="border-b border-border/60 last:border-0">
                        <button
                          type="button"
                          className={`flex w-full items-center justify-between px-3 py-1.5 text-left ${schema === option ? 'bg-primary/10 text-primary' : ''
                            }`}
                          onClick={() => setSchema(option)}
                        >
                          {option}
                          {schema === option && <span className="text-[10px] uppercase">selected</span>}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
                {catalog && !schemasLoading && !schemasError && schemaOptions.length === 0 && (
                  <p className="mt-2 text-xs text-muted-foreground">No schemas detected for this catalog.</p>
                )}
              </div>

              <div>
                <div className="flex items-center justify-between font-medium">
                  <span>Tables</span>
                  {schema && (
                    <span className="text-xs text-muted-foreground">
                      {tableOptions.length} available
                    </span>
                  )}
                </div>
                {!schema && (
                  <p className="mt-2 text-xs text-muted-foreground">
                    Provide a schema name to see its tables.
                  </p>
                )}
                {schema && tablesLoading && (
                  <p className="mt-2 text-xs text-muted-foreground">Loading tables...</p>
                )}
                {schema && tablesError && (
                  <p className="mt-2 text-xs text-destructive">
                    Unable to load tables{tablesErrorMessage ? `: ${tablesErrorMessage}` : ''}
                  </p>
                )}
                {schema && !tablesLoading && !tablesError && tableOptions.length > 0 && (
                  <ul className="mt-2 max-h-40 overflow-y-auto rounded-md border bg-background/60 font-mono text-xs">
                    {tableOptions.map((table) => (
                      <li key={table.name} className="border-b border-border/60 last:border-0">
                        <button
                          type="button"
                          className="w-full px-3 py-1.5 text-left hover:bg-primary/10 hover:text-primary transition-colors"
                          onClick={() => {
                            const generatedQuery = `SELECT * FROM ${catalog}.${schema}.${table.name} LIMIT 100`;
                            setQuery(generatedQuery);
                            setServerError(null);
                            setResult(null);
                          }}
                          title={`Click to query ${catalog}.${schema}.${table.name}`}
                        >
                          {table.name}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
                {schema && !tablesLoading && !tablesError && tableOptions.length === 0 && (
                  <p className="mt-2 text-xs text-muted-foreground">No tables detected for this schema.</p>
                )}
              </div>
            </div>
          </section>

          <section className="rounded-lg border bg-card p-6 flex flex-col max-h-[400px]">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Query History</h2>
              <Button
                variant="ghost"
                size="sm"
                onClick={clearHistory}
                disabled={history.length === 0}
              >
                <History className="h-4 w-4" />
                Clear
              </Button>
            </div>

            {history.length === 0 ? (
              <p className="mt-4 text-sm text-muted-foreground">
                Run a query to start building history.
              </p>
            ) : (
              <ul className="mt-4 space-y-3 overflow-y-auto flex-1">
                {history.map((entry) => (
                  <li
                    key={entry.id}
                    className="rounded-md border bg-background/60 p-3 text-sm"
                  >
                    <div className="flex items-center justify-between text-xs text-muted-foreground">
                      <span>{new Date(entry.createdAt).toLocaleString()}</span>
                      <span
                        className={
                          entry.status === 'success'
                            ? 'text-green-500'
                            : 'text-destructive'
                        }
                      >
                        {entry.status === 'success' ? 'Success' : 'Error'}
                      </span>
                    </div>
                    <p className="mt-2 max-h-10 overflow-hidden text-ellipsis whitespace-pre-line font-mono text-xs">
                      {entry.query}
                    </p>
                    <div className="mt-2 flex flex-wrap gap-3 text-xs text-muted-foreground">
                      {entry.catalog && <span>Catalog: {entry.catalog}</span>}
                      {entry.schema && <span>Schema: {entry.schema}</span>}
                      <span>Rows: {entry.rowCount ?? 0}</span>
                      {entry.durationMs && (
                        <span>{entry.durationMs.toFixed(1)} ms</span>
                      )}
                    </div>
                    {entry.error && (
                      <p className="mt-1 text-xs text-destructive">{entry.error}</p>
                    )}
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => handleHistoryRun(entry)}
                      >
                        Load
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => handleHistoryRun(entry)}
                        disabled={executeQuery.isPending}
                      >
                        <ArrowDownUp className="h-3.5 w-3.5" />
                        Run Again
                      </Button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>

      <section className="rounded-lg border bg-card p-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold">Query Results</h2>
          {result && (
            <div className="text-xs text-muted-foreground">
              {result.row_count.toLocaleString()} rows ·{' '}
              {(result.execution_time_ms ?? 0).toFixed(1)} ms
            </div>
          )}
        </div>

        {executeQuery.isPending && (
          <div className="space-y-2">
            <div className="h-6 w-full animate-pulse rounded bg-muted" />
            <div className="h-6 w-full animate-pulse rounded bg-muted" />
            <div className="h-6 w-full animate-pulse rounded bg-muted" />
          </div>
        )}

        {!executeQuery.isPending && !result && (
          <p className="text-sm text-muted-foreground">
            Run a query to see its results and metadata here.
          </p>
        )}

        {result && (
          <div className="space-y-4">
            {result.error && (
              <div className="rounded-md border border-destructive bg-destructive/10 p-4 text-sm text-destructive">
                {result.error}
              </div>
            )}

            {result.rows && result.columns ? (
              <div className="overflow-auto rounded-lg border">
                <table className="min-w-full divide-y divide-border text-sm">
                  <thead className="bg-muted/60">
                    <tr>
                      {result.columns.map((column) => (
                        <th key={column} className="px-3 py-2 text-left font-semibold">
                          {column}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border/60">
                    {result.rows.map((row, rowIndex) => (
                      <tr key={`row-${rowIndex}`}>
                        {row.map((cell, cellIndex) => (
                          <td key={`cell-${rowIndex}-${cellIndex}`} className="px-3 py-2 font-mono text-xs">
                            {formatCell(cell)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">
                Query executed successfully but returned no rows.
              </p>
            )}
          </div>
        )}
      </section>
    </div>
  )
}
