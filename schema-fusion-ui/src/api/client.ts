import axios, { type AxiosInstance, type AxiosError } from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api'

class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    })

    // Request interceptor to add API key
    this.client.interceptors.request.use(
      (config) => {
        const apiKey = localStorage.getItem('api_key')
        if (apiKey) {
          config.headers['X-API-Key'] = apiKey
        }
        return config
      },
      (error) => Promise.reject(error)
    )

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          // Handle unauthorized - clear API key and redirect to login
          localStorage.removeItem('api_key')
          window.location.href = '/login'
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

export const apiClient = new ApiClient()
export default apiClient.instance
