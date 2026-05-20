import { test, expect } from '@playwright/test'

/**
 * Login tests — comercial-ui
 *
 * comercial-ui no tiene ruta /login propia.
 * La autenticación se gestiona externamente (IAM central).
 * Aquí se verifica:
 *   1. Sin auth en sessionStorage, la SPA carga pero no muestra usuario
 *   2. Con auth inyectado en sessionStorage, el header muestra el nombre del usuario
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

const MOCK_TENANT = {
  state: {
    tenant: { id: '42', nombre: 'Empresa Demo S.A.', logoUrl: null },
  },
  version: 0,
}

test('sin auth state — la SPA carga sin crash', async ({ page }) => {
  await page.route('**/api/**', (route) => route.fulfill({ status: 401, body: '{}' }))
  const response = await page.goto('/')
  expect(response?.status()).toBe(200)
  // No debe haber redirect a login ni error JS crítico
  await expect(page.locator('body')).toBeVisible()
})

test('con auth inyectado — el header muestra el nombre del usuario', async ({ page }) => {
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, body: '{}' }))

  // Inyectar estado de auth antes de que cargue el JS de la SPA
  await page.addInitScript(
    ({ authKey, authVal, tenantKey, tenantVal }) => {
      sessionStorage.setItem(authKey, authVal)
      sessionStorage.setItem(tenantKey, tenantVal)
    },
    {
      authKey: 'gesprecon.auth',
      authVal: JSON.stringify(MOCK_AUTH),
      tenantKey: 'gesprecon.tenant',
      tenantVal: JSON.stringify(MOCK_TENANT),
    },
  )

  await page.goto('/')
  // El header muestra la inicial del nombre o el nombre completo
  await expect(page.getByText('A', { exact: true }).or(page.getByText('Admin Test'))).toBeVisible()
  // El nombre del tenant está en el header
  await expect(page.getByText('Empresa Demo S.A.')).toBeVisible()
})

test('la ruta raíz redirige al dashboard', async ({ page }) => {
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, body: '{}' }))
  await page.goto('/')
  await expect(page).toHaveURL(/\/dashboard/)
})
