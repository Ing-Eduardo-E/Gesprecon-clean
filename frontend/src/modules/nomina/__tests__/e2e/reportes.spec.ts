/**
 * Pruebas end-to-end para el flujo completo de reportes de nómina
 */

import { test, expect } from '@playwright/test'

test.describe('Flujo completo de reportes de nómina', () => {
  test.beforeEach(async ({ page }) => {
    // Navegar a la página de reportes
    await page.goto('/nomina/reportes')
    
    // Esperar a que cargue la página
    await page.waitForLoadState('networkidle')
  })
  
  test('debería mostrar el título de la página', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Reportes de Nómina')
  })
  
  test('debería mostrar las opciones de reportes', async ({ page }) => {
    await expect(page.locator('text=Reporte de Liquidaciones')).toBeVisible()
    await expect(page.locator('text=Reporte PILA')).toBeVisible()
    await expect(page.locator('text=Reporte de Aportes Parafiscales')).toBeVisible()
  })
  
  test('debería mostrar la sección de configuración', async ({ page }) => {
    await expect(page.locator('text=Configuración de Reporte')).toBeVisible()
    await expect(page.locator('label=Tipo de Reporte')).toBeVisible()
    await expect(page.locator('label=Período')).toBeVisible()
    await expect(page.locator('label=Formato')).toBeVisible()
  })
  
  test('debería permitir seleccionar tipo de reporte', async ({ page }) => {
    // Seleccionar tipo de reporte
    await page.selectOption('select[name="tipo_reporte"]', 'LIQUIDACIONES')
    
    // Verificar que se muestra la configuración específica para liquidaciones
    await expect(page.locator('text=Configuración para Reporte de Liquidaciones')).toBeVisible()
  })
  
  test('debería permitir configurar período', async ({ page }) => {
    // Seleccionar mes
    await page.selectOption('select[name="mes"]', '1')
    
    // Seleccionar año
    await page.fill('input[name="año"]', '2024')
    
    // Verificar que se muestra el período configurado
    await expect(page.locator('text=Enero 2024')).toBeVisible()
  })
  
  test('debería permitir seleccionar formato de exportación', async ({ page }) => {
    // Seleccionar formato Excel
    await page.selectOption('select[name="formato"]', 'EXCEL')
    
    // Verificar que se muestra la configuración para Excel
    await expect(page.locator('text=Configuración para exportación a Excel')).toBeVisible()
  })
  
  test('debería generar reporte de liquidaciones', async ({ page }) => {
    // Seleccionar tipo de reporte
    await page.selectOption('select[name="tipo_reporte"]', 'LIQUIDACIONES')
    
    // Configurar período
    await page.selectOption('select[name="mes"]', '1')
    await page.fill('input[name="año"]', '2024')
    
    // Seleccionar formato
    await page.selectOption('select[name="formato"]', 'EXCEL')
    
    // Generar reporte
    await page.click('button:has-text("Generar Reporte")')
    
    // Esperar a que se inicie la generación
    await page.waitForTimeout(2000)
    
    // Verificar que se muestra mensaje de generación
    await expect(page.locator('.toast')).toContainText('Generando reporte...')
    
    // Esperar a que se complete la generación
    await page.waitForTimeout(3000)
    
    // Verificar que se muestra mensaje de éxito
    await expect(page.locator('.toast')).toContainText('Reporte generado exitosamente')
  })
  
  test('debería generar reporte PILA', async ({ page }) => {
    // Seleccionar tipo de reporte
    await page.selectOption('select[name="tipo_reporte"]', 'PILA')
    
    // Configurar período
    await page.selectOption('select[name="mes"]', '1')
    await page.fill('input[name="año"]', '2024')
    
    // Seleccionar formato
    await page.selectOption('select[name="formato"]', 'PDF')
    
    // Generar reporte
    await page.click('button:has-text("Generar Reporte")')
    
    // Esperar a que se inicie la generación
    await page.waitForTimeout(2000)
    
    // Verificar que se muestra mensaje de generación
    await expect(page.locator('.toast')).toContainText('Generando reporte PILA...')
    
    // Esperar a que se complete la generación
    await page.waitForTimeout(3000)
    
    // Verificar que se muestra mensaje de éxito
    await expect(page.locator('.toast')).toContainText('Reporte PILA generado exitosamente')
  })
  
  test('debería generar reporte de aportes parafiscales', async ({ page }) => {
    // Seleccionar tipo de reporte
    await page.selectOption('select[name="tipo_reporte"]', 'APORTES_PARAFISCALES')
    
    // Configurar período
    await page.selectOption('select[name="mes"]', '1')
    await page.fill('input[name="año"]', '2024')
    
    // Seleccionar formato
    await page.selectOption('select[name="formato"]', 'EXCEL')
    
    // Generar reporte
    await page.click('button:has-text("Generar Reporte")')
    
    // Esperar a que se inicie la generación
    await page.waitForTimeout(2000)
    
    // Verificar que se muestra mensaje de generación
    await expect(page.locator('.toast')).toContainText('Generando reporte de aportes parafiscales...')
    
    // Esperar a que se complete la generación
    await page.waitForTimeout(3000)
    
    // Verificar que se muestra mensaje de éxito
    await expect(page.locator('.toast')).toContainText('Reporte de aportes parafiscales generado exitosamente')
  })
  
  test('debería mostrar vista previa del reporte', async ({ page }) => {
    // Seleccionar tipo de reporte
    await page.selectOption('select[name="tipo_reporte"]', 'LIQUIDACIONES')
    
    // Configurar período
    await page.selectOption('select[name="mes"]', '1')
    await page.fill('input[name="año"]', '2024')
    
    // Hacer clic en vista previa
    await page.click('button:has-text("Vista Previa")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de vista previa
    await expect(page.locator('.modal')).toContainText('Vista Previa del Reporte')
    await expect(page.locator('.modal')).toContainText('Resumen del Reporte')
    await expect(page.locator('.modal')).toContainText('Total de Empleados')
    await expect(page.locator('.modal')).toContainText('Total Devengado')
    await expect(page.locator('.modal')).toContainText('Total Descuentos')
    await expect(page.locator('.modal')).toContainText('Total Neto')
  })
  
  test('debería permitir configurar columnas del reporte', async ({ page }) => {
    // Seleccionar tipo de reporte
    await page.selectOption('select[name="tipo_reporte"]', 'LIQUIDACIONES')
    
    // Hacer clic en configurar columnas
    await page.click('button:has-text("Configurar Columnas")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de configuración
    await expect(page.locator('.modal')).toContainText('Configurar Columnas del Reporte')
    
    // Seleccionar columnas
    await page.check('input[name="columnas"][value="identificacion"]')
    await page.check('input[name="columnas"][value="nombre"]')
    await page.check('input[name="columnas"][value="cargo"]')
    await page.check('input[name="columnas"][value="salario"]')
    await page.check('input[name="columnas"][value="devengado"]')
    await page.check('input[name="columnas"][value="descuentos"]')
    await page.check('input[name="columnas"][value="neto"]')
    
    // Guardar configuración
    await page.click('.modal button:has-text("Guardar Configuración")')
    
    // Esperar a que se cierre el modal
    await page.waitForTimeout(1000)
    
    // Verificar que se muestra mensaje de éxito
    await expect(page.locator('.toast')).toContainText('Configuración de columnas guardada')
  })
  
  test('debería permitir programar reporte', async ({ page }) => {
    // Seleccionar tipo de reporte
    await page.selectOption('select[name="tipo_reporte"]', 'LIQUIDACIONES')
    
    // Hacer clic en programar reporte
    await page.click('button:has-text("Programar Reporte")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de programación
    await expect(page.locator('.modal')).toContainText('Programar Generación de Reporte')
    
    // Configurar programación
    await page.fill('input[name="nombre_programacion"]', 'Reporte Mensual de Nómina')
    await page.selectOption('select[name="frecuencia"]', 'MENSUAL')
    await page.fill('input[name="dia_mes"]', '25')
    await page.fill('input[name="hora"]', '08:00')
    await page.fill('input[name="email_destino"]', 'admin@empresa.com')
    
    // Programar reporte
    await page.click('.modal button:has-text("Programar")')
    
    // Esperar a que se cierre el modal
    await page.waitForTimeout(1000)
    
    // Verificar que se muestra mensaje de éxito
    await expect(page.locator('.toast')).toContainText('Reporte programado exitosamente')
  })
  
  test('debería manejar errores en la generación de reportes', async ({ page }) => {
    // Intentar generar reporte sin configurar período
    await page.click('button:has-text("Generar Reporte")')
    
    // Esperar a que se muestre el mensaje de error
    await expect(page.locator('.toast')).toContainText('Debe configurar el período del reporte')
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
    await expect(page.locator('button:has-text("Generar Reporte")')).toBeVisible()
  })
})