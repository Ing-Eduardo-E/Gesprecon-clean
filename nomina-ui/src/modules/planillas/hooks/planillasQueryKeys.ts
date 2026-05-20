export const planillasQueryKeys = {
  all: ['planillas'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...planillasQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...planillasQueryKeys.all, 'detail', id] as const,
}
