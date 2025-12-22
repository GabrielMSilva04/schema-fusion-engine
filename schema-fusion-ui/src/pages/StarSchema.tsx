import type { FormEvent } from 'react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { useTableInfo } from '@/api/discovery'
import type { Column } from '@/types/discovery'
import {
  AlertCircle,
  CalendarClock,
  ChevronUp,
  Copy,
  Database,
  FileCode,
  Layers,
  Loader2,
  Plus,
  RefreshCw,
  Trash2,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import {
  useCreateStarSchema,
  useDeleteStarSchema,
  useStarSchemaDetails,
  useStarSchemaQuery,
  useStarSchemas,
} from '@/api/queries'
import type { CreateStarSchemaRequest } from '@/types/api'

type ActionMessage = { type: 'success' | 'error'; text: string } | null

type MeasureInput = {
  name: string
  source_column: string
  aggregation: string
  description?: string
}

type DimensionAttributeInput = {
  name: string
  source_column: string
  data_type: string
  description?: string
}

type DimensionInput = {
  name: string
  source_view: string
  key_column: string
  description?: string
  attributes: DimensionAttributeInput[]
}

type StarSchemaBuilderState = {
  name: string
  description: string
  factName: string
  factSource: string
  factDescription: string
  factGrain: string
  dimensionKeys: string
  measures: MeasureInput[]
  dimensions: DimensionInput[]
}

const formatTimestamp = (value?: string | null) => {
  if (!value) return '—'
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return value
  return parsed.toLocaleString()
}

const createDefaultBuilderState = (): StarSchemaBuilderState => ({
  name: '',
  description: '',
  factName: '',
  factSource: '',
  factDescription: '',
  factGrain: '',
  dimensionKeys: '',
  measures: [
    {
      name: '',
      source_column: '',
      aggregation: 'SUM',
      description: '',
    },
  ],
  dimensions: [],
})

const getErrorMessage = (err: unknown) => {
  if (!err) return 'Unexpected error'
  if (typeof err === 'string') return err
  if (err instanceof Error) return err.message
  if (typeof (err as { message?: string }).message === 'string') {
    return (err as { message?: string }).message as string
  }
  return 'Unexpected error'
}

// Generate Mermaid diagram for star schema visualization
const generateStarSchemaDiagram = (schema: any): string => {
  const factTable = schema.fact_table
  const dimensions = schema.dimensions || []

  let diagram = 'graph TD\n'

  // Fact table (center)
  const factId = 'FACT'
  diagram += `  ${factId}["${factTable.name}\n(Fact Table)"]:::factStyle\n`

  // Add measures to fact table
  factTable.measures.forEach((measure: any, idx: number) => {
    const measureId = `M${idx}`
    diagram += `  ${measureId}["${measure.name}\n${measure.aggregation}"]:::measureStyle\n`
    diagram += `  ${factId} --> ${measureId}\n`
  })

  // Add dimensions
  dimensions.forEach((dimension: any, idx: number) => {
    const dimId = `DIM${idx}`
    diagram += `  ${dimId}["${dimension.name}\n(Dimension)"]:::dimStyle\n`
    diagram += `  ${factId} -.->|${dimension.key_column}| ${dimId}\n`

    // Add attributes to dimension
    dimension.attributes.forEach((attr: any, attrIdx: number) => {
      const attrId = `D${idx}A${attrIdx}`
      diagram += `  ${attrId}["${attr.name}\n(${attr.data_type})"]:::attrStyle\n`
      diagram += `  ${dimId} --> ${attrId}\n`
    })
  })

  // Add styling
  diagram += '\n  classDef factStyle fill:#3b82f6,stroke:#1e40af,stroke-width:3px,color:#fff\n'
  diagram += '  classDef dimStyle fill:#8b5cf6,stroke:#6d28d9,stroke-width:2px,color:#fff\n'
  diagram += '  classDef measureStyle fill:#10b981,stroke:#059669,stroke-width:2px,color:#fff\n'
  diagram += '  classDef attrStyle fill:#64748b,stroke:#475569,stroke-width:1px,color:#fff\n'

  return diagram
}

export function StarSchema() {
  const navigate = useNavigate()
  const { data: starSchemas, isLoading: listLoading, error: listError } = useStarSchemas()
  const [selectedSchema, setSelectedSchema] = useState<string | null>(null)
  const [showBuilder, setShowBuilder] = useState(false)
  const builderRef = useRef<HTMLDivElement>(null)
  const [builderState, setBuilderState] = useState<StarSchemaBuilderState>(() =>
    createDefaultBuilderState(),
  )
  const [builderError, setBuilderError] = useState<string | null>(null)
  const [actionMessage, setActionMessage] = useState<ActionMessage>(null)
  const [pendingDelete, setPendingDelete] = useState<string | null>(null)
  const [selectedMeasures, setSelectedMeasures] = useState<string[]>([])
  const [selectedDimensions, setSelectedDimensions] = useState<string[]>([])
  const [searchParams, setSearchParams] = useSearchParams()
  const [availableColumns, setAvailableColumns] = useState<Column[]>([])

  // Handle URL parameters for deep linking from Fusion Views
  useEffect(() => {
    const sourceView = searchParams.get('sourceView')
    if (sourceView) {
      // Auto-open the builder
      setShowBuilder(true)
      // Pre-select the source view in the builder state
      setBuilderState(prev => ({
        ...prev,
        factSource: sourceView
      }))
      // Clear the URL parameter after applying
      setSearchParams({})
    }
  }, [searchParams, setSearchParams])

  // Parse factSource to extract catalog, schema, table
  const parsedFactSource = useMemo(() => {
    const parts = builderState.factSource.split('.')
    if (parts.length === 3) {
      return { catalog: parts[0], schema: parts[1], table: parts[2] }
    }
    return null
  }, [builderState.factSource])

  // Fetch table columns when factSource changes
  const { data: tableInfo } = useTableInfo(
    parsedFactSource?.catalog || '',
    parsedFactSource?.schema || '',
    parsedFactSource?.table || ''
  )

  // Update available columns when table info is fetched
  useEffect(() => {
    if (tableInfo?.columns) {
      setAvailableColumns(tableInfo.columns)
    } else {
      setAvailableColumns([])
    }
  }, [tableInfo])

  // Auto-fill fact table name from source view
  useEffect(() => {
    if (builderState.factSource && !builderState.factName) {
      const parts = builderState.factSource.split('.')
      const tableName = parts[parts.length - 1] // Get last part (table name)
      const suggestedName = `${tableName}_facts`
      setBuilderState(prev => ({
        ...prev,
        factName: suggestedName
      }))
    }
  }, [builderState.factSource, builderState.factName])
  const [queryLimit, setQueryLimit] = useState('100')
  const [filterKey, setFilterKey] = useState('')
  const [filterValue, setFilterValue] = useState('')
  const [generatedSql, setGeneratedSql] = useState<string | null>(null)

  const createMutation = useCreateStarSchema()
  const deleteMutation = useDeleteStarSchema()
  const queryMutation = useStarSchemaQuery()

  const {
    data: schemaDetail,
    isFetching: detailLoading,
    error: detailError,
  } = useStarSchemaDetails(selectedSchema)

  useEffect(() => {
    if (!starSchemas || starSchemas.length === 0) {
      if (selectedSchema !== null) {
        setSelectedSchema(null)
      }
      return
    }

    if (!selectedSchema) {
      setSelectedSchema(starSchemas[0].name)
      return
    }

    const stillExists = starSchemas.some((schema) => schema.name === selectedSchema)
    if (!stillExists) {
      setSelectedSchema(starSchemas[0].name)
    }
  }, [starSchemas, selectedSchema])

  useEffect(() => {
    if (!schemaDetail) {
      setSelectedMeasures([])
      setSelectedDimensions([])
      setGeneratedSql(null)
      return
    }

    const defaultMeasures = schemaDetail.fact_table.measures
      ?.slice(0, 2)
      .map((measure) => measure.name) ?? []
    const allDimensionAttributes = schemaDetail.dimensions.flatMap((dimension) =>
      dimension.attributes.map((attribute) => attribute.name),
    )
    setSelectedMeasures(defaultMeasures)
    setSelectedDimensions(allDimensionAttributes.slice(0, 2))
    setGeneratedSql(null)
    setFilterKey('')
    setFilterValue('')
  }, [schemaDetail?.name])

  // Initialize Mermaid for diagram rendering
  useEffect(() => {
    if (schemaDetail && typeof window !== 'undefined') {
      // Load Mermaid library if not already loaded
      if (!(window as any).mermaid) {
        const script = document.createElement('script')
        script.src = 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js'
        script.async = true
        script.onload = () => {
          (window as any).mermaid.initialize({
            startOnLoad: true,
            theme: 'dark',
            themeVariables: {
              darkMode: true,
              background: '#0a0a0a',
              primaryColor: '#3b82f6',
              primaryTextColor: '#fff',
              primaryBorderColor: '#1e40af',
              lineColor: '#64748b',
              secondaryColor: '#8b5cf6',
              tertiaryColor: '#10b981'
            }
          })
          // Render diagrams
          setTimeout(() => {
            (window as any).mermaid.contentLoaded()
          }, 100)
        }
        document.head.appendChild(script)
      } else {
        // Mermaid already loaded, just render
        setTimeout(() => {
          (window as any).mermaid.contentLoaded()
        }, 100)
      }
    }
  }, [schemaDetail])

  // Auto-scroll to builder when it opens
  useEffect(() => {
    if (showBuilder && builderRef.current) {
      builderRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [showBuilder])

  const updateBuilderField = (field: keyof StarSchemaBuilderState, value: string) => {
    setBuilderState((prev) => ({ ...prev, [field]: value }))
  }

  const updateMeasure = (index: number, field: keyof MeasureInput, value: string) => {
    setBuilderState((prev) => {
      const measures = [...prev.measures]
      measures[index] = { ...measures[index], [field]: value }
      return { ...prev, measures }
    })
  }

  const addMeasure = () => {
    setBuilderState((prev) => ({
      ...prev,
      measures: [
        ...prev.measures,
        { name: '', source_column: '', aggregation: 'SUM', description: '' },
      ],
    }))
  }

  const removeMeasure = (index: number) => {
    setBuilderState((prev) => ({
      ...prev,
      measures: prev.measures.filter((_, measureIndex) => measureIndex !== index),
    }))
  }

  const updateDimension = (index: number, field: keyof DimensionInput, value: string) => {
    setBuilderState((prev) => {
      const dimensions = [...prev.dimensions]
      dimensions[index] = { ...dimensions[index], [field]: value }
      return { ...prev, dimensions }
    })
  }

  const addDimension = () => {
    setBuilderState((prev) => ({
      ...prev,
      dimensions: [
        ...prev.dimensions,
        {
          name: '',
          source_view: '',
          key_column: '',
          description: '',
          attributes: [
            { name: '', source_column: '', data_type: 'VARCHAR', description: '' },
          ],
        },
      ],
    }))
  }

  const removeDimension = (index: number) => {
    setBuilderState((prev) => ({
      ...prev,
      dimensions: prev.dimensions.filter((_, dimensionIndex) => dimensionIndex !== index),
    }))
  }

  const updateAttribute = (
    dimensionIndex: number,
    attributeIndex: number,
    field: keyof DimensionAttributeInput,
    value: string,
  ) => {
    setBuilderState((prev) => {
      const dimensions = [...prev.dimensions]
      const attributes = [...dimensions[dimensionIndex].attributes]
      attributes[attributeIndex] = { ...attributes[attributeIndex], [field]: value }
      dimensions[dimensionIndex] = { ...dimensions[dimensionIndex], attributes }
      return { ...prev, dimensions }
    })
  }

  const addAttribute = (dimensionIndex: number) => {
    setBuilderState((prev) => {
      const dimensions = [...prev.dimensions]
      const attributes = [
        ...dimensions[dimensionIndex].attributes,
        { name: '', source_column: '', data_type: 'VARCHAR', description: '' },
      ]
      dimensions[dimensionIndex] = { ...dimensions[dimensionIndex], attributes }
      return { ...prev, dimensions }
    })
  }

  const removeAttribute = (dimensionIndex: number, attributeIndex: number) => {
    setBuilderState((prev) => {
      const dimensions = [...prev.dimensions]
      const attributes = dimensions[dimensionIndex].attributes.filter(
        (_, index) => index !== attributeIndex,
      )
      dimensions[dimensionIndex] = { ...dimensions[dimensionIndex], attributes }
      return { ...prev, dimensions }
    })
  }

  const buildCreatePayload = (strict: boolean): CreateStarSchemaRequest => {
    const trimmedName = builderState.name.trim()
    const factName = builderState.factName.trim()
    const factSource = builderState.factSource.trim()
    const dimensionKeys = builderState.dimensionKeys
      .split(',')
      .map((key) => key.trim())
      .filter(Boolean)

    const measures = builderState.measures
      .map((measure) => ({
        name: measure.name.trim(),
        aggregation: measure.aggregation.trim() || 'SUM',
        source_column: measure.source_column.trim(),
        description: measure.description?.trim() || undefined,
      }))
      .filter((measure) => measure.name && measure.source_column)

    const dimensions = builderState.dimensions
      .map((dimension) => ({
        name: dimension.name.trim(),
        source_view: dimension.source_view.trim(),
        key_column: dimension.key_column.trim(),
        description: dimension.description?.trim() || undefined,
        attributes: dimension.attributes
          .map((attribute) => ({
            name: attribute.name.trim(),
            source_column: attribute.source_column.trim(),
            data_type: attribute.data_type.trim() || 'VARCHAR',
            description: attribute.description?.trim() || undefined,
          }))
          .filter((attribute) => attribute.name && attribute.source_column),
      }))
      .filter((dimension) => dimension.name && dimension.source_view && dimension.key_column)

    if (strict) {
      if (!trimmedName) {
        throw new Error('Provide a star schema name.')
      }
      if (!factName || !factSource) {
        throw new Error('Fact table name and source view are required.')
      }
      if (measures.length === 0) {
        throw new Error('Define at least one measure for the fact table.')
      }
      if (dimensionKeys.length === 0) {
        throw new Error('Provide the foreign keys that connect facts to dimensions.')
      }
    }

    return {
      star_schema: {
        name: trimmedName || 'star_schema',
        description: builderState.description.trim() || undefined,
        fact_table: {
          name: factName || 'fact_table',
          source_view: factSource || 'fusion_view',
          measures,
          dimension_keys: dimensionKeys,
          grain: builderState.factGrain.trim() || undefined,
          description: builderState.factDescription.trim() || undefined,
        },
        dimensions,
      },
    }
  }

  const previewJson = useMemo(() => {
    try {
      return JSON.stringify(buildCreatePayload(false), null, 2)
    } catch {
      return null
    }
  }, [builderState])

  const handleCreateSchema = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setBuilderError(null)

    let payload: CreateStarSchemaRequest | null = null
    try {
      payload = buildCreatePayload(true)
    } catch (validationError) {
      const message = getErrorMessage(validationError)
      setBuilderError(message)
      setActionMessage({ type: 'error', text: message })
      return
    }

    try {
      const response = await createMutation.mutateAsync(payload)
      const successMessage = response.message || 'Star schema created successfully.'
      setActionMessage({ type: 'success', text: successMessage })
      setSelectedSchema(response.star_schema_name ?? payload.star_schema.name)
      setShowBuilder(false)
      setGeneratedSql(null)
      resetBuilder()
    } catch (err) {
      const message = getErrorMessage(err)
      setBuilderError(message)
      setActionMessage({ type: 'error', text: message })
    }
  }

  const handleDeleteSchema = async (name: string) => {
    const confirmed = window.confirm(`Delete star schema "${name}"? This action drops generated views.`)
    if (!confirmed) return

    setPendingDelete(name)
    try {
      const response = await deleteMutation.mutateAsync({ name })
      setActionMessage({ type: 'success', text: response.message })
      if (selectedSchema === name) {
        setSelectedSchema(null)
      }
    } catch (err) {
      setActionMessage({ type: 'error', text: getErrorMessage(err) })
    } finally {
      setPendingDelete(null)
    }
  }

  const toggleMeasure = (measureName: string) => {
    setSelectedMeasures((prev) =>
      prev.includes(measureName)
        ? prev.filter((name) => name !== measureName)
        : [...prev, measureName],
    )
  }

  const toggleDimensionAttribute = (attributeName: string) => {
    setSelectedDimensions((prev) =>
      prev.includes(attributeName)
        ? prev.filter((name) => name !== attributeName)
        : [...prev, attributeName],
    )
  }

  const handleGenerateQuery = async () => {
    if (!selectedSchema) {
      setActionMessage({ type: 'error', text: 'Select a star schema first.' })
      return
    }
    if (selectedMeasures.length === 0) {
      setActionMessage({ type: 'error', text: 'Choose at least one measure.' })
      return
    }

    const limitValue = queryLimit.trim() ? Number(queryLimit.trim()) : undefined
    const filters =
      filterKey.trim() && filterValue.trim()
        ? { [filterKey.trim()]: filterValue.trim() }
        : {}

    try {
      const response = await queryMutation.mutateAsync({
        star_schema_name: selectedSchema,
        measures: selectedMeasures,
        dimensions: selectedDimensions,
        filters,
        limit: Number.isFinite(limitValue) ? limitValue : undefined,
      })
      setGeneratedSql(response.sql ?? null)
      setActionMessage({ type: 'success', text: response.message })
    } catch (err) {
      setActionMessage({ type: 'error', text: getErrorMessage(err) })
    }
  }

  const handleCopySql = async (value: string | null) => {
    if (!value) return
    try {
      await navigator.clipboard.writeText(value)
      setActionMessage({ type: 'success', text: 'SQL copied to clipboard.' })
    } catch {
      setActionMessage({ type: 'error', text: 'Unable to copy SQL to clipboard.' })
    }
  }

  const resetBuilder = () => {
    setBuilderState(createDefaultBuilderState())
    setBuilderError(null)
  }

  return (
    <div className="container mx-auto space-y-8 p-8">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold">Star Schemas</h1>
          <p className="text-muted-foreground">
            Model fact tables and dimensions to support OLAP-style exploration.
          </p>
        </div>
        <Button onClick={() => setShowBuilder((prev) => !prev)} className="w-full md:w-auto">
          {showBuilder ? <ChevronUp className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
          {showBuilder ? 'Hide Builder' : 'Create Star Schema'}
        </Button>
      </div>

      {actionMessage && (
        <div
          className={cn(
            'flex flex-wrap items-center justify-between gap-3 rounded-md border p-4 text-sm',
            actionMessage.type === 'success'
              ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-100'
              : 'border-destructive/40 bg-destructive/10 text-destructive',
          )}
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4" />
            <span>{actionMessage.text}</span>
          </div>
          <Button variant="ghost" size="sm" onClick={() => setActionMessage(null)}>
            Dismiss
          </Button>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1.3fr_2fr]">
        <div className="space-y-4">
          <div className="rounded-lg border bg-card p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Star schemas</h2>
              <span className="text-sm text-muted-foreground">
                {(starSchemas?.length ?? 0).toLocaleString()} total
              </span>
            </div>

            {listError && (
              <div className="mt-4 flex items-center gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
                <AlertCircle className="h-4 w-4" />
                <span>{getErrorMessage(listError)}</span>
              </div>
            )}

            <div className="mt-4 space-y-3">
              {listLoading &&
                Array.from({ length: 3 }).map((_, index) => (
                  <div
                    key={`skeleton-${index}`}
                    className="rounded-lg border bg-muted/40 p-4"
                  >
                    <div className="h-4 w-1/3 animate-pulse rounded bg-muted" />
                    <div className="mt-2 h-3 w-2/3 animate-pulse rounded bg-muted" />
                  </div>
                ))}

              {!listLoading && (!starSchemas || starSchemas.length === 0) && (
                <div className="rounded-md border border-dashed bg-muted/30 p-4 text-sm text-muted-foreground">
                  No star schemas yet. Use the builder below to define your first model.
                </div>
              )}

              {!listLoading &&
                starSchemas?.map((schema) => {
                  const isActive = schema.name === selectedSchema
                  return (
                    <button
                      type="button"
                      key={schema.name}
                      onClick={() => setSelectedSchema(schema.name)}
                      className={cn(
                        'w-full rounded-lg border bg-background/40 p-4 text-left transition hover:shadow-md focus:outline-none focus-visible:ring-2 focus-visible:ring-primary',
                        isActive && 'border-primary shadow-lg',
                      )}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <div>
                          <p className="font-semibold">{schema.name}</p>
                          <p className="text-sm text-muted-foreground">
                            Fact: {schema.fact_table} · {schema.dimension_count} dimensions
                          </p>
                        </div>
                        <div className="flex items-center gap-2 text-xs text-muted-foreground">
                          <CalendarClock className="h-4 w-4" />
                          {formatTimestamp(schema.created_at)}
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            className="text-destructive"
                            onClick={(event) => {
                              event.stopPropagation()
                              handleDeleteSchema(schema.name)
                            }}
                            disabled={pendingDelete === schema.name}
                          >
                            {pendingDelete === schema.name ? (
                              <Loader2 className="h-4 w-4 animate-spin" />
                            ) : (
                              <Trash2 className="h-4 w-4" />
                            )}
                          </Button>
                        </div>
                      </div>
                    </button>
                  )
                })}
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <div className="rounded-lg border bg-card p-6">
            {!selectedSchema && (
              <p className="text-sm text-muted-foreground">
                Select a star schema to view fact and dimension details.
              </p>
            )}

            {selectedSchema && detailLoading && (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" />
                Loading star schema definition...
              </div>
            )}

            {detailError && (
              <div className="flex items-center gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
                <AlertCircle className="h-4 w-4" />
                {getErrorMessage(detailError)}
              </div>
            )}

            {schemaDetail && !detailLoading && (
              <div className="space-y-6">
                <div>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h2 className="text-2xl font-semibold">{schemaDetail.name}</h2>
                      <p className="text-sm text-muted-foreground">
                        {schemaDetail.description || 'No description provided.'}
                      </p>
                    </div>
                    <div className="text-xs text-muted-foreground">
                      <div>Created: {formatTimestamp(schemaDetail.created_at)}</div>
                      <div>Updated: {formatTimestamp(schemaDetail.updated_at)}</div>
                    </div>
                  </div>

                  {/* Star Schema Diagram */}
                  <div className="mt-6 rounded-lg border bg-background/40 p-6">
                    <div className="mb-4 flex items-center gap-2">
                      <Layers className="h-5 w-5 text-primary" />
                      <h3 className="text-lg font-semibold">Schema Visualization</h3>
                    </div>
                    <div className="rounded-md border border-border bg-background p-4">
                      <pre className="mermaid text-sm">
                        {generateStarSchemaDiagram(schemaDetail)}
                      </pre>
                    </div>
                    <p className="mt-3 text-xs text-muted-foreground">
                      Fact Table (blue) • Dimensions (purple) • Measures (green) • Attributes (gray)
                    </p>
                  </div>

                  <div className="mt-4 grid gap-4 md:grid-cols-2">
                    <div className="rounded-lg border bg-background/40 p-4">
                      <div className="flex items-center gap-2 text-sm font-semibold text-muted-foreground">
                        <Database className="h-4 w-4" /> Fact table
                      </div>
                      <p className="mt-2 font-mono text-sm">{schemaDetail.fact_table.name}</p>
                      <p className="text-xs text-muted-foreground">
                        Source view: {schemaDetail.fact_table.source_view}
                      </p>
                      {schemaDetail.fact_table.grain && (
                        <p className="mt-1 text-xs text-muted-foreground">
                          Grain: {schemaDetail.fact_table.grain}
                        </p>
                      )}
                    </div>

                    <div className="rounded-lg border bg-background/40 p-4">
                      <p className="text-sm font-semibold text-muted-foreground">Dimension keys</p>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {schemaDetail.fact_table.dimension_keys.map((key) => (
                          <span
                            key={key}
                            className="rounded-full bg-muted px-3 py-1 text-xs font-semibold"
                          >
                            {key}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                <div>
                  <div className="flex items-center gap-2 text-sm font-semibold text-muted-foreground">
                    <Layers className="h-4 w-4" /> Measures
                  </div>
                  <div className="mt-3 overflow-auto rounded-lg border">
                    <table className="w-full text-sm">
                      <thead className="bg-muted/40 text-left text-xs uppercase text-muted-foreground">
                        <tr>
                          <th className="px-4 py-2">Name</th>
                          <th className="px-4 py-2">Aggregation</th>
                          <th className="px-4 py-2">Source column</th>
                          <th className="px-4 py-2">Description</th>
                        </tr>
                      </thead>
                      <tbody>
                        {schemaDetail.fact_table.measures.map((measure) => (
                          <tr key={measure.name} className="border-t">
                            <td className="px-4 py-2 font-mono">{measure.name}</td>
                            <td className="px-4 py-2">{measure.aggregation}</td>
                            <td className="px-4 py-2 font-mono">{measure.source_column}</td>
                            <td className="px-4 py-2 text-xs text-muted-foreground">
                              {measure.description || '—'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="space-y-4">
                  <div className="flex items-center gap-2 text-sm font-semibold text-muted-foreground">
                    <Layers className="h-4 w-4" /> Dimensions
                  </div>
                  {schemaDetail.dimensions.length === 0 && (
                    <p className="text-sm text-muted-foreground">No dimensions defined.</p>
                  )}
                  {schemaDetail.dimensions.map((dimension) => (
                    <div key={dimension.name} className="rounded-lg border bg-background/30 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div>
                          <p className="font-semibold">{dimension.name}</p>
                          <p className="text-xs text-muted-foreground">
                            Source view: {dimension.source_view}
                          </p>
                        </div>
                        <div className="text-xs text-muted-foreground">
                          Key column: {dimension.key_column}
                        </div>
                      </div>
                      <div className="mt-3 grid gap-3 md:grid-cols-2">
                        {dimension.attributes.map((attribute) => (
                          <div
                            key={`${dimension.name}-${attribute.name}`}
                            className="rounded-md border bg-background/70 p-3"
                          >
                            <p className="font-mono text-sm">{attribute.name}</p>
                            <p className="text-xs text-muted-foreground">
                              Column: {attribute.source_column}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              Type: {attribute.data_type || 'VARCHAR'}
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>

                <div className="rounded-lg border bg-background/20 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-muted-foreground">Query playground</p>
                      <p className="text-xs text-muted-foreground">
                        Select measures and dimensions to generate an OLAP query.
                      </p>
                    </div>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={handleGenerateQuery}
                      disabled={queryMutation.isPending}
                      className="gap-2"
                    >
                      {queryMutation.isPending ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <RefreshCw className="h-4 w-4" />
                      )}
                      Generate SQL
                    </Button>
                    {generatedSql && (
                      <Button
                        type="button"
                        variant="default"
                        size="sm"
                        onClick={() => {
                          navigate(`/query?query=${encodeURIComponent(generatedSql)}`)
                        }}
                        className="gap-2"
                      >
                        <FileCode className="h-4 w-4" />
                        Query in Editor
                      </Button>
                    )}
                  </div>

                  <div className="mt-4 grid gap-4 md:grid-cols-2">
                    <div>
                      <p className="text-xs font-semibold uppercase text-muted-foreground">Measures</p>
                      <div className="mt-2 space-y-2">
                        {schemaDetail.fact_table.measures.map((measure) => (
                          <label
                            key={`measure-picker-${measure.name}`}
                            className="flex cursor-pointer items-center gap-2 rounded-md border bg-background/40 px-3 py-2 text-sm hover:border-primary"
                          >
                            <input
                              type="checkbox"
                              className="h-4 w-4 rounded border-muted"
                              checked={selectedMeasures.includes(measure.name)}
                              onChange={() => toggleMeasure(measure.name)}
                            />
                            <span className="font-medium">{measure.name}</span>
                            <span className="text-xs text-muted-foreground">
                              ({measure.aggregation})
                            </span>
                          </label>
                        ))}
                      </div>
                    </div>
                    <div>
                      <p className="text-xs font-semibold uppercase text-muted-foreground">Dimensions</p>
                      <div className="mt-2 max-h-64 space-y-2 overflow-y-auto pr-1">
                        {schemaDetail.dimensions.flatMap((dimension) =>
                          dimension.attributes.map((attribute) => (
                            <label
                              key={`dimension-attr-${dimension.name}-${attribute.name}`}
                              className="flex cursor-pointer items-center gap-2 rounded-md border bg-background/40 px-3 py-2 text-sm hover:border-primary"
                            >
                              <input
                                type="checkbox"
                                className="h-4 w-4 rounded border-muted"
                                checked={selectedDimensions.includes(attribute.name)}
                                onChange={() => toggleDimensionAttribute(attribute.name)}
                                aria-label={`Select ${attribute.name} from ${dimension.name}`}
                              />
                              <div>
                                <p className="font-medium">{attribute.name}</p>
                                <p className="text-xs text-muted-foreground">{dimension.name}</p>
                              </div>
                            </label>
                          )),
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 grid gap-4 md:grid-cols-3">
                    <div>
                      <label className="text-xs font-semibold uppercase text-muted-foreground" htmlFor="query-limit">
                        Limit
                      </label>
                      <input
                        id="query-limit"
                        type="number"
                        min={1}
                        className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                        value={queryLimit}
                        onChange={(event) => setQueryLimit(event.target.value)}
                      />
                    </div>
                    <div>
                      <label className="text-xs font-semibold uppercase text-muted-foreground" htmlFor="filter-key">
                        Filter column
                      </label>
                      <input
                        id="filter-key"
                        type="text"
                        className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                        value={filterKey}
                        onChange={(event) => setFilterKey(event.target.value)}
                        placeholder="region"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-semibold uppercase text-muted-foreground" htmlFor="filter-value">
                        Filter value
                      </label>
                      <input
                        id="filter-value"
                        type="text"
                        className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                        value={filterValue}
                        onChange={(event) => setFilterValue(event.target.value)}
                        placeholder="North America"
                      />
                    </div>
                  </div>

                  {generatedSql && (
                    <div className="mt-4 space-y-2">
                      <div className="flex items-center justify-between">
                        <p className="text-xs font-semibold uppercase text-muted-foreground">
                          Generated SQL
                        </p>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => handleCopySql(generatedSql)}
                        >
                          <Copy className="h-4 w-4" /> Copy
                        </Button>
                      </div>
                      <pre className="max-h-72 overflow-auto rounded-md bg-muted/50 p-3 text-xs leading-relaxed">
                        {generatedSql}
                      </pre>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      <div ref={builderRef} className="rounded-lg border bg-card p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-semibold">Star schema builder</h2>
            <p className="text-sm text-muted-foreground">
              Describe your fact table, measures, and dimensional attributes.
            </p>
          </div>
          <Button variant="outline" onClick={resetBuilder} disabled={createMutation.isPending}>
            Reset form
          </Button>
        </div>

        {showBuilder && (
          <form className="mt-6 space-y-6" onSubmit={handleCreateSchema}>
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="text-sm font-medium text-foreground" htmlFor="schema-name">
                  Star schema name
                </label>
                <input
                  id="schema-name"
                  className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={builderState.name}
                  onChange={(event) => updateBuilderField('name', event.target.value)}
                  placeholder="sales_star_schema"
                />
              </div>
              <div>
                <label className="text-sm font-medium text-foreground" htmlFor="schema-description">
                  Description
                </label>
                <input
                  id="schema-description"
                  className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={builderState.description}
                  onChange={(event) => updateBuilderField('description', event.target.value)}
                  placeholder="Purpose of the star schema"
                />
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="text-sm font-medium text-foreground" htmlFor="fact-name">
                  Fact table name
                  <span className="ml-2 text-xs text-muted-foreground">(auto-filled from source)</span>
                </label>
                <input
                  id="fact-name"
                  className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={builderState.factName}
                  onChange={(event) => updateBuilderField('factName', event.target.value)}
                  placeholder="e.g., customer_facts"
                />
              </div>
              <div>
                <label className="text-sm font-medium text-foreground" htmlFor="fact-source">
                  Fact source view
                </label>
                <input
                  id="fact-source"
                  className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={builderState.factSource}
                  onChange={(event) => updateBuilderField('factSource', event.target.value)}
                  placeholder="global_sales_fusion"
                />
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="text-sm font-medium text-foreground" htmlFor="fact-grain">
                  Grain
                  <span className="ml-2 text-xs text-muted-foreground">(auto-filled from dimension keys)</span>
                </label>
                <input
                  id="fact-grain"
                  className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={builderState.factGrain}
                  onChange={(event) => updateBuilderField('factGrain', event.target.value)}
                  placeholder="e.g., One row per customer"
                />
              </div>
              <div>
                <label className="text-sm font-medium text-foreground" htmlFor="dimension-keys">
                  Dimension keys (comma separated)
                </label>
                <input
                  id="dimension-keys"
                  className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={builderState.dimensionKeys}
                  onChange={(event) => updateBuilderField('dimensionKeys', event.target.value)}
                  onBlur={() => {
                    // Auto-fill grain when user finishes typing
                    if (builderState.dimensionKeys && !builderState.factGrain) {
                      const firstKey = builderState.dimensionKeys.split(',')[0].trim()
                      if (firstKey) {
                        updateBuilderField('factGrain', `One row per ${firstKey}`)
                      }
                    }
                  }}
                  placeholder="customer_id,product_id"
                />
              </div>
            </div>

            <div>
              <label className="text-sm font-medium text-foreground" htmlFor="fact-description">
                Fact description
              </label>
              <textarea
                id="fact-description"
                className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                rows={3}
                value={builderState.factDescription}
                onChange={(event) => updateBuilderField('factDescription', event.target.value)}
                placeholder="Describe the fact table contents"
              />
            </div>

            <div className="rounded-lg border bg-background/20 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-lg font-semibold">Measures</p>
                <Button type="button" variant="outline" size="sm" onClick={addMeasure}>
                  <Plus className="h-4 w-4" /> Add measure
                </Button>
              </div>

              {/* Available Columns Section */}
              {availableColumns.length > 0 && (
                <div className="mt-4 rounded-md border border-primary/20 bg-primary/5 p-3">
                  <p className="mb-2 text-xs font-semibold uppercase text-muted-foreground">
                    Available Columns (click to add as measure)
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {availableColumns.map((column) => (
                      <button
                        key={column.name}
                        type="button"
                        onClick={() => {
                          // Create new measure with this column
                          const newMeasure = {
                            name: `${column.name}_total`,
                            source_column: column.name,
                            aggregation: column.type.toLowerCase().includes('int') || column.type.toLowerCase().includes('decimal') || column.type.toLowerCase().includes('numeric') ? 'SUM' : 'COUNT',
                            description: `${column.type.toLowerCase().includes('int') || column.type.toLowerCase().includes('decimal') || column.type.toLowerCase().includes('numeric') ? 'Sum' : 'Count'} of ${column.name}`
                          }

                          setBuilderState(prev => {
                            // Check if there's an empty measure (all fields empty)
                            const emptyMeasureIndex = prev.measures.findIndex(m =>
                              !m.name && !m.source_column && !m.description
                            )

                            if (emptyMeasureIndex !== -1) {
                              // Replace the empty measure
                              const updatedMeasures = [...prev.measures]
                              updatedMeasures[emptyMeasureIndex] = newMeasure
                              return { ...prev, measures: updatedMeasures }
                            } else {
                              // Add new measure
                              return { ...prev, measures: [...prev.measures, newMeasure] }
                            }
                          })
                        }}
                        className="inline-flex items-center gap-1.5 rounded-full border border-primary/30 bg-background px-3 py-1 text-xs font-medium text-foreground hover:bg-primary/10 hover:border-primary transition-colors"
                        title={`${column.name} (${column.type})`}
                      >
                        <Database className="h-3 w-3" />
                        {column.name}
                        <span className="text-muted-foreground">({column.type})</span>
                      </button>
                    ))}
                  </div>
                </div>
              )}
              <div className="mt-4 space-y-4">
                {builderState.measures.map((measure, index) => (
                  <div key={measure.name || `new-measure-${index}`} className="rounded-md border bg-background/60 p-4">
                    <div className="grid gap-4 md:grid-cols-4">
                      <div>
                        <label htmlFor={`measure-name-${index}`} className="text-xs font-semibold uppercase text-muted-foreground">
                          Name
                        </label>
                        <input
                          id={`measure-name-${index}`}
                          className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                          value={measure.name}
                          onChange={(event) => updateMeasure(index, 'name', event.target.value)}
                          placeholder="total_sales"
                        />
                      </div>
                      <div>
                        <label htmlFor={`measure-source-column-${index}`} className="text-xs font-semibold uppercase text-muted-foreground">
                          Source column
                        </label>
                        <input
                          id={`measure-source-column-${index}`}
                          className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                          value={measure.source_column}
                          onChange={(event) =>
                            updateMeasure(index, 'source_column', event.target.value)
                          }
                          placeholder="amount"
                        />
                      </div>
                      <div>
                        <label className="text-xs font-semibold uppercase text-muted-foreground">
                          Aggregation
                        </label>
                        <select
                          className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                          value={measure.aggregation}
                          onChange={(event) =>
                            updateMeasure(index, 'aggregation', event.target.value)
                          }
                        >
                          {['SUM', 'COUNT', 'AVG', 'MIN', 'MAX'].map((option) => (
                            <option key={option} value={option}>
                              {option}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label htmlFor={`measure-description-${index}`} className="text-xs font-semibold uppercase text-muted-foreground">
                          Description
                        </label>
                        <input
                          id={`measure-description-${index}`}
                          className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                          value={measure.description ?? ''}
                          onChange={(event) =>
                            updateMeasure(index, 'description', event.target.value)
                          }
                          placeholder="Optional notes"
                        />
                      </div>
                    </div>
                    {builderState.measures.length > 1 && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="mt-3 text-destructive"
                        onClick={() => removeMeasure(index)}
                      >
                        <Trash2 className="h-4 w-4" /> Remove measure
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-lg border bg-background/20 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-lg font-semibold">Dimensions</p>
                <Button type="button" variant="outline" size="sm" onClick={addDimension}>
                  <Plus className="h-4 w-4" /> Add dimension
                </Button>
              </div>

              {/* Available Columns Section for Dimensions */}
              {availableColumns.length > 0 && (
                <div className="mt-4 rounded-md border border-primary/20 bg-primary/5 p-3">
                  <p className="mb-2 text-xs font-semibold uppercase text-muted-foreground">
                    Available Columns (click to add as dimension attribute)
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {availableColumns.map((column) => (
                      <button
                        key={column.name}
                        type="button"
                        onClick={() => {
                          // Check if we have any dimensions, if not create one first
                          if (builderState.dimensions.length === 0) {
                            // Create a new dimension with this column as an attribute
                            const newDimension = {
                              name: `${column.name}_dim`,
                              source_view: builderState.factSource,
                              key_column: column.name,
                              description: `Dimension for ${column.name}`,
                              attributes: [
                                {
                                  name: column.name,
                                  source_column: column.name,
                                  data_type: column.type,
                                  description: `${column.name} attribute`
                                }
                              ]
                            }
                            setBuilderState(prev => ({
                              ...prev,
                              dimensions: [newDimension]
                            }))
                          } else {
                            // Add attribute to the first dimension
                            setBuilderState(prev => ({
                              ...prev,
                              dimensions: prev.dimensions.map((dim, idx) =>
                                idx === 0 ? {
                                  ...dim,
                                  attributes: [...dim.attributes, {
                                    name: column.name,
                                    source_column: column.name,
                                    data_type: column.type,
                                    description: `${column.name} attribute`
                                  }]
                                } : dim
                              )
                            }))
                          }
                        }}
                        className="inline-flex items-center gap-1.5 rounded-full border border-primary/30 bg-background px-3 py-1 text-xs font-medium text-foreground hover:bg-primary/10 hover:border-primary transition-colors"
                        title={`${column.name} (${column.type})`}
                      >
                        <Database className="h-3 w-3" />
                        {column.name}
                        <span className="text-muted-foreground">({column.type})</span>
                      </button>
                    ))}
                  </div>
                </div>
              )}
              <div className="mt-4 space-y-4">
                {builderState.dimensions.map((dimension, dimensionIndex) => (
                  <div key={`dimension-${dimensionIndex}`} className="space-y-4 rounded-md border bg-background/60 p-4">
                    <div className="grid gap-4 md:grid-cols-3">
                      <div>
                        <label htmlFor={`dimension-name-${dimensionIndex}`} className="text-xs font-semibold uppercase text-muted-foreground">
                          Name
                        </label>
                        <input
                          id={`dimension-name-${dimensionIndex}`}
                          className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                          value={dimension.name}
                          onChange={(event) =>
                            updateDimension(dimensionIndex, 'name', event.target.value)
                          }
                          placeholder="customer_dim"
                        />
                      </div>
                      <div>
                        <label htmlFor={`dimension-source-view-${dimensionIndex}`} className="text-xs font-semibold uppercase text-muted-foreground">
                          Source view
                        </label>
                        <input
                          id={`dimension-source-view-${dimensionIndex}`}
                          className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                          value={dimension.source_view}
                          onChange={(event) =>
                            updateDimension(dimensionIndex, 'source_view', event.target.value)
                          }
                          placeholder="global_customers_fusion"
                        />
                      </div>
                      <div>
                        <label htmlFor={`dimension-key-column-${dimensionIndex}`} className="text-xs font-semibold uppercase text-muted-foreground">
                          Key column
                        </label>
                        <input
                          id={`dimension-key-column-${dimensionIndex}`}
                          className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                          value={dimension.key_column}
                          onChange={(event) =>
                            updateDimension(dimensionIndex, 'key_column', event.target.value)
                          }
                          placeholder="customer_id"
                        />
                      </div>
                    </div>
                    <div>
                      <label htmlFor={`dimension-description-${dimensionIndex}`} className="text-xs font-semibold uppercase text-muted-foreground">
                        Description
                      </label>
                      <input
                        id={`dimension-description-${dimensionIndex}`}
                        className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                        value={dimension.description ?? ''}
                        onChange={(event) =>
                          updateDimension(dimensionIndex, 'description', event.target.value)
                        }
                        placeholder="Optional notes"
                      />
                    </div>

                    <div className="rounded-md border bg-background/30 p-3">
                      <div className="flex items-center justify-between">
                        <p className="text-sm font-semibold">Attributes</p>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => addAttribute(dimensionIndex)}
                        >
                          <Plus className="h-4 w-4" /> Add attribute
                        </Button>
                      </div>
                      <div className="mt-3 space-y-3">
                        <div className="grid gap-3 md:grid-cols-4 text-xs font-semibold uppercase text-muted-foreground px-1">
                          <div>Name</div>
                          <div>Source Column</div>
                          <div>Data Type</div>
                          <div>Description</div>
                        </div>
                        {dimension.attributes.map((attribute, attributeIndex) => (
                          <div
                            key={`dimension-${dimensionIndex}-attribute-${attributeIndex}`}
                            className="grid gap-3 md:grid-cols-4"
                          >
                            <input
                              className="rounded-md border border-input bg-background px-3 py-2 text-sm"
                              value={attribute.name}
                              onChange={(event) =>
                                updateAttribute(
                                  dimensionIndex,
                                  attributeIndex,
                                  'name',
                                  event.target.value,
                                )
                              }
                              placeholder="customer_name"
                            />
                            <input
                              className="rounded-md border border-input bg-background px-3 py-2 text-sm"
                              value={attribute.source_column}
                              onChange={(event) =>
                                updateAttribute(
                                  dimensionIndex,
                                  attributeIndex,
                                  'source_column',
                                  event.target.value,
                                )
                              }
                              placeholder="name"
                            />
                            <select
                              className="rounded-md border border-input bg-background px-3 py-2 text-sm"
                              value={attribute.data_type}
                              onChange={(event) =>
                                updateAttribute(
                                  dimensionIndex,
                                  attributeIndex,
                                  'data_type',
                                  event.target.value,
                                )
                              }
                            >
                              {['VARCHAR', 'INTEGER', 'BIGINT', 'DOUBLE', 'DATE', 'TIMESTAMP'].map(
                                (option) => (
                                  <option key={option} value={option}>
                                    {option}
                                  </option>
                                ),
                              )}
                            </select>
                            <div className="flex items-center gap-2">
                              <input
                                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                                value={attribute.description ?? ''}
                                onChange={(event) =>
                                  updateAttribute(
                                    dimensionIndex,
                                    attributeIndex,
                                    'description',
                                    event.target.value,
                                  )
                                }
                                placeholder="Description"
                              />
                              {dimension.attributes.length > 1 && (
                                <Button
                                  type="button"
                                  variant="ghost"
                                  size="icon"
                                  className="text-destructive"
                                  onClick={() => removeAttribute(dimensionIndex, attributeIndex)}
                                >
                                  <Trash2 className="h-4 w-4" />
                                </Button>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    {builderState.dimensions.length > 1 && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="text-destructive"
                        onClick={() => removeDimension(dimensionIndex)}
                      >
                        <Trash2 className="h-4 w-4" /> Remove dimension
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {builderError && (
              <div className="flex items-center gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
                <AlertCircle className="h-4 w-4" />
                <span>{builderError}</span>
              </div>
            )}

            {previewJson && (
              <div className="rounded-lg border bg-muted/30 p-4">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-semibold">Request preview</p>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => handleCopySql(previewJson)}
                  >
                    <Copy className="h-4 w-4" /> Copy JSON
                  </Button>
                </div>
                <pre className="mt-3 max-h-80 overflow-auto text-xs leading-relaxed">
                  {previewJson}
                </pre>
              </div>
            )}

            <div className="flex flex-wrap gap-3">
              <Button type="submit" disabled={createMutation.isPending} className="gap-2">
                {createMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Plus className="h-4 w-4" />
                )}
                Save star schema
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={resetBuilder}
                disabled={createMutation.isPending}
              >
                Reset
              </Button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}
