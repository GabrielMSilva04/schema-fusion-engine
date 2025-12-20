import { useState } from 'react'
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
  PanelLeftClose,
  PanelLeft,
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
  const [isCollapsed, setIsCollapsed] = useState(false)

  // Sidebar widths
  const expandedWidth = 'w-[220px]'
  const collapsedWidth = 'w-14'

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
    <div
      className={`
        flex h-full flex-col border-r bg-card transition-all duration-300
        ${isCollapsed ? collapsedWidth : expandedWidth}
      `}
    >
      {/* Header with Logo */}
      <div className="flex h-16 items-center border-b px-3">
        {/* Logo */}
        <div className="flex items-center gap-2 min-w-0">
          <img src="/logo.png" alt="SchemaFusion" className="h-7 w-7 flex-shrink-0" />
          {!isCollapsed && (
            <div className="min-w-0">
              <h1 className="text-sm font-bold truncate">SchemaFusion</h1>
              <p className="text-xs text-muted-foreground truncate">Data Integration</p>
            </div>
          )}
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1 p-2">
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
                  : 'text-slate-600 dark:text-gray-400 hover:bg-slate-100 dark:hover:bg-gray-800 hover:text-slate-900 dark:hover:text-white'
                }
                ${isCollapsed ? 'justify-center' : ''}
              `}
              title={isCollapsed ? item.name : undefined}
            >
              <Icon className="h-5 w-5 flex-shrink-0" />
              {!isCollapsed && <span>{item.name}</span>}
            </Link>
          )
        })}
      </nav>

      {/* Footer with Toggle and Theme */}
      <div className="border-t p-2 space-y-2">
        {/* Toggle Button - First */}
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          className={`
            w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium
            text-slate-600 dark:text-gray-400 hover:bg-slate-100 dark:hover:bg-gray-800
            hover:text-slate-900 dark:hover:text-white transition-colors
            ${isCollapsed ? 'justify-center' : 'justify-end'}
          `}
          aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {isCollapsed ? (
            <PanelLeft className="h-4 w-4" />
          ) : (
            <PanelLeftClose className="h-4 w-4" />
          )}
        </button>

        {/* Theme Toggle */}
        <button
          onClick={cycleTheme}
          className={`
            w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium
            text-slate-600 dark:text-gray-400 hover:bg-slate-100 dark:hover:bg-gray-800
            hover:text-slate-900 dark:hover:text-white transition-colors
            ${isCollapsed ? 'justify-center' : 'justify-between'}
          `}
          title={isCollapsed ? `Theme: ${getThemeLabel()}` : `Current theme: ${getThemeLabel()}. Click to cycle.`}
        >
          {isCollapsed ? (
            getThemeIcon()
          ) : (
            <>
              <span className="flex items-center gap-2">
                {getThemeIcon()}
                Theme: {getThemeLabel()}
              </span>
            </>
          )}
        </button>

        {!isCollapsed && (
          <p className="text-xs text-muted-foreground px-3">
            SchemaFusion Engine v0.15.0
          </p>
        )}
      </div>
    </div>
  )
}
