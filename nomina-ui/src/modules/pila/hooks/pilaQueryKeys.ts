export const pilaQueryKeys = {
  all: ['pila'] as const,
  list: (filtros: Record<string, unknown>) =>
    [...pilaQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...pilaQueryKeys.all, 'detail', id] as const,
}
