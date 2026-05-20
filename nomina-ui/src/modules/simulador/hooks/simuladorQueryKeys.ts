export const simuladorQueryKeys = {
  all: ['simulador'] as const,
  calculo: (params: Record<string, unknown>) =>
    [...simuladorQueryKeys.all, 'calculo', params] as const,
}
