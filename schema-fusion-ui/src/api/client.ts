import axios, {
  type AxiosInstance,
  type AxiosError,
  type AxiosResponse,
  type InternalAxiosRequestConfig,
} from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api'
const API_KEY = import.meta.env.VITE_API_KEY || ''

class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    })

    // Auto-store API key from env if available
    // Replace stored key if env var is different
    if (API_KEY) {
      const storedKey = localStorage.getItem('api_key')
      if (storedKey !== API_KEY) {
        console.log('Updating API key from environment')
        localStorage.setItem('api_key', API_KEY)
      }
    }

    // Request interceptor to add API key
    this.client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        const apiKey = localStorage.getItem('api_key')
        if (apiKey) {
          config.headers['X-API-Key'] = apiKey
        }
        return config
      },
      (error: AxiosError) => Promise.reject(error)
    )

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response: AxiosResponse) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          // Surface unauthorized errors without forcing a navigation
          console.warn('SchemaFusion API rejected the provided API key.')
        }
        return Promise.reject(error)
      }
    )
  }

  get instance() {
    return this.client
  }

  setApiKey(apiKey: string) {
    localStorage.setItem('api_key', apiKey)
  }

  clearApiKey() {
    localStorage.removeItem('api_key')
  }

  getApiKey(): string | null {
    return localStorage.getItem('api_key')
  }
}

const apiClientManager = new ApiClient()

export const apiClient = apiClientManager.instance
export { apiClientManager }

export default apiClient
