/**
 * Utilidades compartidas para pruebas unitarias
 * Provee wrappers con QueryClientProvider y helpers de renderizado
 */

import React from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, type RenderOptions } from '@testing-library/react'
import type { ReactElement } from 'react'

/**
 * Crea un QueryClient configurado para pruebas
 * - Sin reintentos automáticos
 * - Sin garbage collection time
 */
export function createTestQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        gcTime: 0,
      },
      mutations: {
        retry: false,
      },
    },
  })
}

/**
 * Renderiza un componente envuelto en los providers necesarios
 * Retorna el render result junto con el queryClient para inspección
 */
export function renderWithProviders(
  ui: ReactElement,
  options?: Omit<RenderOptions, 'wrapper'>
) {
  const queryClient = createTestQueryClient()

  function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    )
  }

  return { ...render(ui, { wrapper: Wrapper, ...options }), queryClient }
}

export { createTestQueryClient as createQueryClient }
