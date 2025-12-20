import { Link, useLocation } from 'react-router-dom'
import {
  Database,
  FileCode,
  Layers,
  GitMerge,
  BoxSelect,
  Zap,
  Settings,
  BarChart3,
  Sun,
  Moon,
  Monitor,
} from 'lucide-react'
import { useTheme } from '../theme-provider'

interface NavItem {
  name: string
  href: string
  icon: React.ComponentType<{ className?: string }>
}

const navigation: NavItem[] = [
  { name: 'Dashboard', href: '/', icon: BarChart3 },
  { name: 'Query Editor', href: '/query', icon: FileCode },
  { name: 'Data Sources', href: '/discovery', icon: Database },
  { name: 'Connectors', href: '/connectors', icon: Layers },
  { name: 'Fusion Views', href: '/fusion', icon: GitMerge },
  { name: 'Schema Matching', href: '/matching', icon: BoxSelect },
  { name: 'Star Schemas', href: '/star-schema', icon: Zap },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export function Sidebar() {
  const location = useLocation()
  const { theme, setTheme } = useTheme()

  const cycleTheme = () => {
    if (theme === 'light') {
      setTheme('dark')
    } else if (theme === 'dark') {
      setTheme('system')
    } else {
      setTheme('light')
    }
  }

  const getThemeIcon = () => {
    if (theme === 'light') return <Sun className="h-4 w-4" />
    if (theme === 'dark') return <Moon className="h-4 w-4" />
    return <Monitor className="h-4 w-4" />
  }

  const getThemeLabel = () => {
    if (theme === 'light') return 'Light'
    if (theme === 'dark') return 'Dark'
    return 'System'
  }

  return (
    <div className="flex h-full w-64 flex-col border-r bg-card">
      {/* Logo */}
      <div className="flex h-16 items-center gap-3 border-b px-6">
        <img src="/logo.png" alt="SchemaFusion" className="h-8 w-8" />
        <div>
          <h1 className="text-sm font-bold">SchemaFusion</h1>
          <p className="text-xs text-muted-foreground">Data Integration</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1 p-4">
        {navigation.map((item) => {
          const Icon = item.icon
          const isActive = location.pathname === item.href
          return (
            <Link
              key={item.name}
              to={item.href}
              className={`
                flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors
                ${isActive
                  ? 'bg-primary text-primary-foreground'
                  : 'text-gray-400 hover:bg-gray-800 hover:text-white'
                }
              `}
            >
              <Icon className="h-5 w-5" />
              {item.name}
            </Link>
          )
        })}
      </nav>

      {/* Footer with Theme Toggle */}
      <div className="border-t p-4 space-y-3">
        <button
          onClick={cycleTheme}
          className="w-full flex items-center justify-between px-3 py-2 rounded-md text-sm font-medium text-gray-400 hover:bg-gray-800 hover:text-white transition-colors"
          title={`Current theme: ${getThemeLabel()}. Click to cycle.`}
        >
          <span className="flex items-center gap-2">
            {getThemeIcon()}
            Theme: {getThemeLabel()}
          </span>
        </button>
        <p className="text-xs text-muted-foreground">
          SchemaFusion Engine v0.15.0
        </p>
      </div>
    </div>
  )
}
