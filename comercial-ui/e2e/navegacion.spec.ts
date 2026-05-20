import { test, expect } from '@playwright/test'

/**
 * Navegación — comercial-ui
 *
 * Verifica que las rutas del menú cargan sin errores JS y
 * que el flujo crítico (listar clientes) renderiza la UI.
 */

const MOCK_AUTH = {
  state: {
    user: {
      id: '1',
      nombre: 'Admin Test',
      email: 'admin@test.com',
      permisos: [
        'comercial.ver',
        'comercial.clientes.crear',
        'comercial.facturas.crear',
        'comercial.facturas.anular',
        'comercial.recaudos.aplicar',
        'comercial.reportes.ver',
      ],
    },
    vigencia: { id: '2025', anio: 2025, estado: 'ABIERTA' },
  },
  version: 0,
}

// Respuestas mock mínimas por endpoint
const PAGINATED_EMPTY = JSON.stringify({ count: 0, next: null, previous: null, results: [] })

test.beforeEach(async ({ page }) => {
  await page.addInitScript(
    ({ key, val }) => sessionStorage.setItem(key, val),
    { key: 'gesprecon.auth', val: JSON.stringify(MOCK_AUTH) },
  )

  // Mock de todas las llamadas a la API para evitar errores de red
  await page.route('**/api/**', (route) => {
    const url = route.request().url()
    if (url.includes('/clientes') || url.includes('/suscriptores') ||
        url.includes('/facturas') || url.includes('/recaudos')) {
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

test('navegar a /clientes renderiza la página [flujo crítico]', async ({ page }) => {
  await page.goto('/clientes')
  // El link "Clientes" en el sidebar debe estar activo
  await expect(page.getByRole('link', { name: /clientes/i }).first()).toBeVisible()
  // La página no muestra una pantalla de error
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /suscriptores no produce crash', async ({ page }) => {
  await page.goto('/suscriptores')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /facturas no produce crash', async ({ page }) => {
  await page.goto('/facturas')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /recaudos no produce crash', async ({ page }) => {
  await page.goto('/recaudos')
  await expect(page.locator('main')).toBeVisible()
})

test('el sidebar tiene todos los links de navegación esperados', async ({ page }) => {
  await page.goto('/dashboard')
  const navLinks = [
    /dashboard/i,
    /clientes/i,
    /suscriptores/i,
    /facturación/i,
    /recaudos/i,
  ]
  for (const name of navLinks) {
    await expect(page.getByRole('link', { name }).first()).toBeVisible()
  }
})
