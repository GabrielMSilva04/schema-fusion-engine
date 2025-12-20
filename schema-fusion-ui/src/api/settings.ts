import axios from 'axios'
import type { Settings } from '@/types/settings'

const API_BASE = '/api'

export const settingsApi = {
  getSettings: async (): Promise<Settings> => {
    const { data } = await axios.get(`${API_BASE}/settings`)
    return data
  },

  updateSettings: async (settings: Settings): Promise<void> => {
    await axios.put(`${API_BASE}/settings`, settings)
  },

  resetSettings: async (): Promise<Settings> => {
    const { data } = await axios.post(`${API_BASE}/settings/reset`)
    return data
  },

  getSchema: async (): Promise<Record<string, unknown>> => {
    const { data } = await axios.get(`${API_BASE}/settings/schema`)
    return data
  },
}
