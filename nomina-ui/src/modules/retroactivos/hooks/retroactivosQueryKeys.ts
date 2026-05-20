export const retroactivosQueryKeys = {
  all: ['retroactivos'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...retroactivosQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...retroactivosQueryKeys.all, 'detail', id] as const,
}
