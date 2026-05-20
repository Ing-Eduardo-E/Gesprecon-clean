/**
 * Pruebas end-to-end para el flujo completo de liquidaciones de nómina
 */

import { test, expect } from '@playwright/test'

test.describe('Flujo completo de liquidaciones de nómina', () => {
  test.beforeEach(async ({ page }) => {
    // Navegar a la página de liquidaciones
    await page.goto('/nomina/liquidaciones')
    
    // Esperar a que cargue la página
    await page.waitForLoadState('networkidle')
  })
  
  test('debería mostrar el título de la página', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Liquidaciones de Nómina')
  })
  
  test('debería mostrar el botón de nueva liquidación', async ({ page }) => {
    await expect(page.locator('text=Nueva Liquidación')).toBeVisible()
  })
  
  test('debería mostrar la sección de filtros', async ({ page }) => {
    await expect(page.locator('text=Filtros de Búsqueda')).toBeVisible()
    await expect(page.locator('label=Mes')).toBeVisible()
    await expect(page.locator('label=Año')).toBeVisible()
    await expect(page.locator('label=Estado')).toBeVisible()
  })
  
  test('debería mostrar la tabla de liquidaciones', async ({ page }) => {
    await expect(page.locator('text=Lista de Liquidaciones')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=ID')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Período')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Empleados')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Total Devengado')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Total Neto')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Estado')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Fecha Creación')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Acciones')).toBeVisible()
  })
  
  test('debería permitir filtrar liquidaciones por estado', async ({ page }) => {
    // Seleccionar estado 'COMPLETADO'
    await page.selectOption('select[name="estado"]', 'COMPLETADO')
    
    // Esperar a que se filtren los resultados
    await page.waitForLoadState('networkidle')
    
    // Verificar que solo se muestran las liquidaciones completadas
    const rows = page.locator('tbody tr')
    const rowCount = await rows.count()
    
    for (let i = 0; i < rowCount; i++) {
      const estadoCell = rows.nth(i).locator('td >> nth=5 >> span')
      await expect(estadoCell).toContainText('COMPLETADO')
    }
  })
  
  test('debería permitir filtrar liquidaciones por período', async ({ page }) => {
    // Seleccionar mes 'Enero'
    await page.selectOption('select[name="periodo_mes"]', '1')
    
    // Seleccionar año '2024'
    await page.fill('input[name="periodo_año"]', '2024')
    
    // Esperar a que se filtren los resultados
    await page.waitForLoadState('networkidle')
    
    // Verificar que se muestra el período filtrado
    const firstRow = page.locator('tbody tr').first()
    await expect(firstRow.locator('td >> nth=1')).toContainText('1/2024')
  })
  
  test('debería permitir buscar liquidaciones', async ({ page }) => {
    // Buscar por ID
    await page.fill('input[placeholder*="Buscar por ID"]', '1')
    
    // Esperar a que se filtren los resultados
    await page.waitForLoadState('networkidle')
    
    // Verificar que se muestra la liquidación con ID '1'
    const firstRow = page.locator('tbody tr').first()
    await expect(firstRow.locator('td >> nth=0')).toContainText('1')
  })
  
  test('debería mostrar detalles de liquidación al hacer clic en ver', async ({ page }) => {
    // Hacer clic en el primer botón de ver detalles
    await page.click('button:has-text("Ver")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de detalles
    await expect(page.locator('.modal')).toContainText('Detalles de Liquidación')
    await expect(page.locator('.modal')).toContainText('Información General')
    await expect(page.locator('.modal')).toContainText('Resumen de Valores')
    await expect(page.locator('.modal')).toContainText('Documentos Generados')
  })
  
  test('debería exportar liquidación al hacer clic en exportar', async ({ page }) => {
    // Hacer clic en el primer botón de exportar
    await page.click('button:has-text("Descargar")')
    
    // Esperar a que se inicie la descarga
    const downloadPromise = page.waitForEvent('download')
    
    // Verificar que se muestra mensaje de exportación
    await expect(page.locator('.toast')).toContainText('Función de exportación en desarrollo')
    
    // Esperar a que se complete o cancele la descarga
    await downloadPromise
  })
  
  test('debería anular liquidación completada', async ({ page }) => {
    // Hacer clic en el primer botón de anular
    await page.click('button:has-text("Anular")')
    
    // Esperar a que se abra el modal de confirmación
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de anulación
    await expect(page.locator('.modal')).toContainText('Anular Liquidación')
    await expect(page.locator('.modal')).toContainText('¿Está seguro que desea anular la liquidación 1?')
    
    // Confirmar anulación
    await page.click('.modal button:has-text("Anular")')
    
    // Esperar a que se cierre el modal y se actualice la tabla
    await page.waitForLoadState('networkidle')
    
    // Verificar que el estado cambió a 'ANULADO'
    const firstRow = page.locator('tbody tr').first()
    await expect(firstRow.locator('td >> nth=6 >> span')).toContainText('ANULADO')
  })
  
  test('debería navegar a nueva liquidación al hacer clic en nueva liquidación', async ({ page }) => {
    // Hacer clic en el botón de nueva liquidación
    await page.click('button:has-text("Nueva Liquidación")')
    
    // Esperar a que se abra el modal de flujo de liquidación
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de flujo
    await expect(page.locator('.modal')).toContainText('Flujo de Liquidación de Nómina')
    await expect(page.locator('.modal')).toContainText('Paso 1: Configuración Inicial')
    await expect(page.locator('.modal')).toContainText('Seleccione el período de nómina a liquidar')
  })
  
  test('debería completar el flujo de liquidación', async ({ page }) => {
    // Hacer clic en nueva liquidación
    await page.click('button:has-text("Nueva Liquidación")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Seleccionar período
    await page.selectOption('select[name="mes"]', '1')
    await page.fill('input[name="año"]', '2024')
    
    // Iniciar liquidación
    await page.click('.modal button:has-text("Iniciar Liquidación")')
    
    // Esperar a que se muestre el paso 2
    await page.waitForTimeout(2000)
    await expect(page.locator('.modal')).toContainText('Paso 2: Validación Presupuestal')
    
    // Simular validación exitosa
    await page.waitForTimeout(2000)
    await expect(page.locator('.modal')).toContainText('Paso 3: Generación de Documentos')
    
    // Simular generación de documentos
    await page.waitForTimeout(2000)
    await expect(page.locator('.modal')).toContainText('Paso 4: Revisión y Finalización')
    
    // Completar flujo
    await page.click('.modal button:has-text("Completar Liquidación")')
    
    // Esperar a que se cierre el modal
    await page.waitForTimeout(2000)
    
    // Verificar que se muestra mensaje de éxito
    await expect(page.locator('.toast')).toContainText('Liquidación completada exitosamente')
  })
  
  test('debería manejar errores en el flujo de liquidación', async ({ page }) => {
    // Hacer clic en nueva liquidación
    await page.click('button:has-text("Nueva Liquidación")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Intentar iniciar liquidación sin seleccionar período
    await page.click('.modal button:has-text("Iniciar Liquidación")')
    
    // Esperar a que se muestre el mensaje de error
    await expect(page.locator('.modal')).toContainText('Debe seleccionar un período válido')
  })
  
  test('debería ser accesible con teclado', async ({ page }) => {
    // Probar navegación por teclado
    await page.keyboard.press('Tab')
    
    // Verificar que el foco está en el primer elemento interactivo
    const focusedElement = page.locator(':focus')
    await expect(focusedElement).toBeVisible()
  })
  
  test('debería ser responsivo en dispositivos móviles', async ({ page }) => {
    // Cambiar a tamaño móvil
    await page.setViewportSize({ width: 375, height: 667 })
    
    // Verificar que la página se adapta al tamaño móvil
    await expect(page.locator('.container')).toHaveCSS('display', 'block')
    
    // Verificar que los botones son accesibles
    await expect(page.locator('button:has-text("Nueva Liquidación")')).toBeVisible()
  })
})