import { useState } from 'react'
import { Settings as SettingsIcon, Save, RotateCcw, Loader2, CheckCircle2, Database, Palette, Sliders } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Slider } from '@/components/ui/slider'
import { useSettings, useUpdateSettings, useResetSettings } from '@/hooks/use-settings'
import { useSystemInfo } from '@/hooks/use-system-info'
import type { Settings as SettingsType } from '@/types/settings'

export function Settings() {
  const [activeTab, setActiveTab] = useState<'preferences' | 'system' | 'connectors' | 'about'>('preferences')
  const [localSettings, setLocalSettings] = useState<SettingsType | null>(null)
  const [hasChanges, setHasChanges] = useState(false)

  const { data: settings, isLoading } = useSettings()
  const updateMutation = useUpdateSettings()
  const resetMutation = useResetSettings()

  // Initialize local settings when data loads
  if (settings && !localSettings) {
    setLocalSettings(settings)
  }

  const handleSettingChange = (category: keyof SettingsType, key: string, value: unknown) => {
    if (!localSettings) return

    setLocalSettings({
      ...localSettings,
      [category]: {
        ...localSettings[category],
        [key]: value,
      },
    })
    setHasChanges(true)
  }

  const handleSave = async () => {
    if (!localSettings) return
    await updateMutation.mutateAsync(localSettings)
    setHasChanges(false)
  }

  const handleReset = async () => {
    const defaults = await resetMutation.mutateAsync()
    setLocalSettings(defaults)
    setHasChanges(false)
  }

  if (isLoading || !localSettings) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader2 className="w-8 h-8 animate-spin text-purple-500" />
      </div>
    )
  }

  return (
    <div className="container mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3">
            <SettingsIcon className="w-8 h-8 text-purple-500" />
            Settings
          </h1>
          <p className="text-muted-foreground mt-1">
            Configure your preferences and system settings
          </p>
        </div>

        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={handleReset}
            disabled={resetMutation.isPending}
          >
            <RotateCcw className="w-4 h-4 mr-2" />
            Reset to Defaults
          </Button>
          <Button
            onClick={handleSave}
            disabled={!hasChanges || updateMutation.isPending}
            className="bg-purple-600 hover:bg-purple-700"
          >
            {updateMutation.isPending ? (
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
            ) : (
              <Save className="w-4 h-4 mr-2" />
            )}
            Save Changes
          </Button>
        </div>
      </div>

      {/* Success Message */}
      {updateMutation.isSuccess && (
        <div className="bg-emerald-500/20 border border-emerald-500/50 rounded-lg p-4 flex items-center gap-3">
          <CheckCircle2 className="w-5 h-5 text-emerald-400" />
          <span className="text-emerald-400">Settings saved successfully!</span>
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-border">
        <div className="flex gap-6">
          {[
            { id: 'preferences', label: 'Preferences', icon: Sliders },
            { id: 'system', label: 'System', icon: Database },
            { id: 'connectors', label: 'Connectors', icon: Database },
            { id: 'about', label: 'About', icon: Palette },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-colors ${activeTab === tab.id
                ? 'border-purple-500 text-purple-400'
                : 'border-transparent text-muted-foreground hover:text-foreground'
                }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab Content */}
      <div className="space-y-6">
        {activeTab === 'preferences' && (
          <PreferencesTab settings={localSettings} onChange={handleSettingChange} />
        )}
        {activeTab === 'system' && (
          <SystemTab settings={localSettings} onChange={handleSettingChange} />
        )}
        {activeTab === 'connectors' && <ConnectorsTab />}
        {activeTab === 'about' && <AboutTab />}
      </div>
    </div>
  )
}

// Preferences Tab Component
function PreferencesTab({
  settings,
  onChange,
}: {
  readonly settings: SettingsType
  readonly onChange: (category: keyof SettingsType, key: string, value: unknown) => void
}) {
  return (
    <div className="space-y-6">
      <SettingSection title="Matching Defaults" description="Default values for schema matching operations">
        <SettingItem
          label="Default Confidence Threshold"
          description="Minimum confidence score for schema matches"
        >
          <div className="space-y-2">
            <Slider
              min={0}
              max={1}
              step={0.05}
              value={settings.preferences.default_threshold}
              onChange={(value) => onChange('preferences', 'default_threshold', value)}
            />
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">0%</span>
              <span className="text-purple-400 font-medium">
                {(settings.preferences.default_threshold * 100).toFixed(0)}%
              </span>
              <span className="text-muted-foreground">100%</span>
            </div>
          </div>
        </SettingItem>

        <SettingItem
          label="Default Sample Size"
          description="Number of rows to sample for instance-based matching"
        >
          <div className="space-y-2">
            <Slider
              min={100}
              max={10000}
              step={100}
              value={settings.preferences.default_sample_size}
              onChange={(value) => onChange('preferences', 'default_sample_size', Math.round(value))}
            />
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">100</span>
              <span className="text-purple-400 font-medium">
                {settings.preferences.default_sample_size.toLocaleString()}
              </span>
              <span className="text-muted-foreground">10,000</span>
            </div>
          </div>
        </SettingItem>

        <SettingItem
          label="Auto-detect Join Keys"
          description="Automatically detect potential join keys between tables"
        >
          <ToggleSwitch
            checked={settings.preferences.auto_detect_join_keys}
            onChange={(checked) => onChange('preferences', 'auto_detect_join_keys', checked)}
          />
        </SettingItem>

        <SettingItem
          label="Type-aware Matching"
          description="Consider column data types when matching schemas"
        >
          <ToggleSwitch
            checked={settings.preferences.type_aware_matching}
            onChange={(checked) => onChange('preferences', 'type_aware_matching', checked)}
          />
        </SettingItem>

        <SettingItem
          label="Instance-based Matching"
          description="Use actual data values to improve matching accuracy"
        >
          <ToggleSwitch
            checked={settings.preferences.instance_based_matching}
            onChange={(checked) => onChange('preferences', 'instance_based_matching', checked)}
          />
        </SettingItem>
      </SettingSection>
    </div>
  )
}

// System Tab Component
function SystemTab({
  settings,
  onChange,
}: {
  readonly settings: SettingsType
  readonly onChange: (category: keyof SettingsType, key: string, value: unknown) => void
}) {
  return (
    <div className="space-y-6">
      <SettingSection title="Cache Configuration" description="Manage caching behavior">
        <SettingItem label="Enable Caching" description="Cache query results and schema information">
          <ToggleSwitch
            checked={settings.system.cache_enabled}
            onChange={(checked) => onChange('system', 'cache_enabled', checked)}
          />
        </SettingItem>

        <SettingItem
          label="Cache TTL (seconds)"
          description="How long to keep cached data before refreshing"
        >
          <div className="space-y-2">
            <Slider
              min={60}
              max={86400}
              step={60}
              value={settings.system.cache_ttl}
              onChange={(value) => onChange('system', 'cache_ttl', Math.round(value))}
              disabled={!settings.system.cache_enabled}
            />
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">1 min</span>
              <span className="text-purple-400 font-medium">
                {settings.system.cache_ttl < 3600
                  ? `${Math.round(settings.system.cache_ttl / 60)} min`
                  : `${Math.round(settings.system.cache_ttl / 3600)} hr`}
              </span>
              <span className="text-muted-foreground">24 hr</span>
            </div>
          </div>
        </SettingItem>
      </SettingSection>

      <SettingSection title="UI Preferences" description="Customize the user interface">
        <SettingItem label="Theme" description="Choose your preferred color scheme">
          <select
            value={settings.ui.theme}
            onChange={(e) => onChange('ui', 'theme', e.target.value)}
            className="bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            <option value="dark">Dark</option>
            <option value="light">Light</option>
            <option value="auto">Auto</option>
          </select>
        </SettingItem>

        <SettingItem label="Compact Mode" description="Use a more condensed layout">
          <ToggleSwitch
            checked={settings.ui.compact_mode}
            onChange={(checked) => onChange('ui', 'compact_mode', checked)}
          />
        </SettingItem>
      </SettingSection>
    </div>
  )
}

// Connectors Tab Component
function ConnectorsTab() {
  return (
    <div className="space-y-6">
      <SettingSection
        title="Data Source Connectors"
        description="Manage your database and data source connections"
      >
        <div className="text-muted-foreground">
          <p>Connector management is available on the Connectors page.</p>
          <Button variant="outline" className="mt-4" onClick={() => (globalThis.location.href = '/connectors')}>
            <Database className="w-4 h-4 mr-2" />
            Go to Connectors
          </Button>
        </div>
      </SettingSection>
    </div>
  )
}

// About Tab Component
function AboutTab() {
  const { data: systemInfo, isLoading } = useSystemInfo()

  const formatUptime = (seconds: number | undefined) => {
    if (!seconds) return 'Loading...'
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    if (hours > 0) {
      return `${hours}h ${minutes}m`
    }
    return `${minutes}m`
  }

  return (
    <div className="space-y-6">
      <SettingSection title="System Information" description="Version and status information">
        {isLoading ? (
          <div className="text-muted-foreground">Loading system information...</div>
        ) : (
          <div className="grid grid-cols-2 gap-4">
            <InfoCard label="Application Version" value={systemInfo?.application_version || 'Unknown'} />
            <InfoCard label="API Version" value={systemInfo?.api_version || 'Unknown'} />
            <InfoCard
              label="Status"
              value={systemInfo?.status === 'healthy' ? 'Healthy' : 'Unknown'}
              valueColor={systemInfo?.status === 'healthy' ? 'text-emerald-400' : 'text-yellow-400'}
            />
            <InfoCard label="Uptime" value={formatUptime(systemInfo?.uptime_seconds)} />
          </div>
        )}
      </SettingSection>

      <SettingSection title="Resources" description="Documentation and support">
        <div className="space-y-2">
          <button
            type="button"
            className="block text-purple-400 hover:text-purple-300 transition-colors text-left"
            onClick={() => alert('Documentation coming soon')}
          >
            📚 Documentation
          </button>
          <button
            type="button"
            className="block text-purple-400 hover:text-purple-300 transition-colors text-left"
            onClick={() => alert('Issue reporting coming soon')}
          >
            🐛 Report an Issue
          </button>
          <button
            type="button"
            className="block text-purple-400 hover:text-purple-300 transition-colors text-left"
            onClick={() => alert('Feature requests coming soon')}
          >
            💡 Request a Feature
          </button>
        </div>
      </SettingSection>
    </div>
  )
}

// Helper Components
function SettingSection({
  title,
  description,
  children,
}: {
  readonly title: string
  readonly description: string
  readonly children: React.ReactNode
}) {
  return (
    <div className="bg-gray-900/50 border border-gray-800 rounded-lg p-6 space-y-6">
      <div>
        <h3 className="text-lg font-semibold">{title}</h3>
        <p className="text-sm text-muted-foreground mt-1">{description}</p>
      </div>
      <div className="space-y-4">{children}</div>
    </div>
  )
}

function SettingItem({
  label,
  description,
  children,
}: {
  readonly label: string
  readonly description: string
  readonly children: React.ReactNode
}) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-gray-800 last:border-0">
      <div className="flex-1">
        <label className="text-sm font-medium">{label}</label>
        <p className="text-xs text-muted-foreground mt-1">{description}</p>
      </div>
      <div className="ml-4">{children}</div>
    </div>
  )
}

function ToggleSwitch({ checked, onChange }: { readonly checked: boolean; readonly onChange: (checked: boolean) => void }) {
  return (
    <button
      onClick={() => onChange(!checked)}
      className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${checked ? 'bg-purple-600' : 'bg-gray-700'
        }`}
    >
      <span
        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${checked ? 'translate-x-6' : 'translate-x-1'
          }`}
      />
    </button>
  )
}

function InfoCard({
  label,
  value,
  valueColor = 'text-foreground',
}: {
  readonly label: string
  readonly value: string
  readonly valueColor?: string
}) {
  return (
    <div className="bg-gray-800/50 rounded-lg p-4">
      <div className="text-xs text-muted-foreground mb-1">{label}</div>
      <div className={`text-lg font-semibold ${valueColor}`}>{value}</div>
    </div>
  )
}
