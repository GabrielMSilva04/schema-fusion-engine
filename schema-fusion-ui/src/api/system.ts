import axios from 'axios'

const API_BASE = '/api'

export interface SystemInfo {
  application_version: string
  api_version: string
  status: string
  uptime_seconds: number
}

export const systemApi = {
  getInfo: async (): Promise<SystemInfo> => {
    const { data } = await axios.get(`${API_BASE}/system/info`)
    return data
  },
}
