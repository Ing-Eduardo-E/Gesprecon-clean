export const novedadesQueryKeys = {
  all: ['novedades'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...novedadesQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...novedadesQueryKeys.all, 'detail', id] as const,
}
