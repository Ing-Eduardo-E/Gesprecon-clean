export const configuracionQueryKeys = {
  all: ['configuracion-nomina'] as const,
  detail: () => [...configuracionQueryKeys.all, 'detail'] as const,
}
