# Guía de Usuario — Módulo Beneficiarios

> Esta guía está dirigida a usuarios finales del sistema GESPRECON.
> No requiere conocimientos técnicos.
> Si eres desarrollador, consulta también [`README.md`](./README.md),
> [`API.md`](./API.md) y [`EXCEL.md`](./EXCEL.md).

---

## 1. ¿Qué es un Beneficiario?

Un **Beneficiario** es cualquier persona o entidad que recibe un pago,
firma un contrato o aparece en algún documento financiero de la
entidad: empleados, contratistas, proveedores, pensionados, aprendices,
ESAL, entidades públicas, etc.

El módulo centraliza esta información para que todos los demás módulos
(Nómina, Presupuestal, Contratación, Comercial, Contabilidad,
Deudores) lo consulten desde un único lugar.

### Tipos de beneficiario soportados

- `EMPLEADO`, `PENSIONADO`, `APRENDIZ` → vinculados a Nómina
- `CONTRATISTA`, `INTERVENTOR`, `CONSORCIO_UNION_TEMPORAL`, `ESAL` →
  vinculados a Contratación
- `PROVEEDOR`, `PERSONA_NATURAL_INDEPENDIENTE` → uso general
- `ENTIDAD_PUBLICA`, `ENTIDAD_SEGURIDAD_SOCIAL`, `ENTIDAD_FINANCIERA` →
  contrapartes institucionales
- `BENEFICIARIO_TRANSFERENCIA`, `TERCERO`, `OTRO` → casos especiales

---

## 2. Crear un beneficiario

1. Ingresa a **Beneficiarios → Nuevo**.
2. Elige el **Tipo de beneficiario** (define qué campos serán
   obligatorios).
3. Elige **Persona natural** o **Persona jurídica**.
4. Diligencia:
   - **Identificación**: tipo (CC, NIT, CE, PASAPORTE, TI) y número.
     Para NIT incluye el dígito de verificación: `900123456-7`.
   - **Nombres / Razón social**: según sea persona natural o jurídica.
   - **Dirección** (obligatoria, mínimo 10 caracteres).
   - **Ciudad / Departamento / Teléfono / Email** (opcionales pero
     recomendados).
5. Si es `EMPLEADO`, completa **Cargo** y **Clase de empleado**.
6. Guarda. El sistema valida y muestra un mensaje verde si todo OK.

### Errores comunes al crear

| Mensaje | Significado |
|---------|-------------|
| "Identificación ya registrada" | Otro beneficiario en tu empresa tiene esa cédula/NIT |
| "NIT con dígito de verificación inválido" | El DV no coincide con el cálculo DIAN |
| "La dirección debe tener al menos 10 caracteres" | Completa la dirección |
| "El tipo EMPLEADO requiere clase_empleado" | Selecciona la clase desde el desplegable |

---

## 3. Buscar y filtrar

En la lista principal puedes:

- **Buscar** por nombre, identificación, email, dirección (caja
  superior).
- Filtrar por **tipo**, **persona**, **estado** (ACTIVO/INACTIVO),
  **ciudad**, **departamento**, **banco**, **fecha de creación**.
- Ver **solo responsables** (empleados activos) con un toggle —
  útil cuando vas a asignar responsable en un CDP/RP/OP.
- Ordenar por apellido, razón social o fecha.

Los filtros se combinan: por ejemplo, "Tipo = PROVEEDOR" + "Estado =
ACTIVO" + "Ciudad contiene 'Bogotá'".

---

## 4. Editar un beneficiario

1. Abre el detalle desde la lista.
2. Pulsa **Editar**.
3. Modifica los campos necesarios y guarda.

### Restricciones importantes

- **No puedes cambiar el `Tipo de beneficiario`** si tiene
  documentos vinculados activos (contratos vigentes, CDPs, RPs, OPs no
  anulados, supervisiones activas). El sistema mostrará qué relaciones
  bloquean el cambio.
- Los cambios en datos bancarios de un EMPLEADO se sincronizan
  automáticamente con su registro en Nómina.

---

## 5. Activar / Inactivar

- Un beneficiario **inactivo** no aparece en los desplegables de
  CDP/RP/OP, pero sigue en la BD para auditoría.
