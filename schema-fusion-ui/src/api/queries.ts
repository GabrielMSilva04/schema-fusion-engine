import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from './client'

// Query execution
export const useExecuteQuery = () => {
  return useMutation({
    mutationFn: async (data: { query: string; catalog?: string; schema?: string; max_rows?: number }) => {
      const response = await api.post('/fusion/query', data)
      return response.data
    },
  })
}

// Discovery
export const useCatalogs = () => {
  return useQuery({
    queryKey: ['catalogs'],
    queryFn: async () => {
      const response = await api.get('/fusion/catalogs')
      return response.data
    },
  })
}

export const useSchemas = (catalog: string) => {
  return useQuery({
    queryKey: ['schemas', catalog],
    queryFn: async () => {
      const response = await api.get(`/fusion/catalogs/${catalog}/schemas`)
      return response.data
    },
    enabled: !!catalog,
  })
}

export const useTables = (catalog: string, schema: string) => {
  return useQuery({
    queryKey: ['tables', catalog, schema],
    queryFn: async () => {
      const response = await api.get(`/fusion/tables?catalog=${catalog}&schema=${schema}`)
      return response.data
    },
    enabled: !!catalog && !!schema,
  })
}

// Connectors
export const useConnectors = () => {
  return useQuery({
    queryKey: ['connectors'],
    queryFn: async () => {
      const response = await api.get('/connectors')
      return response.data
    },
  })
}

export const useUpdateConnector = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ name, enabled, config }: { name: string; enabled?: boolean; config?: Record<string, string> }) => {
      const response = await api.put(`/connectors/${name}`, { enabled, config })
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['connectors'] })
    },
  })
}

// Fusion views
export const useFusionViews = (catalog?: string, schema?: string) => {
  return useQuery({
    queryKey: ['fusion-views', catalog, schema],
    queryFn: async () => {
      const params = new URLSearchParams()
      if (catalog) params.append('catalog', catalog)
      if (schema) params.append('schema', schema)
      const response = await api.get(`/fusion/views?${params.toString()}`)
      return response.data
    },
  })
}
