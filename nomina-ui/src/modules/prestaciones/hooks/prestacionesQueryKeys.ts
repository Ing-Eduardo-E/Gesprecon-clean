export const prestacionesQueryKeys = {
  all: ['prestaciones'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...prestacionesQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...prestacionesQueryKeys.all, 'detail', id] as const,
}
