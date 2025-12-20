export interface UserPreferences {
  default_threshold: number
  default_sample_size: number
  auto_detect_join_keys: boolean
  type_aware_matching: boolean
  instance_based_matching: boolean
}

export interface SystemSettings {
  cache_enabled: boolean
  cache_ttl: number
}

export interface UISettings {
  theme: 'light' | 'dark' | 'auto'
  compact_mode: boolean
}

export interface Settings {
  preferences: UserPreferences
  system: SystemSettings
  ui: UISettings
}
