export const rubrosNominaQueryKeys = {
  all: ['rubros-nomina'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...rubrosNominaQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...rubrosNominaQueryKeys.all, 'detail', id] as const,
}
