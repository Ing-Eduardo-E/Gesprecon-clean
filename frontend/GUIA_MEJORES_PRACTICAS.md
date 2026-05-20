# 🛡️ Guía de Mejores Prácticas para Prevenir Errores de Sintaxis

## 📋 Resumen del Problema Resuelto

**Error Original:** ReferenceError en `handleRecalcularSaldos` (línea 638)
**Causa Raíz:** Llaves faltantes y duplicadas que rompían el scope de funciones
**Solución:** Corrección de sintaxis + herramientas de prevención automática

## 🔧 Herramientas Implementadas

### 1. Prettier - Formateo Automático
```bash
npm run format        # Formatear todo el código
npm run format:check  # Verificar formato sin cambios
```

### 2. ESLint - Linting
```bash
npm run lint          # Verificar problemas
npm run lint:fix      # Corregir automáticamente
```

### 3. VSCode - Formateo al Guardar
Configurado en `.vscode/settings.json`:
- Formateo automático al guardar
- Corrección de ESLint al guardar
- TypeScript strict mode

## ✅ Checklist Antes de Commit

- [ ] Ejecutar `npm run format` para formatear código
- [ ] Ejecutar `npm run lint:fix` para corregir linting
- [ ] Verificar que no hay errores de TypeScript
- [ ] Todas las funciones tienen sus llaves de cierre
- [ ] No hay llaves duplicadas
- [ ] El código compila sin errores

## 🚀 Extensiones Recomendadas de VSCode

Instaladas automáticamente desde `.vscode/extensions.json`:
- **Prettier** - Formateo automático
- **ESLint** - Linting en tiempo real
- **Error Lens** - Muestra errores inline
- **Tailwind CSS IntelliSense** - Autocompletado de clases
- **ES7+ React/Redux** - Snippets de React

## 📝 Configuración de Prettier

Archivo `.prettierrc`:
```json
{
  "semi": true,              // Siempre usar punto y coma
  "trailingComma": "es5",    // Comas finales en objetos
  "singleQuote": true,       // Comillas simples
  "printWidth": 100,         // Máximo 100 caracteres por línea
  "tabWidth": 2,             // Indentación de 2 espacios
  "bracketSpacing": true,    // Espacios en objetos { foo: bar }
  "arrowParens": "always",   // Siempre paréntesis en arrow functions
  "endOfLine": "lf",         // Line endings Unix
  "bracketSameLine": false   // > en nueva línea en JSX
}
```

## 🎯 Comandos Útiles

```bash
# Desarrollo
npm run dev               # Iniciar servidor de desarrollo

# Linting y Formateo
npm run lint              # Verificar problemas de linting
npm run lint:fix          # Corregir automáticamente
npm run format            # Formatear todo el código
npm run format:check      # Solo verificar formato

# Testing
npm run test              # Ejecutar tests en modo watch
npm run test:run          # Ejecutar tests una vez
npm run test:coverage     # Generar reporte de cobertura

# Build
npm run build             # Build de producción
npm run build:check       # Build con verificación de TypeScript
```

## �� Depuración de Errores Comunes

### Error: "X is not defined"
**Causa:** Función fuera de scope por errores de sintaxis
**Solución:** Verificar llaves de cierre con Prettier

### Error: "Unexpected token"
**Causa:** Sintaxis inválida (llaves mal emparejadas)
**Solución:** `npm run format` para corregir automáticamente

### Error: TypeScript compilation errors
**Causa:** Tipos incompatibles o importaciones incorrectas
**Solución:** `npm run build:check` para ver errores detallados

## 📚 Recursos Adicionales

- [Prettier Docs](https://prettier.io/docs/en/)
- [ESLint Rules](https://eslint.org/docs/latest/rules/)
- [TypeScript Handbook](https://www.typescriptlang.org/docs/handbook/intro.html)
- [React Best Practices](https://react.dev/learn/thinking-in-react)

## 🔄 Workflow Recomendado

1. **Antes de empezar:**
   - Asegurarse de tener las extensiones instaladas
   - Verificar que el formateo automático esté activo

2. **Durante el desarrollo:**
   - Dejar que VSCode formatee automáticamente al guardar
   - Revisar los errores inline de Error Lens
   - Ejecutar tests frecuentemente

3. **Antes de commit:**
   - Ejecutar `npm run format`
   - Ejecutar `npm run lint:fix`
   - Verificar que el build funciona: `npm run build:check`
   - Hacer commit con mensaje descriptivo

4. **Después de pull:**
   - Ejecutar `npm install` si hay cambios en package.json
   - Verificar que todo compile correctamente

## 🎓 Mejores Prácticas de Código

### Funciones Async
```typescript
// ✅ CORRECTO - Siempre con try-catch
const handleAction = async () => {
  try {
    await someAsyncOperation()
    toast.success(\"Operación exitosa\")
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : \"Error desconocido\"
    toast.error(\"Error\", { description: errorMessage })
  }
}

// ❌ INCORRECTO - Sin manejo de errores
const handleAction = async () => {
  await someAsyncOperation()
}
```

### Validaciones
```typescript
// ✅ CORRECTO - Validar datos antes de usar
if (!vigenciaActual || !user?.empresa?.id) {
  toast.error(\"Datos insuficientes\")
  return
}

// ❌ INCORRECTO - Asumir que los datos existen
const resultado = await api.call(vigenciaActual.anio)
```

### Tipado TypeScript
```typescript
// ✅ CORRECTO - Tipos explícitos
interface Props {
  userId: number
  onSuccess: (data: UserData) => void
}

// ❌ INCORRECTO - Usar any
interface Props {
  userId: any
  onSuccess: any
}
```

---

**Última actualización:** 19 de diciembre de 2025
**Autor:** Sistema Gesprecon
