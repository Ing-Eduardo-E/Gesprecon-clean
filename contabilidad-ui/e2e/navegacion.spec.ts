import { test, expect } from '@playwright/test'

/**
 * Navegación — contabilidad-ui
 *
 * Verifica que las rutas del menú cargan sin errores JS y
 * que el flujo crítico (comprobantes de nómina) renderiza la UI.
 */

const MOCK_AUTH = {
  state: {
    user: {
      id: 1,
      nombre: 'Admin Test',
      email: 'admin@test.com',
      permisos: [
        'contabilidad.ver',
        'contabilidad.asientos.crear',
        'contabilidad.asientos.aprobar',
        'contabilidad.asientos.anular',
        'contabilidad.periodos.cerrar',
        'contabilidad.periodos.abrir',
      ],
      rol: 'ADMIN',
    },
    vigencia: { id: 2025, anio: 2025, estado: 'ABIERTA' },
  },
  version: 0,
}

const PAGINATED_EMPTY = JSON.stringify({ count: 0, next: null, previous: null, results: [] })

test.beforeEach(async ({ page }) => {
  await page.addInitScript(
    ({ key, val }) => sessionStorage.setItem(key, val),
    { key: 'gesprecon.auth', val: JSON.stringify(MOCK_AUTH) },
  )

  await page.route('**/api/**', (route) => {
    const url = route.request().url()
    if (
      url.includes('/plan-cuentas') || url.includes('/asientos') ||
      url.includes('/periodos') || url.includes('/libro-mayor') ||
      url.includes('/balance') || url.includes('/estados') ||
      url.includes('/comprobantes') || url.includes('/reportes')
    ) {
      return route.fulfill({ status: 200, body: PAGINATED_EMPTY, contentType: 'application/json' })
    }
    return route.fulfill({ status: 200, body: '{}', contentType: 'application/json' })
  })
})

test('navegar a /dashboard no produce error JS', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/dashboard')
  await page.waitForLoadState('networkidle').catch(() => {})
  expect(errors.filter((e) => !e.includes('net::ERR'))).toHaveLength(0)
})

test('navegar a /comprobantes-nomina renderiza la página [flujo crítico]', async ({ page }) => {
  await page.goto('/comprobantes-nomina')
  await expect(page.getByRole('link', { name: /comprobantes/i }).first()).toBeVisible()
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /plan-cuentas no produce crash', async ({ page }) => {
  await page.goto('/plan-cuentas')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /asientos no produce crash', async ({ page }) => {
  await page.goto('/asientos')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /periodos no produce crash', async ({ page }) => {
  await page.goto('/periodos')
  await expect(page.locator('main')).toBeVisible()
})

test('el sidebar tiene todos los links de navegación esperados', async ({ page }) => {
  await page.goto('/dashboard')
  const navLinks = [
    /tablero/i,
    /plan de cuentas/i,
    /asientos contables/i,
    /comprobantes nómina/i,
    /reportes/i,
  ]
  for (const name of navLinks) {
    await expect(page.getByRole('link', { name }).first()).toBeVisible()
  }
})
