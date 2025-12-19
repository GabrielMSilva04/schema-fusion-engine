import { useEffect, useMemo, useState } from 'react'
import { AlertCircle, Loader2, Plug, Settings2, RefreshCw, Wifi } from 'lucide-react'
import {
  useConnectors,
  useConnectorConfig,
  useDisableConnector,
  useEnableConnector,
  useValidateConnectors,
  useUpdateConnector,
  useRestartTrino,
  useTestService,
} from '@/api/queries'
import type { ConnectorInfo } from '@/types/api'
import { Button } from '@/components/ui/button'

type FeedbackState = {
  type: 'success' | 'error'
  message: string
}

const formatConnectorName = (name: string) =>
  name
    .split(/[-_]/)
    .map((segment) => segment.charAt(0).toUpperCase() + segment.slice(1))
    .join(' ')

const formatTimestamp = (timestamp?: string | null) => {
  if (!timestamp) return null
  const parsed = new Date(timestamp)
  if (Number.isNaN(parsed.getTime())) return null
  return parsed.toLocaleString()
}

const formatActionLabel = (action?: string | null) => {
  if (!action) return ''
  return action.charAt(0).toUpperCase() + action.slice(1)
}

const statusBadge = (connector: ConnectorInfo) => {
  const themes: Record<ConnectorInfo['status'], { label: string; className: string }> = {
    enabled: {
      label: 'Enabled',
      className: 'bg-emerald-500/15 text-emerald-300',
    },
    disabled: {
      label: 'Disabled',
      className: 'bg-muted text-muted-foreground',
    },
    pending: {
      label: connector.pending_action
        ? `Pending (${formatActionLabel(connector.pending_action)})`
        : 'Pending validation',
      className: 'bg-amber-500/15 text-amber-300',
    },
    error: {
      label: 'Validation failed',
      className: 'bg-destructive/15 text-destructive',
    },
  }

  const theme = themes[connector.status] ?? themes.disabled
  return (
    <span
      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-semibold ${theme.className}`}
    >
      {theme.label}
    </span>
  )
}

const templateBadge = (connector: ConnectorInfo) => {
  if (connector.required) {
    return <span className="text-xs font-medium text-amber-400">Required</span>
  }
  return (
    <span className="text-xs text-muted-foreground">
      {connector.has_template ? 'Template available' : 'Template missing'}
    </span>
  )
}

export function Connectors() {
  const { data: connectors, isLoading, error } = useConnectors()
  const [selectedConnector, setSelectedConnector] = useState<string | null>(null)
  const [formValues, setFormValues] = useState<Record<string, string>>({})
  const [feedback, setFeedback] = useState<FeedbackState | null>(null)
  const [autoValidated, setAutoValidated] = useState(false)

  const selectedConnectorSummary = useMemo(
    () => connectors?.find((connector) => connector.name === selectedConnector) ?? null,
    [connectors, selectedConnector],
  )
  const selectedConnectorLastValidated = selectedConnectorSummary
    ? formatTimestamp(selectedConnectorSummary.last_validated_at)
    : null

  const { data: connectorConfig, isFetching: configLoading } = useConnectorConfig(selectedConnector)
  const enableMutation = useEnableConnector()
  const updateMutation = useUpdateConnector()
  const disableMutation = useDisableConnector()
  const validateMutation = useValidateConnectors()
  const restartTrinoMutation = useRestartTrino()
  const testServiceMutation = useTestService()

  useEffect(() => {
    if (connectorConfig) {
      setFormValues({ ...connectorConfig.properties })
    } else {
      setFormValues({})
    }
  }, [connectorConfig?.name, connectorConfig?.enabled, connectorConfig])

  useEffect(() => {
    if (!selectedConnector && connectors && connectors.length > 0) {
      setSelectedConnector(connectors[0].name)
    }
  }, [connectors, selectedConnector])

  // Run a silent validation once after load when connectors are still pending/error
  useEffect(() => {
    if (autoValidated || !connectors || connectors.length === 0) {
      return
    }

    const needsAutoValidation = connectors.some((connector) =>
      ['pending', 'error'].includes(connector.status),
    )

    if (!needsAutoValidation) {
      return
    }

    setAutoValidated(true)
    ;(async () => {
      try {
        await validateMutation.mutateAsync()
      } catch (err) {
        console.error('Automatic connector validation failed', err)
      }
    })()
  }, [autoValidated, connectors, validateMutation])

  const handlePropertyChange = (key: string, value: string) => {
    setFormValues((prev) => ({ ...prev, [key]: value }))
  }

  const handleManageConnector = (name: string) => {
    setSelectedConnector(name)
    setFeedback(null)
  }

  const runWithFeedback = async (action: () => Promise<unknown>, successMessage: string) => {
    try {
      await action()
      setFeedback({ type: 'success', message: successMessage })
    } catch (err) {
      const fallback = err instanceof Error ? err.message : 'Unexpected error'
      setFeedback({ type: 'error', message: fallback })
    }
  }

  const handleSave = async () => {
    if (!selectedConnector || !connectorConfig) return
    const properties = formValues
    const isEnabled = connectorConfig.enabled
    const successMessage = isEnabled
      ? 'Connector updated. Restart Trino to apply changes.'
      : 'Connector enabled. Restart Trino to load it in Trino.'
    await runWithFeedback(async () => {
      if (isEnabled) {
        await updateMutation.mutateAsync({ connectorName: selectedConnector, properties })
      } else {
        await enableMutation.mutateAsync({ connectorName: selectedConnector, properties })
      }
    }, successMessage)
  }

  const handleDisable = async () => {
    if (!selectedConnector) return
    await runWithFeedback(async () => {
      await disableMutation.mutateAsync({ connectorName: selectedConnector })
    }, 'Connector disabled. Restart Trino to unload it.')
  }

  const saving = enableMutation.isPending || updateMutation.isPending
  const disabling = disableMutation.isPending
  const testingService = testServiceMutation.isPending

  const handleTestService = async () => {
    if (!selectedConnector || !connectorConfig) return
    try {
      const result = await testServiceMutation.mutateAsync({
        connectorName: selectedConnector,
        properties: formValues,
      })
      if (result.success) {
        setFeedback({
          type: 'success',
          message: result.message || `Service '${selectedConnector}' is reachable and accessible`,
        })
      } else {
        setFeedback({
          type: 'error',
          message: result.error || result.message || 'Service connectivity test failed',
        })
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to test service connectivity'
      setFeedback({ type: 'error', message: errorMessage })
    }
  }

  if (error) {
    const message = error instanceof Error ? error.message : 'Unable to load connectors'
    return (
      <div className="container mx-auto p-8">
        <div className="flex items-center gap-3 rounded-md border border-destructive/40 bg-destructive/10 p-4 text-destructive">
          <AlertCircle className="h-5 w-5" />
          <div>
            <h2 className="font-semibold">Failed to load connectors</h2>
            <p className="text-sm opacity-90">{message}</p>
          </div>
        </div>
      </div>
    )
  }

  const handleRestartTrino = async () => {
    try {
      await restartTrinoMutation.mutateAsync()
      setFeedback({
        type: 'success',
        message: 'Trino restart initiated. Connectors will be reloaded shortly.',
      })
      // Auto-validate after a delay to check connector status
      setTimeout(() => {
        validateMutation.mutate()
      }, 5000)
    } catch (err) {
      setFeedback({
        type: 'error',
        message: err instanceof Error ? err.message : 'Failed to restart Trino',
      })
    }
  }

  return (
    <div className="container mx-auto p-8">
        <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold">Connectors</h1>
          <p className="text-muted-foreground">
            Enable, disable, and configure Trino connectors that power SchemaFusion
          </p>
        </div>
        <Button
          onClick={handleRestartTrino}
          disabled={restartTrinoMutation.isPending}
          variant="outline"
          className="gap-2"
        >
          {restartTrinoMutation.isPending ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Restarting...
            </>
          ) : (
            <>
              <RefreshCw className="h-4 w-4" />
              Restart Trino
            </>
          )}
        </Button>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {isLoading &&
          Array.from({ length: 4 }).map((_, index) => (
            <div key={`connector-skeleton-${index}`} className="rounded-lg border bg-card p-5">
              <div className="h-6 w-1/3 animate-pulse rounded bg-muted" />
              <div className="mt-3 h-4 w-2/3 animate-pulse rounded bg-muted" />
              <div className="mt-6 h-10 w-24 animate-pulse rounded bg-muted" />
            </div>
          ))}

        {!isLoading && connectors?.map((connector) => (
          <div
            key={connector.name}
            className={`rounded-lg border bg-card p-5 transition-shadow hover:shadow-md ${
              connector.name === selectedConnector ? 'border-primary/70 shadow-lg' : ''
            }`}
          >
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <Plug className="h-4 w-4 text-muted-foreground" />
                  <h2 className="text-lg font-semibold">
                    {formatConnectorName(connector.name)}
                  </h2>
                </div>
                <p className="mt-2 text-sm text-muted-foreground">
                  {connector.description || 'Connector description not available.'}
                </p>
              </div>
              {statusBadge(connector)}
            </div>
            <div className="mt-4 flex items-center justify-between text-xs">
              {templateBadge(connector)}
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleManageConnector(connector.name)}
              >
                Manage
              </Button>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-10 rounded-lg border bg-card p-6">
        {!selectedConnectorSummary && (
          <div className="flex items-center gap-3 text-muted-foreground">
            <Settings2 className="h-5 w-5" />
            <p>Select a connector above to view and edit its configuration.</p>
          </div>
        )}

        {selectedConnectorSummary && (
          <div>
            <div className="flex flex-col gap-2 border-b pb-4 md:flex-row md:items-center md:justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-2xl font-semibold">
                    {formatConnectorName(selectedConnectorSummary.name)}
                  </h2>
                  {statusBadge(selectedConnectorSummary)}
                </div>
                <p className="text-sm text-muted-foreground">
                  {selectedConnectorSummary.description}
                </p>
              </div>
              <div className="text-xs text-muted-foreground">
                {selectedConnectorLastValidated
                  ? `Last validated ${selectedConnectorLastValidated}. Restart the Trino container before applying new changes.`
                  : 'Restart the Trino container and validate to finalize pending changes.'}
              </div>
            </div>

            {['pending', 'error'].includes(selectedConnectorSummary.status) && (
              <div
                className={`mt-4 rounded-md border px-3 py-2 text-sm ${
                  selectedConnectorSummary.status === 'error'
                    ? 'border-destructive/40 bg-destructive/10 text-destructive'
                    : 'border-amber-500/40 bg-amber-500/10 text-amber-200'
                }`}
              >
                {selectedConnectorSummary.status === 'pending'
                  ? 'Changes are pending a Trino restart. Restart the container, then run validation to activate the connector.'
                  : 'Validation failed. Fix the issues below and validate again.'}
              </div>
            )}

            {selectedConnectorSummary.status_message && (
              <p className="mt-2 text-sm text-muted-foreground">
                {selectedConnectorSummary.status_message}
              </p>
            )}

            {selectedConnectorSummary.pending_action && (
              <p className="text-xs text-muted-foreground">
                Pending action: {formatActionLabel(selectedConnectorSummary.pending_action)}
              </p>
            )}

            {configLoading && (
              <div className="flex items-center gap-2 py-8 text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" />
                Loading connector configuration...
              </div>
            )}

            {!configLoading && connectorConfig && (
              <div className="mt-6 space-y-4">
                {Object.entries(formValues).map(([key, value]) => (
                  <div key={key}>
                    <label className="text-sm font-medium text-foreground" htmlFor={key}>
                      {key}
                    </label>
                    <input
                      id={key}
                      className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                      type="text"
                      value={value ?? ''}
                      onChange={(event) => handlePropertyChange(key, event.target.value)}
                    />
                  </div>
                ))}

                {Object.keys(formValues).length === 0 && (
                  <p className="text-sm text-muted-foreground">
                    This connector does not expose configurable properties.
                  </p>
                )}

                {feedback && (
                  <div
                    className={`rounded-md border px-3 py-2 text-sm ${
                      feedback.type === 'success'
                        ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                        : 'border-destructive/40 bg-destructive/10 text-destructive'
                    }`}
                  >
                    {feedback.message}
                  </div>
                )}

                <div className="flex flex-col gap-3 pt-2 sm:flex-row sm:justify-end">
                  {connectorConfig.enabled && !selectedConnectorSummary.required && (
                    <Button
                      variant="outline"
                      disabled={disabling}
                      onClick={handleDisable}
                    >
                      {disabling ? (
                        <span className="flex items-center gap-2">
                          <Loader2 className="h-4 w-4 animate-spin" />
                          Disabling...
                        </span>
                      ) : (
                        'Disable Connector'
                      )}
                    </Button>
                  )}
                  <Button
                    onClick={handleTestService}
                    disabled={testingService || configLoading || !connectorConfig}
                    variant="outline"
                    className="gap-2"
                  >
                    {testingService ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Testing...
                      </>
                    ) : (
                      <>
                        <Wifi className="h-4 w-4" />
                        Test Connectivity
                      </>
                    )}
                  </Button>
                  <Button onClick={handleSave} disabled={saving || configLoading}>
                    {(() => {
                      if (saving) {
                        return (
                          <span className="flex items-center gap-2">
                            <Loader2 className="h-4 w-4 animate-spin" />
                            Saving...
                          </span>
                        )
                      }
                      return connectorConfig.enabled ? 'Save Changes' : 'Enable Connector'
                    })()}
                  </Button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
