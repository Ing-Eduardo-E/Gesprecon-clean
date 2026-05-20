export const reportesQueryKeys = {
  all: ['reportes'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...reportesQueryKeys.all, 'list', filtros] as const,
}
