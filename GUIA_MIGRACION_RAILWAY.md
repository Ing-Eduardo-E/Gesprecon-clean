# 📦 Guía de Migración de Datos Local → Railway

## Descripción
Este documento te guiará para migrar todos los datos de tu base de datos PostgreSQL local a Railway, para que puedas mostrar tu aplicación con datos reales esta tarde.

## ⚠️ Requisitos Previos

1. **PostgreSQL instalado localmente** (ya lo tienes)
2. **Base de datos local con datos** (`gesprecon_db`)
3. **Proyecto en Railway con PostgreSQL** configurado
4. **Acceso a las credenciales de Railway**

## 📋 Pasos para la Migración

### 1️⃣ Obtener Credenciales de Railway

1. Ve a [Railway.app](https://railway.app)
2. Abre tu proyecto
3. Haz clic en el servicio **PostgreSQL**
4. Ve a la pestaña **Variables** o **Connect**
5. Anota las siguientes credenciales:
   - `PGHOST` (Host)
   - `PGPORT` (Puerto)
   - `PGUSER` (Usuario)
   - `PGPASSWORD` (Contraseña)
   - `PGDATABASE` (Nombre de la base de datos)

**Ejemplo:**
```
PGHOST=monorail.proxy.rlwy.net
PGPORT=12345
PGUSER=postgres
PGPASSWORD=abc123xyz789
PGDATABASE=railway
```

### 2️⃣ Ejecutar el Script de Migración

1. Abre **PowerShell** en el directorio del proyecto:
   ```powershell
   cd I:\Proyectos2025\Gesprecon
   ```

2. Ejecuta el script de migración:
   ```powershell
   .\migrar_a_railway.ps1
   ```

3. El script te pedirá:
   - **Contraseña PostgreSQL local**: Presiona Enter para usar `root123` (o ingresa tu contraseña)
   - **Credenciales de Railway**: Ingresa los datos que anotaste en el paso 1

4. El script hará lo siguiente:
   - ✅ Exportar tu base de datos local a un archivo SQL
   - ✅ Verificar la conexión con Railway
   - ✅ Importar todos los datos a Railway
   - ✅ Confirmar que todo se migró correctamente

### 3️⃣ Verificar la Migración

1. Ve a tu aplicación en Vercel
2. Inicia sesión con tus credenciales
3. Verifica que puedes ver:
   - Usuarios
   - Rubros presupuestales
   - CDPs
   - Registros presupuestales
   - Demás datos

## 🔧 Solución de Problemas

### Error: "No se puede conectar a Railway"
- Verifica que las credenciales sean correctas
- Asegúrate de que Railway permite conexiones externas
- Comprueba tu conexión a internet

### Error: "No se puede exportar la base de datos local"
- Verifica que PostgreSQL esté corriendo localmente
- Confirma que la contraseña sea correcta (`root123`)
- Asegúrate de que la base de datos `gesprecon_db` existe

### Error durante la importación
- El script guarda un archivo de respaldo
- Puedes intentar importarlo manualmente usando:
  ```powershell
  $env:PGPASSWORD="tu_password_railway"
  & "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h monorail.proxy.rlwy.net -p 12345 -d railway -f railway_migration_YYYYMMDD_HHMMSS.sql
  ```

## 📊 ¿Qué se Migra?

El script migra **TODOS** los datos de tu base de datos local, incluyendo:

- ✅ Usuarios y permisos
- ✅ Empresas y configuraciones
- ✅ Rubros presupuestales
- ✅ CDPs (Certificados de Disponibilidad Presupuestal)
- ✅ Registros Presupuestales (RP)
- ✅ Beneficiarios y deudores
- ✅ Nómina
- ✅ Contabilidad
- ✅ Todas las relaciones y datos históricos

## ⏱️ Tiempo Estimado

- Exportación local: **1-2 minutos**
- Verificación de conexión: **10 segundos**
- Importación a Railway: **3-5 minutos**

**Total: ~5-8 minutos**

## 🎯 Después de la Migración

1. ✅ Tus datos estarán disponibles en Railway
2. ✅ Tu aplicación en Vercel podrá acceder a ellos automáticamente
3. ✅ Podrás demostrar la aplicación con datos reales
4. ✅ No necesitas hacer cambios en el código

## 📝 Notas Importantes

- ⚠️ La migración **sobrescribe** los datos existentes en Railway
- 💾 Se crea un archivo de respaldo local por seguridad
- 🔒 Las contraseñas no se muestran en pantalla
- 🔄 Puedes ejecutar la migración múltiples veces si es necesario

## 🆘 ¿Necesitas Ayuda?

Si encuentras algún problema:
1. Lee el mensaje de error cuidadosamente
2. Verifica la sección de "Solución de Problemas"
3. Revisa que las credenciales de Railway sean correctas
4. Asegúrate de tener conexión a internet

---

**¡Listo!** Con esto podrás migrar tus datos en pocos minutos y mostrar tu aplicación esta tarde. 🚀
