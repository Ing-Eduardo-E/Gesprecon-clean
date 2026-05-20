import { test, expect } from '@playwright/test'

/**
 * Login tests — nomina-ui
 *
 * nomina-ui no tiene ruta /login propia.
 * La autenticación se gestiona externamente (IAM central).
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
      ],
      rol: 'ADMIN',
    },
    vigencia: { id: 2025, anio: 2025, estado: 'ABIERTA' },
  },
  version: 0,
}

const MOCK_TENANT = {
  state: {
    tenant: { id: 42, nombre: 'Empresa Demo S.A.', nit: '900000001-1', logoUrl: null },
  },
  version: 0,
}

test('sin auth state — la SPA carga sin crash', async ({ page }) => {
  await page.route('**/api/**', (route) => route.fulfill({ status: 401, body: '{}' }))
  const response = await page.goto('/')
  expect(response?.status()).toBe(200)
  await expect(page.locator('body')).toBeVisible()
})

test('con auth inyectado — el header muestra el nombre del usuario', async ({ page }) => {
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, body: '{}' }))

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
  await expect(page.getByText('A', { exact: true }).or(page.getByText('Admin Test'))).toBeVisible()
  await expect(page.getByText('Empresa Demo S.A.')).toBeVisible()
})

test('la ruta raíz redirige al dashboard', async ({ page }) => {
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, body: '{}' }))
  await page.goto('/')
  await expect(page).toHaveURL(/\/dashboard/)
})
