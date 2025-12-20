import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Loader2,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Settings2,
  Sparkles,
  Database,
  Link2,
  Trash2,
  Play,
  BarChart3,
  Zap,
  Plus,
  X,
} from 'lucide-react'
import { DataSourceSelector } from '@/components/data-source-selector'
import { Button } from '@/components/ui/button'
import { Slider } from '@/components/ui/slider'
import { useMatchSchemas, useClearMatchCache } from '@/api/matching'
import type { MatchResponse, ColumnMatch } from '@/types/matching'
import { useTableInfo } from '@/api/discovery'
import { useMutation } from '@tanstack/react-query'
import type { AxiosError } from 'axios'
import { createFusionView } from '@/api/fusion'
import type { CreateViewRequest } from '@/types/fusion'
import type { ApiError } from '@/types/api'
import { useSettings } from '@/hooks/use-settings'

export function SchemaMatching() {
  const navigate = useNavigate()

  // Load user settings
  const { data: userSettings } = useSettings()

  // Source table state
  const [sourceCatalog, setSourceCatalog] = useState('')
  const [sourceSchema, setSourceSchema] = useState('')
  const [sourceTable, setSourceTable] = useState('')

  // Target table state
  const [targetCatalog, setTargetCatalog] = useState('')
  const [targetSchema, setTargetSchema] = useState('')
  const [targetTable, setTargetTable] = useState('')

  // Matching options - use settings defaults
  const [threshold, setThreshold] = useState(
    userSettings?.preferences?.default_threshold ?? 0.8
  )
  const [typeAware, setTypeAware] = useState(
    userSettings?.preferences?.type_aware_matching ?? true
  )
  const [autoDetectJoinKeys, setAutoDetectJoinKeys] = useState(
    userSettings?.preferences?.auto_detect_join_keys ?? true
  )
  const [instanceBased, setInstanceBased] = useState(
    userSettings?.preferences?.instance_based_matching ?? false
  )
  const [instanceSampleSize, setInstanceSampleSize] = useState(
    userSettings?.preferences?.default_sample_size ?? 1000
  )

  // Update defaults when settings change
  useEffect(() => {
    if (userSettings?.preferences) {
      setThreshold(userSettings.preferences.default_threshold)
      setTypeAware(userSettings.preferences.type_aware_matching)
      setAutoDetectJoinKeys(userSettings.preferences.auto_detect_join_keys)
      setInstanceBased(userSettings.preferences.instance_based_matching)
      setInstanceSampleSize(userSettings.preferences.default_sample_size)
    }
  }, [userSettings])

  // Results state
  const [matchResult, setMatchResult] = useState<MatchResponse | null>(null)
  const [selectedMatch, setSelectedMatch] = useState<ColumnMatch | null>(null)
  const [showCreateViewModal, setShowCreateViewModal] = useState(false)
  const [viewName, setViewName] = useState('')
  const [joinKeyA, setJoinKeyA] = useState('')
  const [joinKeyB, setJoinKeyB] = useState('')

  // API hooks
  const matchMutation = useMatchSchemas()
  const clearCacheMutation = useClearMatchCache()
  const createViewMutation = useMutation<
    Awaited<ReturnType<typeof createFusionView>>,
    AxiosError<ApiError>,
    CreateViewRequest
  >({
    mutationFn: createFusionView,
    onSuccess: () => {
      setShowCreateViewModal(false)
      setViewName('')
      setJoinKeyA('')
      setJoinKeyB('')
    },
  })

  // Fetch table info for display
  const { data: sourceTableInfo } = useTableInfo(sourceCatalog, sourceSchema, sourceTable, {
    enabled: !!sourceCatalog && !!sourceSchema && !!sourceTable,
  })
  const { data: targetTableInfo } = useTableInfo(targetCatalog, targetSchema, targetTable, {
    enabled: !!targetCatalog && !!targetSchema && !!targetTable,
  })

  const handleMatch = async () => {
    if (!sourceCatalog || !sourceSchema || !sourceTable || !targetCatalog || !targetSchema || !targetTable) {
      return
    }


    const result = await matchMutation.mutateAsync({
      source_catalog: sourceCatalog,
      source_schema: sourceSchema,
      source_table: sourceTable,
      target_catalog: targetCatalog,
      target_schema: targetSchema,
      target_table: targetTable,
      threshold,
      type_aware: typeAware,
      auto_detect_join_keys: autoDetectJoinKeys,
      instance_based: instanceBased,
      instance_sample_size: instanceSampleSize,
    })
    setMatchResult(result)
    setSelectedMatch(null)
  }

  const handleClearCache = async () => {
    await clearCacheMutation.mutateAsync()
  }

  const handleCreateFusionView = async () => {
    if (!matchResult || !viewName) return

    // Use detected join keys if available, otherwise use provided or defaults
    const detectedJoinKeys = matchResult.detected_join_keys
    const finalJoinKeyA = joinKeyA || (detectedJoinKeys ? Object.keys(detectedJoinKeys)[0] : 'id')
    // Determine join key B from detected join keys
    const getJoinKeyB = () => {
      if (!detectedJoinKeys) return 'id'
      if (finalJoinKeyA && detectedJoinKeys[finalJoinKeyA]) {
        return detectedJoinKeys[finalJoinKeyA]
      }
      return (Object.values(detectedJoinKeys)[0] as string) || 'id'
    }

    const finalJoinKeyB = getJoinKeyB()

    const request: CreateViewRequest = {
      view_name: viewName,
      source_a: {
        catalog: matchResult.source.catalog,
        schema: matchResult.source.schema,
        table: matchResult.source.table,
      },
      source_b: {
        catalog: matchResult.target.catalog,
        schema: matchResult.target.schema,
        table: matchResult.target.table,
      },
      matches: matchResult.matches.map((m) => ({
        source_col: m.source_col,
        target_col: m.target_col,
        confidence: m.confidence,
      })),
      join_key_a: finalJoinKeyA,
      join_key_b: finalJoinKeyB,
    }

    await createViewMutation.mutateAsync(request)
  }

  // Initialize join keys from detected keys when match result changes
  useEffect(() => {
    if (matchResult?.detected_join_keys && !joinKeyA && !joinKeyB) {
      const keys = Object.entries(matchResult.detected_join_keys)[0]
      if (keys) {
        setJoinKeyA(keys[0])
        setJoinKeyB(keys[1])
      }
    }
  }, [matchResult, joinKeyA, joinKeyB])

  const canMatch =
    sourceCatalog &&
    sourceSchema &&
    sourceTable &&
    targetCatalog &&
    targetSchema &&
    targetTable &&
    // Allow same catalog, just prevent exact same table
    !(sourceCatalog === targetCatalog && sourceSchema === targetSchema && sourceTable === targetTable)

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.9) return 'text-emerald-400'
    if (confidence >= 0.7) return 'text-yellow-400'
    return 'text-orange-400'
  }

  const getConfidenceBg = (confidence: number) => {
    if (confidence >= 0.9) return 'bg-emerald-500/20 border-emerald-500/40'
    if (confidence >= 0.7) return 'bg-yellow-500/20 border-yellow-500/40'
    return 'bg-orange-500/20 border-orange-500/40'
  }

  return (
    <div className="container mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3">
            <Sparkles className="h-8 w-8 text-purple-500" />
            Schema Matching
          </h1>
          <p className="text-muted-foreground mt-2">
            Automatically match and align schemas across different data sources using intelligent algorithms
          </p>
        </div>
        <Button
          variant="outline"
          onClick={handleClearCache}
          disabled={clearCacheMutation.isPending}
          className="gap-2"
        >
          {clearCacheMutation.isPending ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Trash2 className="h-4 w-4" />
          )}
          Clear Cache
        </Button>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Configuration */}
        <div className="lg:col-span-1 space-y-6">
          {/* Source Table */}
          <div className="bg-black/40 border border-white/20 rounded-lg p-4">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Database className="h-5 w-5 text-blue-400" />
              Source Table
            </h2>
            <DataSourceSelector
              catalog={sourceCatalog}
              schema={sourceSchema}
              table={sourceTable}
              onCatalogChange={setSourceCatalog}
              onSchemaChange={setSourceSchema}
              onTableChange={setSourceTable}
            />
          </div>

          {/* Target Table */}
          <div className="bg-black/40 border border-white/20 rounded-lg p-4">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Database className="h-5 w-5 text-purple-400" />
              Target Table
            </h2>
            <DataSourceSelector
              catalog={targetCatalog}
              schema={targetSchema}
              table={targetTable}
              onCatalogChange={setTargetCatalog}
              onSchemaChange={setTargetSchema}
              onTableChange={setTargetTable}
            />
          </div>

          {/* Matching Options */}
          <div className="bg-black/40 border border-white/20 rounded-lg p-4">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Settings2 className="h-5 w-5 text-gray-400" />
              Matching Options
            </h2>
            <div className="space-y-4">
              {/* Threshold Slider */}
              <div>
                <label className="block text-sm font-medium mb-2">
                  Confidence Threshold: {(threshold * 100).toFixed(0)}%
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={threshold}
                  onChange={(e) => setThreshold(Number.parseFloat(e.target.value))}
                  className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-500"
                />
                <div className="flex justify-between text-xs text-muted-foreground mt-1">
                  <span>0%</span>
                  <span>50%</span>
                  <span>100%</span>
                </div>
              </div>

              {/* Type Aware */}
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={typeAware}
                  onChange={(e) => setTypeAware(e.target.checked)}
                  className="rounded border-gray-600 bg-black/40 text-purple-500 focus:ring-purple-500"
                />
                <span className="text-sm">Type-aware matching</span>
              </label>

              {/* Auto-detect Join Keys */}
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={autoDetectJoinKeys}
                  onChange={(e) => setAutoDetectJoinKeys(e.target.checked)}
                  className="rounded border-gray-600 bg-black/40 text-purple-500 focus:ring-purple-500"
                />
                <span className="text-sm">Auto-detect join keys</span>
              </label>

              {/* Instance-based */}
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={instanceBased}
                  onChange={(e) => setInstanceBased(e.target.checked)}
                  className="rounded border-gray-600 bg-black/40 text-purple-500 focus:ring-purple-500"
                />
                <span className="text-sm">Instance-based matching</span>
              </label>

              {/* Instance Sample Size */}
              {instanceBased && (
                <div>
                  <label className="block text-sm font-medium mb-2">
                    Sample Size: {instanceSampleSize}
                  </label>
                  <input
                    type="range"
                    min="100"
                    max="10000"
                    step="100"
                    value={instanceSampleSize}
                    onChange={(e) => setInstanceSampleSize(Number.parseInt(e.target.value, 10))}
                    className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-500"
                  />
                </div>
              )}
            </div>
          </div>

          {/* Match Button */}
          <Button
            onClick={handleMatch}
            disabled={!canMatch || matchMutation.isPending}
            className="w-full gap-2"
            size="lg"
          >
            {matchMutation.isPending ? (
              <>
                <Loader2 className="h-5 w-5 animate-spin" />
                Matching...
              </>
            ) : (
              <>
                <Play className="h-5 w-5" />
                Match Schemas
              </>
            )}
          </Button>

          {/* Error Display */}
          {matchMutation.isError && (
            <div className="bg-destructive/10 border border-destructive/40 rounded-lg p-4 flex items-start gap-3">
              <AlertCircle className="h-5 w-5 text-destructive flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="text-sm font-medium text-destructive">Matching Failed</p>
                <p className="text-xs text-muted-foreground mt-1">
                  {(matchMutation.error?.response?.data as { detail?: string })?.detail ||
                    matchMutation.error?.message ||
                    'An error occurred during matching'}
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Results */}
        <div className="lg:col-span-2 space-y-6">
          {matchResult ? (
            <>
              {/* Match Summary */}
              <div className="bg-black/40 border border-white/20 rounded-lg p-6">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-xl font-semibold flex items-center gap-2">
                    <BarChart3 className="h-6 w-6 text-purple-400" />
                    Match Results
                  </h2>
                  <div className="flex items-center gap-4">
                    <div className="text-sm">
                      <span className="text-muted-foreground">Matches: </span>
                      <span className="font-semibold text-purple-400">{matchResult.match_count}</span>
                    </div>
                    <div className="text-sm">
                      <span className="text-muted-foreground">Threshold: </span>
                      <span className="font-semibold">{(threshold * 100).toFixed(0)}%</span>
                    </div>
                    <Button
                      onClick={() => {
                        navigate('/fusion', {
                          state: {
                            sourceTable: `${sourceCatalog}.${sourceSchema}.${sourceTable}`,
                            targetTable: `${targetCatalog}.${targetSchema}.${targetTable}`,
                            joinKeys: matchResult.detected_join_keys,
                            columnMatches: matchResult.matches,
                          },
                        })
                      }}
                      className="gap-2"
                    >
                      <Plus className="h-4 w-4" />
                      Create Fusion View
                    </Button>
                  </div>
                </div>

                {/* Detected Join Keys */}
                {matchResult.detected_join_keys && Object.keys(matchResult.detected_join_keys).length > 0 && (
                  <div className="mb-4 p-3 bg-purple-500/10 border border-purple-500/30 rounded-lg">
                    <p className="text-sm font-medium text-purple-300 mb-2 flex items-center gap-2">
                      <Link2 className="h-4 w-4" />
                      Detected Join Keys
                    </p>
                    <div className="space-y-1">
                      {Object.entries(matchResult.detected_join_keys).map(([source, target]) => (
                        <div key={source} className="text-xs text-muted-foreground">
                          <span className="text-blue-400">{source}</span>
                          <span className="mx-2">↔</span>
                          <span className="text-purple-400">{target}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Matches List */}
                {matchResult.matches.length > 0 ? (
                  <div className="space-y-2 max-h-96 overflow-y-auto">
                    {matchResult.matches.map((match) => (
                      <button
                        key={`${match.source_col}-${match.target_col}`}
                        onClick={() => setSelectedMatch(match)}
                        className={`w-full p-4 rounded-lg border transition-all text-left ${selectedMatch === match
                          ? 'border-purple-500 bg-purple-500/20'
                          : getConfidenceBg(match.confidence)
                          }`}
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex-1">
                            <div className="flex items-center gap-3">
                              <span className="font-medium text-blue-400">{match.source_col}</span>
                              <Link2 className="h-4 w-4 text-muted-foreground" />
                              <span className="font-medium text-purple-400">{match.target_col}</span>
                            </div>
                            {match.type_match !== undefined && (
                              <div className="mt-1 flex items-center gap-2 text-xs text-muted-foreground">
                                {match.type_match ? (
                                  <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                                ) : (
                                  <XCircle className="h-3 w-3 text-orange-400" />
                                )}
                                <span>Type match: {match.type_match ? 'Yes' : 'No'}</span>
                              </div>
                            )}
                          </div>
                          <div className="flex items-center gap-2">
                            <span className={`text-sm font-semibold ${getConfidenceColor(match.confidence)}`}>
                              {(match.confidence * 100).toFixed(1)}%
                            </span>
                          </div>
                        </div>
                      </button>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-8 text-muted-foreground">
                    <AlertCircle className="h-12 w-12 mx-auto mb-3 opacity-50" />
                    <p>No matches found above the threshold</p>
                    <p className="text-xs mt-1">Try lowering the threshold or enabling instance-based matching</p>
                  </div>
                )}
              </div>

              {/* Column Comparison */}
              {selectedMatch && (
                <div className="bg-black/40 border border-white/20 rounded-lg p-6">
                  <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                    <Zap className="h-5 w-5 text-yellow-400" />
                    Match Details
                  </h3>
                  <div className="grid grid-cols-2 gap-4">
                    {/* Source Column */}
                    <div className="p-4 bg-blue-500/10 border border-blue-500/30 rounded-lg">
                      <p className="text-sm font-medium text-blue-400 mb-2">Source Column</p>
                      <p className="text-lg font-semibold">{selectedMatch.source_col}</p>
                      {sourceTableInfo?.columns.find((c) => c.name === selectedMatch.source_col) && (
                        <p className="text-xs text-muted-foreground mt-1">
                          Type:{' '}
                          {
                            sourceTableInfo.columns.find((c) => c.name === selectedMatch.source_col)
                              ?.type
                          }
                        </p>
                      )}
                    </div>

                    {/* Target Column */}
                    <div className="p-4 bg-purple-500/10 border border-purple-500/30 rounded-lg">
                      <p className="text-sm font-medium text-purple-400 mb-2">Target Column</p>
                      <p className="text-lg font-semibold">{selectedMatch.target_col}</p>
                      {targetTableInfo?.columns.find((c) => c.name === selectedMatch.target_col) && (
                        <p className="text-xs text-muted-foreground mt-1">
                          Type:{' '}
                          {
                            targetTableInfo.columns.find((c) => c.name === selectedMatch.target_col)
                              ?.type
                          }
                        </p>
                      )}
                    </div>
                  </div>

                  {/* Confidence Score */}
                  <div className="mt-4 p-4 bg-gray-800/50 rounded-lg">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm font-medium">Confidence Score</span>
                      <span className={`text-lg font-bold ${getConfidenceColor(selectedMatch.confidence)}`}>
                        {(selectedMatch.confidence * 100).toFixed(2)}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-700 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full ${getConfidenceColor(selectedMatch.confidence)}`}
                        style={{ width: `${selectedMatch.confidence * 100}%` }}
                      />
                    </div>
                    {selectedMatch.similarity_score !== undefined && (
                      <p className="text-xs text-muted-foreground mt-2">
                        Similarity: {(selectedMatch.similarity_score * 100).toFixed(2)}%
                      </p>
                    )}
                  </div>
                </div>
              )}

              {/* Table Info Comparison */}
              <div className="grid grid-cols-2 gap-4">
                {/* Source Table Info */}
                <div className="bg-black/40 border border-white/20 rounded-lg p-4">
                  <h3 className="text-sm font-semibold mb-3 text-blue-400">Source Table</h3>
                  <p className="text-xs text-muted-foreground mb-2">
                    {matchResult.source.catalog}.{matchResult.source.schema}.{matchResult.source.table}
                  </p>
                  <div className="space-y-1">
                    <p className="text-xs text-muted-foreground">
                      Columns: <span className="text-white">{matchResult.source.columns.length}</span>
                    </p>
                    <div className="max-h-32 overflow-y-auto mt-2">
                      {matchResult.source.columns.map((col) => (
                        <div key={col.name} className="text-xs py-1">
                          <span className="text-white">{col.name}</span>
                          <span className="text-muted-foreground ml-2">({col.type})</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Target Table Info */}
                <div className="bg-black/40 border border-white/20 rounded-lg p-4">
                  <h3 className="text-sm font-semibold mb-3 text-purple-400">Target Table</h3>
                  <p className="text-xs text-muted-foreground mb-2">
                    {matchResult.target.catalog}.{matchResult.target.schema}.{matchResult.target.table}
                  </p>
                  <div className="space-y-1">
                    <p className="text-xs text-muted-foreground">
                      Columns: <span className="text-white">{matchResult.target.columns.length}</span>
                    </p>
                    <div className="max-h-32 overflow-y-auto mt-2">
                      {matchResult.target.columns.map((col) => (
                        <div key={col.name} className="text-xs py-1">
                          <span className="text-white">{col.name}</span>
                          <span className="text-muted-foreground ml-2">({col.type})</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="bg-black/40 border border-white/20 rounded-lg p-12 text-center">
              <Sparkles className="h-16 w-16 mx-auto mb-4 text-purple-400 opacity-50" />
              <h3 className="text-lg font-semibold mb-2">No Match Results</h3>
              <p className="text-muted-foreground text-sm">
                Select source and target tables, configure matching options, and click "Match Schemas" to
                find column relationships
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Create Fusion View Modal */}
      {showCreateViewModal && matchResult && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-gray-900 border border-white/20 rounded-lg p-6 max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-2xl font-semibold flex items-center gap-2">
                <Plus className="h-6 w-6 text-purple-400" />
                Create Fusion View from Matches
              </h2>
              <button
                onClick={() => setShowCreateViewModal(false)}
                className="text-muted-foreground hover:text-white transition-colors"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-4">
              {/* View Name */}
              <div>
                <label htmlFor="view-name" className="block text-sm font-medium mb-2">
                  View Name <span className="text-destructive">*</span>
                </label>
                <input
                  id="view-name"
                  type="text"
                  value={viewName}
                  onChange={(e) => setViewName(e.target.value)}
                  placeholder="e.g., unified_customers"
                  className="w-full px-3 py-2 bg-black/40 border border-white/20 rounded-md text-white placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent"
                />
              </div>

              {/* Join Keys */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label htmlFor="join-key-a" className="block text-sm font-medium mb-2">
                    Source Join Key
                  </label>
                  <input
                    id="join-key-a"
                    type="text"
                    value={joinKeyA}
                    onChange={(e) => setJoinKeyA(e.target.value)}
                    placeholder={
                      matchResult.detected_join_keys
                        ? Object.keys(matchResult.detected_join_keys)[0] || 'id'
                        : 'id'
                    }
                    className="w-full px-3 py-2 bg-black/40 border border-white/20 rounded-md text-white placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent"
                  />
                </div>
                <div>
                  <label htmlFor="join-key-b" className="block text-sm font-medium mb-2">
                    Target Join Key
                  </label>
                  <input
                    id="join-key-b"
                    type="text"
                    value={joinKeyB}
                    onChange={(e) => setJoinKeyB(e.target.value)}
                    placeholder={
                      matchResult.detected_join_keys
                        ? Object.values(matchResult.detected_join_keys)[0] || 'id'
                        : 'id'
                    }
                    className="w-full px-3 py-2 bg-black/40 border border-white/20 rounded-md text-white placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent"
                  />
                </div>
              </div>

              {/* Match Summary */}
              <div className="bg-black/40 border border-white/20 rounded-lg p-4">
                <p className="text-sm font-medium mb-2">Match Summary</p>
                <div className="text-xs text-muted-foreground space-y-1">
                  <p>
                    Source: {matchResult.source.catalog}.{matchResult.source.schema}.
                    {matchResult.source.table}
                  </p>
                  <p>
                    Target: {matchResult.target.catalog}.{matchResult.target.schema}.
                    {matchResult.target.table}
                  </p>
                  <p>Matches: {matchResult.match_count} columns</p>
                </div>
              </div>

              {/* Error Display */}
              {createViewMutation.isError && (
                <div className="bg-destructive/10 border border-destructive/40 rounded-lg p-4 flex items-start gap-3">
                  <AlertCircle className="h-5 w-5 text-destructive flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <p className="text-sm font-medium text-destructive">Failed to Create View</p>
                    <p className="text-xs text-muted-foreground mt-1">
                      {(createViewMutation.error?.response?.data as { detail?: string })?.detail ||
                        createViewMutation.error?.message ||
                        'An error occurred while creating the fusion view'}
                    </p>
                  </div>
                </div>
              )}

              {/* Success Display */}
              {createViewMutation.isSuccess && (
                <div className="bg-emerald-500/10 border border-emerald-500/40 rounded-lg p-4 flex items-start gap-3">
                  <CheckCircle2 className="h-5 w-5 text-emerald-400 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <p className="text-sm font-medium text-emerald-400">Fusion View Created</p>
                    <p className="text-xs text-muted-foreground mt-1">
                      The fusion view has been created successfully
                    </p>
                  </div>
                </div>
              )}

              {/* Actions */}
              <div className="flex justify-end gap-3 pt-4">
                <Button
                  variant="outline"
                  onClick={() => setShowCreateViewModal(false)}
                  disabled={createViewMutation.isPending}
                >
                  Cancel
                </Button>
                <Button
                  onClick={handleCreateFusionView}
                  disabled={!viewName || createViewMutation.isPending}
                  className="gap-2"
                >
                  {createViewMutation.isPending ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Creating...
                    </>
                  ) : (
                    <>
                      <Plus className="h-4 w-4" />
                      Create View
                    </>
                  )}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
