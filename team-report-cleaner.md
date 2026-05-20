# Team Report: Dead Code & Orphan Files (Cleaner Agent)

## Summary

Analysis of `frontend/src/` (901 TS/TSX files) identified **1 dead module**, **2 orphaned Python scripts**, **21 orphan TS/TSX files** (10 unused shadcn/ui components + 11 module-level orphans), **3 `.tsx.backup` files**, **1 `.log` file**, **14 stale `.md` documentation files**, and **1 misplaced directory**. Total removable dead weight: ~45 files.

---

## 1. Legacy modules/auth/ Analysis

**Path:** `frontend/src/modules/auth/index.ts` (single file, 43 lines)

**Contents:** A stub module labeled "Módulo de Autenticación - Stub temporal" that exports:
- `AuthContextType` interface
- `useAuth()` function that returns hardcoded nulls and `console.warn` stubs

**Import search results:** Zero files anywhere in `frontend/src/` import from `modules/auth` or `@/modules/auth`. The grep for both `modules/auth/` and `@/modules/auth` returned no matches.

**Real module:** `frontend/src/modules/autenticacion/` is the active authentication module, exporting `AuthProvider`, `useAuth`, `LoginPage`, `PasswordRecoveryPage`, `WelcomePage`, `CambiarContrasenaRequerida`, auth components, `authService`, and auth types.

**Verdict:** 100% dead code. The stub was never wired in; `modules/autenticacion/` is the real implementation.

**Recommendation:** Delete `frontend/src/modules/auth/` directory entirely.

**Priority: ALTO**

---

## 2. tmpNominaLayout.py

**Path:** `frontend/src/modules/nomina/tmpNominaLayout.py` (66 lines)

**Contents:** A one-shot Python script used to split `NominaLayout.tsx` into `NominaLayout.tsx` + `NominaLayoutHelpers.tsx`. It reads the original file, finds split points by searching for function signatures, then writes two new files. This was a developer tool script, not application code.

**Second Python file found:** `frontend/src/modules/nomina/pages/tmpFixEDV2.py` (45 lines) -- another one-shot script that extracted `EmpleadoDetailView.tsx` from `EmpleadoManagementPage.tsx` using `git show` and `subprocess`. Also a developer refactoring tool.

**Verdict:** Both are orphaned developer utility scripts accidentally left in the React source tree. They have no relation to the frontend build and should not be in `frontend/src/`.

**Recommendation:** Delete both files.

**Priority: ALTO**

---

## 3. Orphan TypeScript/TSX Files

### 3a. Unused shadcn/ui Components (10 files)

These were installed via shadcn/ui CLI but are never imported anywhere in the codebase:

| File | Lines | Priority |
|------|-------|----------|
| `components/ui/aspect-ratio.tsx` | - | BAJO |
| `components/ui/breadcrumb.tsx` | - | BAJO |
| `components/ui/cargo-select.tsx` | - | MEDIO |
| `components/ui/carousel.tsx` | - | BAJO |
| `components/ui/context-menu.tsx` | - | BAJO |
| `components/ui/drawer.tsx` | - | BAJO |
| `components/ui/hover-card.tsx` | - | BAJO |
| `components/ui/input-otp.tsx` | - | BAJO |
| `components/ui/menubar.tsx` | - | BAJO |
| `components/ui/navigation-menu.tsx` | - | BAJO |
| `components/ui/resizable.tsx` | - | BAJO |
| `components/ui/slider.tsx` | - | BAJO |

Note: `cargo-select.tsx` is not a standard shadcn component -- it appears to be a custom component that was never used (Priority MEDIO).

### 3b. Unused Custom Components and Utilities (10 files)

| File | Lines | Notes | Priority |
|------|-------|-------|----------|
| `components/module-selector/ColoredElement.tsx` | - | Not imported anywhere | MEDIO |
| `components/ui/form-components.tsx` | - | Not imported anywhere | MEDIO |
| `components/ui/gesprecon-filters.tsx` | - | Not imported anywhere | MEDIO |
| `modules/centros-costos/styles/centros-costos-classes.ts` | - | Not imported anywhere | MEDIO |
| `modules/contabilidad/pages/ExportacionReportesPage.tsx` | - | Not imported or routed | MEDIO |
| `modules/contratacion/components/documentos/GeneradorDocumentos.tsx` | - | Not imported anywhere | MEDIO |
| `modules/contratacion/contratos/pages/DetalleContratoPage.tsx` | - | Not imported or routed | MEDIO |
| `modules/contratacion/hooks/useSiaObserva.ts` | - | Not imported anywhere | MEDIO |
| `modules/nomina/components/BeneficiarioToEmpleadoHelpers.ts` | 68 | Not imported anywhere | MEDIO |
| `modules/nomina/components/EnhancedForm.tsx` | 477 | Not imported anywhere | ALTO |
| `modules/nomina/components/FechaExpedicionModal.tsx` | 309 | Not imported anywhere (superseded by inline fecha logic in AprobarNominaModal) | ALTO |
| `modules/nomina/components/FlujoDiagramaMejorado.tsx` | 52 | Not imported anywhere | MEDIO |