- Para inactivar: detalle → **Inactivar**.
- Para reactivar: detalle → **Activar**.

> **Sugerencia**: usa "Inactivar" en lugar de "Eliminar" siempre que
> sea posible. Eliminar es irreversible y solo está permitido si no
> hay relaciones.

---

## 6. Eliminar un beneficiario

1. Detalle → **Eliminar** → confirmar.
2. Si tiene relaciones, el sistema mostrará un listado por módulo
   (nómina, presupuesto, contabilidad, contratación, etc.) y la
   eliminación quedará bloqueada.

> **Alternativa segura**: inactiva en vez de eliminar.

---

## 7. Carga masiva desde Excel

### Paso 1 — Descargar plantilla

**Beneficiarios → Importar Excel → Descargar plantilla.**

Obtienes un archivo `plantilla_beneficiarios_<fecha>.xlsx` con:

- Hoja **Beneficiarios** (donde diligencias).
- Hoja **Instrucciones** (lee primero).
- Hoja **Tipos_Validos** (valores aceptados).

### Paso 2 — Diligenciar

- No modifiques los encabezados ni el orden de las columnas.
- Una fila por beneficiario, desde la fila 2.
- Usa los desplegables de las celdas (azul/verde/naranja) para los
  campos con catálogo.
- Detalle de cada columna: [`EXCEL.md`](./EXCEL.md#hoja-1--beneficiarios).

### Paso 3 — Importar

1. **Beneficiarios → Importar Excel → Seleccionar archivo**.
2. Elige el **modo de importación**:
   - **Estricto** *(recomendado para migraciones)*: si una fila falla,
     se rechaza el archivo completo. Nada se persiste.
   - **Tolerante**: las filas válidas se importan, las inválidas se
     reportan pero no detienen las demás.
3. Pulsa **Importar**.

### Paso 4 — Revisar el reporte

El sistema muestra:

- **Total**: filas leídas.
- **Creados**: beneficiarios nuevos persistidos.
- **Omitidos**: ya existían en tu empresa.
- **Errores**: fallaron validación (con motivo).
- **Rolled back**: en modo Estricto, si hubo errores, se revirtió
  todo (`creados = 0`).

Cada fila tiene línea de detalle: número, identificación, status y
mensaje. Descarga este reporte si necesitas compartirlo con TI.

> **Sugerencia**: ejecuta primero en modo **Tolerante** sobre una
> copia para detectar todos los errores; corrige el Excel y luego
> ejecuta en modo **Estricto** para la carga real.

---

## 8. Exportar a Excel

1. Aplica los filtros que necesites en la lista.
2. Pulsa **Exportar**.
3. Elige el subconjunto:
   - **Todos los filtrados**: respeta filtros activos.
   - **Solo responsables**: empleados y contratistas activos.
   - **Solo activos**: cualquier tipo con estado ACTIVO.

El archivo descargado tiene el mismo formato que la plantilla y puede
**re-importarse** tras edición (útil para correcciones masivas).

---

## 9. Preguntas frecuentes

**¿Puedo tener el mismo NIT en dos empresas diferentes?**
Sí. El sistema es multi-empresa y los beneficiarios son aislados por
empresa.

**¿Qué pasa si me equivoco al crear un beneficiario?**
Edítalo. Si las relaciones bloquean el cambio del tipo, inactívalo y
crea uno nuevo correcto (manteniendo el historial).

**¿Por qué no veo a un empleado en el desplegable de "Responsable"?**
Porque su `Estado` está en INACTIVO o porque su tipo no es EMPLEADO ni
CONTRATISTA.

**¿La importación crea empleados de nómina automáticamente?**
No. Solo crea registros en Beneficiarios. La vinculación con el
módulo Nómina (alta de empleado, contratos laborales, etc.) se hace
desde el módulo Nómina.

**¿Cuánto demora una carga de 1000 filas?**
Entre 20 y 60 segundos, según el modo y la cantidad de validaciones
cruzadas.

---

## 10. Soporte

- Verifica primero los mensajes de error: suelen ser autoexplicativos.
- Si el problema persiste, contacta al equipo de TI con:
  - Captura de pantalla del error.
  - Archivo `.xlsx` (si es una importación).
  - Hora y nombre de usuario.
