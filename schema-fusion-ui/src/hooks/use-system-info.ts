import { useQuery } from '@tanstack/react-query'
import { systemApi } from '@/api/system'

export function useSystemInfo() {
  return useQuery({
    queryKey: ['system-info'],
    queryFn: systemApi.getInfo,
    refetchInterval: 30000, // Refresh every 30 seconds for uptime
  })
}
