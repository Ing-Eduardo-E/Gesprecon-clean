import { test, expect } from '@playwright/test'

/**
 * Navegación — presupuesto-ui
 *
 * Verifica que las rutas del menú cargan sin errores JS y
 * que el flujo crítico (listar CDPs) renderiza la UI.
 */

const MOCK_AUTH = {
  state: {
    user: {
      id: '1',
      nombre: 'Admin Test',
      email: 'admin@test.com',
      permisos: [
        'presupuesto.ver',
        'presupuesto.rubros.ver',
        'presupuesto.cdp.ver',
        'presupuesto.cdp.crear',
        'presupuesto.cdp.certificar',
        'presupuesto.rp.ver',
        'presupuesto.rp.expedir',
        'presupuesto.op.ver',
        'presupuesto.op.causar',
      ],
    },
    vigencia: { id: '2025', anio: 2025, estado: 'ABIERTA' },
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
      url.includes('/disponibilidades') || url.includes('/registros') ||
      url.includes('/obligaciones') || url.includes('/pagos') ||
      url.includes('/rubros') || url.includes('/modificaciones') ||
      url.includes('/vigencias') || url.includes('/ingresos')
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

test('navegar a /disponibilidades renderiza la página [flujo crítico — listar CDPs]', async ({ page }) => {
  await page.goto('/disponibilidades')
  await expect(page.getByRole('link', { name: /cdps/i }).first()).toBeVisible()
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /registros no produce crash', async ({ page }) => {
  await page.goto('/registros')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /obligaciones no produce crash', async ({ page }) => {
  await page.goto('/obligaciones')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /pagos no produce crash', async ({ page }) => {
  await page.goto('/pagos')
  await expect(page.locator('main')).toBeVisible()
})

test('el sidebar tiene todos los links de navegación esperados', async ({ page }) => {
  await page.goto('/dashboard')
  const navLinks = [
    /dashboard/i,
    /cdps/i,
    /registros/i,
    /obligaciones/i,
    /pagos/i,
    /reportes/i,
  ]
  for (const name of navLinks) {
    await expect(page.getByRole('link', { name }).first()).toBeVisible()
  }
})
