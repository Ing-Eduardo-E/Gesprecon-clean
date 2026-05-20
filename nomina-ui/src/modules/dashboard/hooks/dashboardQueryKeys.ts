export const dashboardQueryKeys = {
  all: ['dashboard'] as const,
  kpis: () => [...dashboardQueryKeys.all, 'kpis'] as const,
}
