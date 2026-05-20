import { test, expect } from '@playwright/test'

/**
 * Login tests — contabilidad-ui
 *
 * contabilidad-ui no tiene ruta /login propia.
 * La autenticación se gestiona externamente (IAM central).
 * Nota: esta SPA no tiene componente Header propio con nombre de usuario.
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

test('con auth inyectado — la SPA carga y muestra el sidebar', async ({ page }) => {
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
  // El sidebar con el nombre del módulo es visible
  await expect(page.getByText('Contabilidad', { exact: true })).toBeVisible()
})

test('la ruta raíz redirige al dashboard', async ({ page }) => {
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, body: '{}' }))
  await page.goto('/')
  await expect(page).toHaveURL(/\/dashboard/)
})
