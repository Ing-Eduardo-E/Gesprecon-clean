import { test, expect } from '@playwright/test'

/**
 * Navegación — nomina-ui
 *
 * Verifica que las rutas del menú cargan sin errores JS y
 * que el flujo crítico (listar empleados) renderiza la UI.
 */

const MOCK_AUTH = {
  state: {
    user: {
      id: 1,
      nombre: 'Admin Test',
      email: 'admin@test.com',
      permisos: [
        'nomina.ver',
        'nomina.empleados.ver',
        'nomina.empleados.crear',
        'nomina.periodos.ver',
        'nomina.periodos.calcular',
        'nomina.periodos.aprobar',
        'nomina.novedades.ver',
        'nomina.novedades.crear',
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
      url.includes('/empleados') || url.includes('/liquidacion') ||
      url.includes('/periodos') || url.includes('/novedades') ||
      url.includes('/prestaciones') || url.includes('/retroactivos') ||
      url.includes('/pila') || url.includes('/planillas') ||
      url.includes('/reportes')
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

test('navegar a /empleados renderiza la página [flujo crítico — listar empleados]', async ({ page }) => {
  await page.goto('/empleados')
  await expect(page.getByRole('link', { name: /empleados/i }).first()).toBeVisible()
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /liquidacion no produce crash', async ({ page }) => {
  await page.goto('/liquidacion')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /novedades no produce crash', async ({ page }) => {
  await page.goto('/novedades')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /simulador no produce crash', async ({ page }) => {
  await page.goto('/simulador')
  await expect(page.locator('main')).toBeVisible()
})

test('el sidebar tiene todos los links de navegación esperados', async ({ page }) => {
  await page.goto('/dashboard')
  const navLinks = [
    /dashboard/i,
    /empleados/i,
    /liquidación/i,
    /novedades/i,
    /reportes/i,
  ]
  for (const name of navLinks) {
    await expect(page.getByRole('link', { name }).first()).toBeVisible()
  }
})
