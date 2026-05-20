import type { ListParams } from '@/types'

export const reportesContQueryKeys = {
  all: ['reportes-cont'] as const,
  list: (filters: ListParams = {}) =>
    [...reportesContQueryKeys.all, 'list', filters] as const,
  job: (jobId: string) =>
    [...reportesContQueryKeys.all, 'job', jobId] as const,
}
