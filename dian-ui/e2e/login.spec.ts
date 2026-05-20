import { test, expect } from '@playwright/test'

/**
 * Login tests — dian-ui
 *
 * dian-ui no tiene ruta /login propia.
 * La autenticación se gestiona externamente (IAM central).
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

test('con auth inyectado — la SPA carga y muestra el sidebar DIAN', async ({ page }) => {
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
  await expect(page.getByText('DIAN', { exact: true })).toBeVisible()
})

test('la ruta raíz redirige a /nomina-electronica', async ({ page }) => {
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, body: '{}' }))
  await page.goto('/')
  await expect(page).toHaveURL(/\/nomina-electronica/)
})
