import { test, expect } from '@playwright/test'

/**
 * Smoke tests — comercial-ui
 * Verifican que la SPA carga sin errores de JS críticos.
 */

test.beforeEach(async ({ page }) => {
  // Silenciar errores de red hacia el backend (esperado sin servidor)
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, body: '{}' }))
  await page.route('**/localhost:8000/**', (route) => route.fulfill({ status: 200, body: '{}' }))
})

test('la SPA responde con status 200', async ({ page }) => {
  const response = await page.goto('/')
  expect(response?.status()).toBe(200)
})

test('el título del documento es GESPRECON', async ({ page }) => {
  await page.goto('/')
  await expect(page).toHaveTitle(/GESPRECON/i)
})

test('el sidebar con la etiqueta "Comercial" es visible', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Comercial', { exact: true })).toBeVisible()
})

test('el link de navegación "Clientes" está presente', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('link', { name: /clientes/i })).toBeVisible()
})

test('no hay errores de JS no controlados', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (err) => errors.push(err.message))
  await page.goto('/')
  await page.waitForLoadState('networkidle').catch(() => {/* timeout es aceptable */})
  const critical = errors.filter(
    (e) => !e.includes('favicon') && !e.includes('api') && !e.includes('net::ERR'),
  )
  expect(critical).toHaveLength(0)
})
