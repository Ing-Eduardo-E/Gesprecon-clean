/**
 * Pruebas end-to-end para el flujo completo de prestaciones sociales
 */

import { test, expect } from '@playwright/test'

test.describe('Flujo completo de prestaciones sociales', () => {
  test.beforeEach(async ({ page }) => {
    // Navegar a la página de prestaciones
    await page.goto('/nomina/prestaciones')
    
    // Esperar a que cargue la página
    await page.waitForLoadState('networkidle')
  })
  
  test('debería mostrar el título de la página', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Prestaciones Sociales')
  })
  
  test('debería mostrar el botón de calcular prestaciones', async ({ page }) => {
    await expect(page.locator('text=Calcular Prestaciones')).toBeVisible()
  })
  
  test('debería mostrar la sección de filtros', async ({ page }) => {
    await expect(page.locator('text=Filtros de Búsqueda')).toBeVisible()
    await expect(page.locator('label=Empleado')).toBeVisible()
    await expect(page.locator('label=Tipo Prestación')).toBeVisible()
    await expect(page.locator('label=Año')).toBeVisible()
  })
  
  test('debería mostrar la tabla de prestaciones', async ({ page }) => {
    await expect(page.locator('text=Lista de Prestaciones')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=ID')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Empleado')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Tipo')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Período')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Valor')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Estado')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Fecha Cálculo')).toBeVisible()
    await expect(page.locator('role=columnheader >> text=Acciones')).toBeVisible()
  })
  
  test('debería permitir filtrar prestaciones por tipo', async ({ page }) => {
    // Seleccionar tipo 'CESANTIAS'
    await page.selectOption('select[name="tipo_prestacion"]', 'CESANTIAS')
    
    // Esperar a que se filtren los resultados
    await page.waitForLoadState('networkidle')
    
    // Verificar que solo se muestran las prestaciones de cesantías
    const rows = page.locator('tbody tr')
    const rowCount = await rows.count()
    
    for (let i = 0; i < rowCount; i++) {
      const tipoCell = rows.nth(i).locator('td >> nth=2 >> span')
      await expect(tipoCell).toContainText('CESANTIAS')
    }
  })
  
  test('debería permitir filtrar prestaciones por año', async ({ page }) => {
    // Seleccionar año '2024'
    await page.fill('input[name="año"]', '2024')
    
    // Esperar a que se filtren los resultados
    await page.waitForLoadState('networkidle')
    
    // Verificar que se muestra el año filtrado
    const firstRow = page.locator('tbody tr').first()
    await expect(firstRow.locator('td >> nth(3)')).toContainText('2024')
  })
  
  test('debería permitir buscar prestaciones por empleado', async ({ page }) => {
    // Buscar por nombre de empleado
    await page.fill('input[placeholder*="Buscar por empleado"]', 'Juan Pérez')
    
    // Esperar a que se filtren los resultados
    await page.waitForLoadState('networkidle')
    
    // Verificar que se muestra la prestación del empleado buscado
    const firstRow = page.locator('tbody tr').first()
    await expect(firstRow.locator('td >> nth(1)')).toContainText('Juan Pérez')
  })
  
  test('debería mostrar detalles de prestación al hacer clic en ver', async ({ page }) => {
    // Hacer clic en el primer botón de ver detalles
    await page.click('button:has-text("Ver")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de detalles
    await expect(page.locator('.modal')).toContainText('Detalles de Prestación')
    await expect(page.locator('.modal')).toContainText('Información General')
    await expect(page.locator('.modal')).toContainText('Cálculo Detallado')
    await expect(page.locator('.modal')).toContainText('Documentos Generados')
  })
  
  test('debería generar consignación al hacer clic en generar', async ({ page }) => {
    // Hacer clic en el primer botón de generar consignación
    await page.click('button:has-text("Generar Consignación")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de generación
    await expect(page.locator('.modal')).toContainText('Generar Consignación')
    await expect(page.locator('.modal')).toContainText('Datos de la Consignación')
    await expect(page.locator('.modal')).toContainText('Información Bancaria')
  })
  
  test('debería calcular prestaciones al hacer clic en calcular', async ({ page }) => {
    // Hacer clic en el botón de calcular prestaciones
    await page.click('button:has-text("Calcular Prestaciones")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Verificar que se muestra el modal de cálculo
    await expect(page.locator('.modal')).toContainText('Calcular Prestaciones Sociales')
    await expect(page.locator('.modal')).toContainText('Configuración del Cálculo')
    await expect(page.locator('.modal')).toContainText('Empleados a Procesar')
  })
  
  test('debería completar el flujo de cálculo de prestaciones', async ({ page }) => {
    // Hacer clic en calcular prestaciones
    await page.click('button:has-text("Calcular Prestaciones")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Seleccionar tipo de prestación
    await page.selectOption('select[name="tipo_prestacion"]', 'CESANTIAS')
    
    // Seleccionar año
    await page.fill('input[name="año"]', '2024')
    
    // Iniciar cálculo
    await page.click('.modal button:has-text("Iniciar Cálculo")')
    
    // Esperar a que se muestre el progreso
    await page.waitForTimeout(2000)
    await expect(page.locator('.modal')).toContainText('Procesando...')
    
    // Esperar a que se complete el cálculo
    await page.waitForTimeout(3000)
    await expect(page.locator('.modal')).toContainText('Cálculo Completado')
    
    // Cerrar modal
    await page.click('.modal button:has-text("Cerrar")')
    
    // Esperar a que se cierre el modal
    await page.waitForTimeout(1000)
    
    // Verificar que se muestra mensaje de éxito
    await expect(page.locator('.toast')).toContainText('Prestaciones calculadas exitosamente')
  })
  
  test('debería manejar errores en el flujo de cálculo', async ({ page }) => {
    // Hacer clic en calcular prestaciones
    await page.click('button:has-text("Calcular Prestaciones")')
    
    // Esperar a que se abra el modal
    await page.waitForSelector('.modal')
    
    // Intentar iniciar cálculo sin seleccionar tipo
    await page.click('.modal button:has-text("Iniciar Cálculo")')
    
    // Esperar a que se muestre el mensaje de error
    await expect(page.locator('.modal')).toContainText('Debe seleccionar un tipo de prestación')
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
    await expect(page.locator('button:has-text("Calcular Prestaciones")')).toBeVisible()
  })
})