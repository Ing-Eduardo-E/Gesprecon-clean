export const periodosQueryKeys = {
  all: ['periodos'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...periodosQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...periodosQueryKeys.all, 'detail', id] as const,
}
