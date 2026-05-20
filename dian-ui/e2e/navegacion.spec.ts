import { test, expect } from '@playwright/test'

/**
 * Navegación — dian-ui
 *
 * Verifica que las rutas del menú cargan sin errores JS y
 * que el flujo crítico (listar envíos DIAN) renderiza la UI.
 * Nota: la ruta raíz redirige a /nomina-electronica (no /dashboard).
 */

const MOCK_AUTH = {
  state: {
    user: {
      id: 1,
      nombre: 'Admin Test',
      email: 'admin@test.com',
      permisos: [
        'dian.ver',
        'dian.configurar',
        'dian.documentos.ver',
        'dian.documentos.enviar',
        'dian.notas.ver',
        'dian.notas.crear',
        'dian.tracking.ver',
        'dian.envios.reintentar',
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
      url.includes('/nomina-electronica') || url.includes('/documentos-soporte') ||
      url.includes('/notas') || url.includes('/tracking') ||
      url.includes('/envios') || url.includes('/nomina/')
    ) {
      return route.fulfill({ status: 200, body: PAGINATED_EMPTY, contentType: 'application/json' })
    }
    return route.fulfill({ status: 200, body: '{}', contentType: 'application/json' })
  })
})

test('navegar a /nomina-electronica no produce error JS [landing por defecto]', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/nomina-electronica')
  await page.waitForLoadState('networkidle').catch(() => {})
  expect(errors.filter((e) => !e.includes('net::ERR'))).toHaveLength(0)
})

test('navegar a /nomina-electronica renderiza la página [flujo crítico — listar envíos]', async ({ page }) => {
  await page.goto('/nomina-electronica')
  await expect(page.getByRole('link', { name: /nómina electrónica/i }).first()).toBeVisible()
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /documentos-soporte no produce crash', async ({ page }) => {
  await page.goto('/documentos-soporte')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /notas no produce crash', async ({ page }) => {
  await page.goto('/notas')
  await expect(page.locator('main')).toBeVisible()
})

test('navegar a /tracking no produce crash', async ({ page }) => {
  await page.goto('/tracking')
  await expect(page.locator('main')).toBeVisible()
})

test('el sidebar tiene todos los links de navegación esperados', async ({ page }) => {
  await page.goto('/nomina-electronica')
  const navLinks = [
    /nómina electrónica/i,
    /documentos soporte/i,
    /notas/i,
    /tracking/i,
  ]
  for (const name of navLinks) {
    await expect(page.getByRole('link', { name }).first()).toBeVisible()
  }
})