**Priority: ALTO** for `EnhancedForm.tsx` (477 lines of dead code) and `FechaExpedicionModal.tsx` (309 lines, superseded).

---

## 4. Non-TypeScript Orphan Files

### 4a. Python Scripts (2 files) -- covered in Section 2

| File | Lines | Priority |
|------|-------|----------|
| `modules/nomina/tmpNominaLayout.py` | 66 | ALTO |
| `modules/nomina/pages/tmpFixEDV2.py` | 45 | ALTO |

### 4b. Backup Files (3 files)

| File | Lines | Priority |
|------|-------|----------|
| `modules/nomina/components/EstadoPreparacionNomina.tsx.backup` | 304 | ALTO |
| `modules/presupuestal/disponibilidades/components/VistaPreviewCDP.tsx.backup` | 686 | ALTO |
| `modules/presupuestal/reportes/components/ReporteModificacionesPresupuesto.tsx.backup` | 546 | ALTO |

These are version-controlled anyway via git; the `.backup` copies are redundant.

### 4c. Build Log (1 file)

| File | Priority |
|------|----------|
| `frontend/build_error.log` | MEDIO |

Should be in `.gitignore`, not committed.

### 4d. Stale Documentation Files (14 files)

| File | Priority |
|------|----------|
| `src/Gesprecon/PLAN_REORGANIZACION_MODULOS.md` | ALTO |
| `modules/beneficiarios/README.md` | BAJO |
| `modules/gestion-empresas/README.md` | BAJO |
| `modules/nomina/NOMINA.md` | BAJO |
| `modules/nomina/README.md` | BAJO |
| `modules/presupuestal/catalogos/GUIA_EDICION_MODAL.md` | MEDIO |
| `modules/presupuestal/catalogos/MIGRACION.md` | MEDIO |
| `modules/presupuestal/catalogos/README.md` | BAJO |
| `modules/presupuestal/catalogos/RESUMEN_ACTUALIZACION.md` | MEDIO |
| `modules/presupuestal/catalogos/UBICACION_BOTON_NUEVO_RUBRO.md` | MEDIO |
| `modules/presupuestal/obligaciones/COMPLETADO.md` | MEDIO |
| `modules/presupuestal/obligaciones/INTEGRACION_OP.md` | MEDIO |
| `modules/presupuestal/obligaciones/README_INTEGRACION.md` | MEDIO |
| `modules/presupuestal/obligaciones/RESUMEN_FINAL.md` | MEDIO |
| `modules/presupuestal/presupuesto/README_APROBACIONES.md` | MEDIO |
| `modules/presupuestal/presupuesto/README_TABLAS_CRITICAS.md` | MEDIO |
| `modules/presupuestal/registros/README.md` | BAJO |
| `modules/presupuestal/registros/REFACTORING_SUMMARY.md` | MEDIO |
| `modules/presupuestal/reportes/components/ReporteMovimientosMensuales.README.md` | MEDIO |
| `modules/presupuestal/reportes/INTEGRACION_RUTAS.md` | MEDIO |
| `modules/presupuestal/shared/utils/GUIA_MANEJO_ERRORES_PRESUPUESTALES.md` | MEDIO |
| `styles/README.md` | BAJO |

### 4e. Misplaced Directory

`frontend/src/Gesprecon/` -- contains only `PLAN_REORGANIZACION_MODULOS.md` (428 lines). This appears to be an accidentally created directory inside `src/` that mirrors the project root name.

**Priority: ALTO** -- this directory should not exist inside `frontend/src/`.

---

## Recommended Actions

Ordered by priority and impact:

1. **Delete `frontend/src/modules/auth/`** -- Dead stub module, zero importers, superseded by `modules/autenticacion/`. (ALTO)

2. **Delete Python scripts** -- Remove `tmpNominaLayout.py` and `pages/tmpFixEDV2.py` from the React tree. (ALTO)

3. **Delete `.backup` files** -- Remove all 3 `.tsx.backup` files (1,536 lines total). Git history preserves the originals. (ALTO)

4. **Delete `frontend/src/Gesprecon/`** -- Misplaced directory with stale planning doc. (ALTO)

5. **Delete large orphan components** -- Remove `EnhancedForm.tsx` (477 lines) and `FechaExpedicionModal.tsx` (309 lines) which have no importers. (ALTO)

6. **Audit remaining orphan TS/TSX files** -- Verify with the team whether the 10 other module-level orphans (pages, hooks, helpers) are WIP or truly dead, then delete confirmed dead ones. (MEDIO)

7. **Clean unused shadcn/ui components** -- Delete the 11 unused UI primitives. They can be re-added via `npx shadcn@latest add <component>` if needed later. (BAJO)

8. **Clean stale `.md` files** -- Review and remove the 14+ stale documentation/planning files scattered in `modules/`. (BAJO)

9. **Add `build_error.log` to `.gitignore`** and delete the committed copy. (BAJO)
