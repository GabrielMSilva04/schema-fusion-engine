import { Activity, Database, GitMerge, Zap } from 'lucide-react'
import { StatCard } from '@/components/stat-card'
import {
  useCacheStats,
  useConnectors,
  useFusionViews,
  useHealth,
  useRecentEvents,
} from '@/api/queries'
import type { ActivityEvent } from '@/types/events'
import type { ConnectorInfo } from '@/types/api'

export function Dashboard() {
  const { data: health, isLoading: healthLoading } = useHealth()
  const { data: connectors, isLoading: connectorsLoading } = useConnectors()
  const { data: views, isLoading: viewsLoading } = useFusionViews()
  const { data: cacheStats, isLoading: cacheLoading } = useCacheStats()
  const {
    data: recentEvents,
    isLoading: eventsLoading,
    isError: eventsError,
  } = useRecentEvents(10)

  const activeConnectors =
    connectors?.filter((c: ConnectorInfo) => c.status === 'enabled').length ?? 0
  const fusionViewCount = views?.length ?? 0
  const cacheHitRate =
    typeof cacheStats?.hit_rate === 'number'
      ? cacheStats.hit_rate.toFixed(1)
      : '0.0'

  // Filter out system/automated events from activity log
  const filteredEvents = recentEvents?.filter(
    (event: ActivityEvent) =>
      // Exclude cache statistics polling events
      event.type !== 'cache_stats_retrieved' &&
      // Could add more filters here for other automated events
      !event.message?.includes('Cache statistics retrieved')
  ) ?? []

  // Use actual query statistics from backend health endpoint
  // This gives us the real query count, not just cache stats
  // TODO: Backend needs to expose total_queries in stats endpoint
  const totalQueries =
    (cacheStats?.query_cache_hits ?? 0) + (cacheStats?.query_cache_misses ?? 0)

  const healthyStatuses = new Set(['ok', 'healthy', 'ready'])
  const isApiHealthy = health?.status ? healthyStatuses.has(health.status) : false
  const apiStatusLabel = (() => {
    if (!health?.status) return 'Unknown'
    if (healthyStatuses.has(health.status)) return 'Healthy'
    return health.status.charAt(0).toUpperCase() + health.status.slice(1)
  })()

  return (
    <div className="container mx-auto p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          Overview of your SchemaFusion Engine
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Active Connectors"
          value={activeConnectors}
          icon={<Database className="h-5 w-5" />}
          loading={connectorsLoading}
        />

        <StatCard
          title="Fusion Views"
          value={fusionViewCount}
          icon={<GitMerge className="h-5 w-5" />}
          loading={viewsLoading}
        />

        <StatCard
          title="Total Queries"
          value={totalQueries}
          icon={<Activity className="h-5 w-5" />}
          loading={cacheLoading}
        />

        <StatCard
          title="Cache Hit Rate"
          value={`${cacheHitRate}%`}
          icon={<Zap className="h-5 w-5" />}
          loading={cacheLoading}
        />
      </div>

      {/* System Status */}
      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-xl font-semibold">System Status</h2>
          {healthLoading ? (
            <div className="space-y-2">
              <div className="h-6 w-full animate-pulse rounded bg-muted" />
              <div className="h-6 w-full animate-pulse rounded bg-muted" />
            </div>
          ) : (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">API Status</span>
                <span className="flex items-center gap-2 text-sm font-medium">
                  <span
                    className={
                      `h-2 w-2 rounded-full ${isApiHealthy ? 'bg-green-500' : 'bg-yellow-500'
                      }`
                    }
                  />
                  {apiStatusLabel}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">Version</span>
                <span className="text-sm font-medium">
                  {health?.version ?? '0.14.0'}
                </span>
              </div>
            </div>
          )}
        </div>

        <div className="rounded-lg border bg-card p-6">
          <h2 className="mb-4 text-xl font-semibold">Cache Statistics</h2>
          {cacheLoading ? (
            <div className="space-y-2">
              <div className="h-6 w-full animate-pulse rounded bg-muted" />
              <div className="h-6 w-full animate-pulse rounded bg-muted" />
            </div>
          ) : (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">Cache Hits</span>
                <span className="text-sm font-medium">
                  {cacheStats?.query_cache_hits?.toLocaleString() ?? 0}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">Cache Misses</span>
                <span className="text-sm font-medium">
                  {cacheStats?.query_cache_misses?.toLocaleString() ?? 0}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">Cache Size</span>
                <span className="text-sm font-medium">
                  {cacheStats?.query_cache_size?.toLocaleString() ?? 0} entries
                </span>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Recent Activity */}
      <div className="mt-8 rounded-lg border bg-card p-6">
        <h2 className="mb-4 text-xl font-semibold">Recent Activity</h2>
        {eventsLoading ? (
          <div className="space-y-2">
            <div className="h-6 w-full animate-pulse rounded bg-muted" />
            <div className="h-6 w-full animate-pulse rounded bg-muted" />
            <div className="h-6 w-full animate-pulse rounded bg-muted" />
          </div>
        ) : eventsError ? (
          <p className="text-sm text-red-500">
            Unable to load recent activity. Check API logs.
          </p>
        ) : !filteredEvents || filteredEvents.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No recent activity yet. Run a query, manage connectors, or create a
            fusion view to see events here.
          </p>
        ) : (
          <ul className="space-y-2 text-sm">
            {filteredEvents.map((event: ActivityEvent, index: number) => (
              <li
                key={`${event.timestamp}-${event.type}-${index}`}
                className="flex items-start justify-between rounded-md bg-muted/40 px-3 py-2"
              >
                <div className="mr-4 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="inline-flex h-5 items-center rounded-full bg-secondary px-2 text-xs font-medium capitalize">
                      {event.category}
                    </span>
                    <span className="text-xs text-muted-foreground">
                      {new Date(event.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                  <div className="mt-1 font-medium">{event.message}</div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
