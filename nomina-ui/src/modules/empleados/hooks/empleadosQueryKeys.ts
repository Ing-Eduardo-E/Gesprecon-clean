export const empleadosQueryKeys = {
  all: ['empleados'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...empleadosQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...empleadosQueryKeys.all, 'detail', id] as const,
}
