/**
 * Página principal de Rubros Presupuestales
 * Permite seleccionar entre creación de Ingresos y Gastos
 * Consolidada dentro del módulo presupuestal para mejor cohesión
 */

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { cn } from '@/lib/theme';
import {
  TrendingUp,
  TrendingDown,
  Calculator,
  ArrowLeft,
  AlertTriangle,
  Info,
  RefreshCw,
  X,
  Check,
  FileText,
} from 'lucide-react';
import { useTutorial } from '@/hooks/tutorials/useTutorial';
import { rubrosPresupuestalesTutorial } from '@/hooks/tutorials/tutorialConfigs';
import { useUserPreferences } from '@/contexts/UserPreferencesContext';

// ── Constantes de estilo reutilizables (Variables CSS presupuestal) ──────
const S = {
  // Contenedores
  card: 'bg-pres-bg-card border-pres-border transition-colors',
  cardHover: 'bg-pres-bg-card border-pres-border transition-all duration-200 hover:shadow-md',
  inset: 'bg-pres-bg-inset transition-colors',
  // Bordes
  border: 'border-pres-border',
  borderSubtle: 'border-pres-border-subtle',
  separator: 'bg-pres-border',
  // Texto
  text: 'text-pres-text transition-colors',
  textSecondary: 'text-pres-text-secondary transition-colors',
  textMuted: 'text-pres-text-muted transition-colors',
  // Botones outline
  btnOutline: 'border-pres-border hover:bg-pres-bg-inset transition-colors',
} as const;

// Imports internos del módulo presupuestal
import { GestionRubrosForm } from '../components/forms';
import { TipoPresupuesto } from '../../shared/types/presupuestal.types';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import { AprobarPresupuestoModal } from '../components/AprobarPresupuestoModal';
import { useAprobaciones } from '../hooks/useAprobaciones';
import { useResumenPresupuestal } from '../../hooks/useResumenPresupuestal';
import { toast } from 'sonner';
import { Lock } from 'lucide-react';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { useSincronizarRubros } from '../../ingresos/hooks';
import { rubrosService } from '../services/rubrosService';
import { logger } from '@/utils/logger'

type VistaActual = 'selector' | 'formulario';


interface RubrosPresupuestalesPageProps {
  /** Callback opcional para cerrar (si se usa como subcomponente) */
  onCerrar?: () => void;
}

export function RubrosPresupuestalesPage({ onCerrar }: RubrosPresupuestalesPageProps = {}) {
  const [tipoSeleccionado, setTipoSeleccionado] = useState<TipoPresupuesto | null>(null);
  const [vistaActual, setVistaActual] = useState<VistaActual>('selector');
  const [modalAprobarOpen, setModalAprobarOpen] = useState(false);
  const [recalculando, setRecalculando] = useState(false);
  const [generandoResolucion, setGenerandoResolucion] = useState(false);

  // Navegación
  const navigate = useNavigate();

  // Hook de preferencias de usuario para formateo
  const { formatNumber } = useUserPreferences();

  /** Handler para cerrar la página */
  const handleCerrar = useCallback(() => {
    if (onCerrar) onCerrar();
    else navigate(-1);
  }, [onCerrar, navigate]);

  // Obtener vigencia actual del contexto
  const { vigenciaActual } = useVigenciaContext();

  // Obtener usuario autenticado
  const { user } = useAuth();

  // Hook de tutoriales
  const { startTutorial } = useTutorial();

  // Hook de aprobaciones
  const {
    cargando: cargandoAprobaciones,
    aprobarPresupuesto,
    desaprobarPresupuesto,
    estaAprobado,
    estaModoPostAprobacion,
    cargarEstadosActuales,
  } = useAprobaciones(vigenciaActual?.anio || null);

  // Hook para resumen presupuestal — fuente canónica de totales (calcula en backend con activo=True)
  const {
    datos: resumenDatos,
    cargando: cargandoResumen,
    actualizar: actualizarResumen
  } = useResumenPresupuestal(vigenciaActual?.anio);

  // Hook para sincronizar rubros con proyecciones de ingresos
  const { mutateAsync: sincronizarRubros, isPending: sincronizando } = useSincronizarRubros();

  // Verificar si ambos presupuestos están aprobados
  const ingresosAprobados = estaAprobado(TipoPresupuesto.INGRESO, vigenciaActual?.anio || 0);
  const gastosAprobados = estaAprobado(TipoPresupuesto.GASTO, vigenciaActual?.anio || 0);
  const ambosAprobados = ingresosAprobados && gastosAprobados;

  const handleSeleccionTipo = useCallback((tipo: TipoPresupuesto) => {
    setTipoSeleccionado(tipo);
    setVistaActual('formulario');
  }, []);

  const handleVolver = useCallback(() => {
    setVistaActual('selector');
    setTipoSeleccionado(null);
    // Refrescar resumen para que las tarjetas muestren los últimos datos
    actualizarResumen();
  }, [actualizarResumen]);

  // Handler para aprobar ambos presupuestos
  // Handler para aprobar ambos presupuestos
  const handleAprobarGeneral = useCallback(() => {
    setModalAprobarOpen(true);
  }, []);

  // Handler para desaprobar ambos presupuestos
  const handleDesaprobarGeneral = useCallback(async () => {
    try {
      if (!vigenciaActual) {
        toast.error('Error', { description: 'No hay vigencia seleccionada' });
        return;
      }

      if (!user?.empresa?.id) {
        toast.error('Error', { description: 'No se pudo obtener la empresa del usuario' });
        return;
      }

      // Confirmar con el usuario con advertencia clara según tipo
      const mensaje = `⚠️ DESAPROBACIÓN DE PRESUPUESTOS

� Esta acción permite:
   • Crear nuevos rubros (ej: regalías, nuevas fuentes)
   • Modificar presupuesto inicial de rubros existentes
   • Eliminar rubros que no tengan ejecución

📗 INGRESOS - Se puede desaprobar si:
   • No hay recaudos registrados (ejecutado = 0)

📕 GASTOS - Se puede desaprobar si:
   • No hay CDPs certificados activos
   • No hay RPs expedidos (ejecutado = 0)

🔄 Recuerde: Luego de realizar los cambios, debe volver a aprobar los presupuestos.

¿Está seguro de desaprobar los presupuestos?`;

      if (!confirm(mensaje)) {
        return;
      }

      const resultados = { ingresos: false, gastos: false };
      const errores: string[] = [];

      // Desaprobar INGRESOS (solo si está aprobado)
      if (ingresosAprobados) {
        try {
          await desaprobarPresupuesto(
            user.empresa.id,
            TipoPresupuesto.INGRESO,
            vigenciaActual.anio,
            'Desaprobación para modificaciones'
          );
          resultados.ingresos = true;
        } catch (error: unknown) {
          const backendError = error?.response?.data;
          const errorMsg = backendError?.error || backendError?.detail || backendError?.message || 'Error desconocido';
          errores.push(`INGRESOS: ${errorMsg}`);
        }
      } else {
        resultados.ingresos = true; // Ya estaba desaprobado
      }

      // Desaprobar GASTOS (solo si está aprobado)
      if (gastosAprobados) {
        try {
          await desaprobarPresupuesto(
            user.empresa.id,
            TipoPresupuesto.GASTO,
            vigenciaActual.anio,
            'Desaprobación para modificaciones'
          );
          resultados.gastos = true;
        } catch (error: unknown) {
          const backendError = error?.response?.data;
          const errorMsg = backendError?.error || backendError?.detail || backendError?.message || 'Error desconocido';
          errores.push(`GASTOS: ${errorMsg}`);
        }
      } else {
        resultados.gastos = true; // Ya estaba desaprobado
      }

      // Mostrar resultado consolidado
      if (resultados.ingresos && resultados.gastos) {
        // Forzar refresco del estado de aprobaciones y resumen
        await cargarEstadosActuales();
        actualizarResumen();
        
        toast.success('Presupuestos desaprobados exitosamente', {
          description: 'Ahora puede modificar los rubros de ambos presupuestos',
        });
      } else if (resultados.ingresos || resultados.gastos) {
        // Parcialmente exitoso - también refrescar estado
        await cargarEstadosActuales();
        actualizarResumen();
        
        const exitosos = [];
        if (resultados.ingresos) exitosos.push('INGRESOS');
        if (resultados.gastos) exitosos.push('GASTOS');
        
        toast.warning('Desaprobación parcial', {
          description: `Se desaprobó: ${exitosos.join(', ')}. Errores: ${errores.join('; ')}`,
          duration: 8000,
        });
      } else {
        // Todos fallaron
        toast.error('No se pudieron desaprobar los presupuestos', {
          description: errores.join('; '),
          duration: 8000,
        });
      }
    } catch (error: unknown) {
      logger.error('Error desaprobando presupuesto:', error);
      toast.error('Error inesperado', {
        description: 'Ocurrió un error al intentar desaprobar los presupuestos',
      });
    }
  }, [vigenciaActual, user, ingresosAprobados, gastosAprobados, desaprobarPresupuesto, cargarEstadosActuales, actualizarResumen]);

  // Handler para exportar rubros a Excel
  const handleExportarExcel = useCallback(async (tipo: TipoPresupuesto) => {
    try {
      if (!vigenciaActual) {
        toast.error('Error', { description: 'No hay vigencia seleccionada' });
        return;
      }

      toast.info('Generando archivo', {
        description: `Exportando rubros de ${tipo === TipoPresupuesto.INGRESO ? 'ingresos' : 'gastos'}...`,
      });

      await rubrosService.exportarRubrosExcel(tipo, vigenciaActual.anio);

      toast.success('Exportación exitosa', {
        description: `Archivo CSV descargado. Puedes modificarlo e importarlo en otra vigencia.`,
      });
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : 'No se pudo exportar el archivo';
      toast.error('Error al exportar', {
        description: errorMessage,
      });
    }
  }, [vigenciaActual]);

  const handleExportarPresupuestoExcel = useCallback(async () => {
    if (!vigenciaActual) return;
    setGenerandoResolucion(true);
    try {
      await rubrosService.exportarPresupuestoExcel(vigenciaActual.anio);
      toast.success('Excel generado', {
        description: 'Presupuesto de ingresos y gastos descargado.',
      });
    } catch {
      toast.error('Error al exportar el presupuesto');
    } finally {
      setGenerandoResolucion(false);
    }
  }, [vigenciaActual]);

  // Handler para recalcular saldos presupuestales
  const handleRecalcularSaldos = useCallback(async () => {
    try {
      if (!vigenciaActual) {
        toast.error('Error', { description: 'No hay vigencia seleccionada' });
        return;
      }

      if (!user?.empresa?.id) {
        toast.error('Error', { description: 'No se pudo obtener la empresa del usuario' });
        return;
      }

      // Confirmar con el usuario
      const confirmar = window.confirm(
        `⚙️ HERRAMIENTA DE CORRECCIÓN DE SALDOS\n\n` +
          `Esta herramienta recalculará los campos presupuesto_actual y disponible ` +
          `de todos los rubros basándose en las modificaciones ejecutadas.\n\n` +
          `Útil cuando se detectan discrepancias en los saldos.\n\n` +
          `¿Desea continuar?`
      );

      if (!confirmar) {
        return;
      }

      setRecalculando(true);

      toast.info('Recalculando saldos', {
        description: 'Procesando rubros presupuestales...',
      });

      const resultado = await rubrosService.recalcularSaldos({
        empresaId: user.empresa.id,
        vigencia: vigenciaActual.anio,
      });

      if (resultado.data.rubros_corregidos > 0) {
        toast.success('Recálculo completado', {
          description: `${resultado.data.rubros_corregidos} rubro(s) corregido(s) de ${resultado.data.rubros_procesados} procesados.`,
          duration: 5000,
        });

        // Mostrar detalles de correcciones
        if (resultado.data.rubros_detalle.length > 0) {
          logger.debug('📊 Rubros corregidos:', resultado.data.rubros_detalle);

          // Recargar datos
          window.location.reload();
        }
      } else {
        toast.success('Verificación completada', {
          description: `Todos los rubros están correctos. ${resultado.data.rubros_procesados} rubros verificados.`,
        });
      }
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : 'No se pudieron recalcular los saldos';
      toast.error('Error al recalcular saldos', {
        description: errorMessage,
      });
    } finally {
      setRecalculando(false);
    }
  }, [vigenciaActual, user]);

  // Handler para confirmar aprobación de ambos presupuestos
  const handleConfirmarAprobacion = useCallback(async (observaciones: string) => {
    try {
      if (!vigenciaActual) {
        toast.error('Error', { description: 'No hay vigencia seleccionada' });
        return;
      }

      if (!user?.empresa?.id) {
        toast.error('Error', { description: 'No se pudo obtener la empresa del usuario' });
        return;
      }

      // Aprobar INGRESOS
      await aprobarPresupuesto({
        empresa_id: user.empresa.id,
        vigencia: vigenciaActual.anio,
        tipo_presupuesto: TipoPresupuesto.INGRESO,
        usuario: user.email,
        observaciones,
      });

      // SINCRONIZAR RUBROS → PROYECCIONES AUTOMÁTICAMENTE (OPCIONAL)
      // Solo sincronizar si el endpoint existe
      try {
        const resultado = await sincronizarRubros(vigenciaActual.anio);
        logger.debug('✅ Sincronización de proyecciones:', resultado);
        toast.info('Proyecciones creadas', {
          description: `${resultado.proyecciones_creadas} proyecciones generadas desde rubros de ingresos`,
        });
      } catch (syncError: unknown) {
        // Si el endpoint no existe (404), continuar sin mostrar error
        if (syncError?.response?.status === 404) {
          logger.debug('ℹ️ Endpoint de sincronización no disponible, continuando...');
        } else {
          logger.error('⚠️ Error al sincronizar proyecciones:', syncError);
          toast.warning('Proyecciones no generadas', {
            description:
              'Los rubros se aprobaron pero las proyecciones no se crearon. Sincroniza manualmente.',
          });
        }
      }

      // Aprobar GASTOS
      await aprobarPresupuesto({
        empresa_id: user.empresa.id,
        vigencia: vigenciaActual.anio,
        tipo_presupuesto: TipoPresupuesto.GASTO,
        usuario: user.email,
        observaciones,
      });

      toast.success('Presupuestos aprobados exitosamente', {
        description: 'Tanto Ingresos como Gastos han sido aprobados y bloqueados',
      });
      setModalAprobarOpen(false);
      
      // Forzar refresco del estado de aprobaciones y resumen
      await cargarEstadosActuales();
      actualizarResumen();
    } catch (error: unknown) {
      // Extraer mensaje detallado del backend si está disponible
      const backendError = error?.response?.data;
      let errorMessage = 'No se pudieron aprobar los presupuestos';
      
      // El backend puede retornar diferentes formatos de error
      if (backendError?.error) {
        // Formato estándar del backend: {success: false, error: '...'}
        errorMessage = backendError.error;
      } else if (backendError?.detail) {
        // Formato DRF
        errorMessage = backendError.detail;
      } else if (backendError?.message) {
        // Formato alternativo
        errorMessage = backendError.message;
      } else if (backendError?.errores) {
        // Errores de validación del serializer
        errorMessage = JSON.stringify(backendError.errores);
      } else if (error instanceof Error) {
        errorMessage = error.message;
      }
      
      logger.error('Error aprobando presupuesto:', error);
      logger.error('Detalle del error backend:', backendError);
      
      // También refrescar estado después del error para sincronizar UI
      await cargarEstadosActuales();
      
      toast.error('Error al aprobar presupuestos', {
        description: errorMessage,
        duration: 10000,
      });
    }
  }, [vigenciaActual, user, aprobarPresupuesto, sincronizarRubros, cargarEstadosActuales, actualizarResumen]);

  if (vistaActual === 'formulario' && tipoSeleccionado) {
    const isIngreso = tipoSeleccionado === TipoPresupuesto.INGRESO;
    return (
      <div className="space-y-4 bg-pres-bg p-6 rounded-lg transition-colors">
        {/* Header con botón de regreso */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="outline"
              size="sm"
              onClick={handleVolver}
              className={cn('h-9 px-3 gap-2 rounded', S.btnOutline)}
            >
              <ArrowLeft className="h-4 w-4" />
              <span className="pres-code">Volver</span>
            </Button>
            <div>
              <span className="pres-code text-pres-accent-blue transition-colors">
                [SYSTEM:PRESUPUESTAL]
              </span>
              <h1 className={cn('pres-value text-xl', S.text)}>
                CREAR RUBROS - {isIngreso ? 'INGRESOS' : 'GASTOS'}
              </h1>
              <p className={cn('pres-description', S.textSecondary)}>
                Gestión de {isIngreso ? 'ingresos' : 'gastos'} presupuestales
              </p>
            </div>
          </div>
          <Badge
            className={cn(
              'pres-code px-3 py-1 rounded transition-colors border',
              isIngreso
                ? 'bg-green-100 dark:bg-green-900/30 text-pres-accent-green border-green-200 dark:border-green-700'
                : 'bg-red-100 dark:bg-red-900/30 text-pres-accent-red border-red-200 dark:border-red-700'
            )}
          >
            {isIngreso ? 'Ingresos' : 'Gastos'}
          </Badge>
        </div>

        {/* Formulario integrado */}
        <div className={cn('rounded-lg border', S.card)}>
          <GestionRubrosForm tipoPresupuesto={tipoSeleccionado} estaAprobado={estaAprobado} estaModoPostAprobacion={estaModoPostAprobacion} />
        </div>
      </div>
    );
  }

  // Totales y conteos desde el resumen del backend (fuente canónica, incluye solo activo=True)
  const totalIngresos = resumenDatos?.ingresos.total || 0;
  const totalGastos = resumenDatos?.gastos.total || 0;
  const rubrosIngresosCount = resumenDatos?.ingresos.cantidad || 0;
  const rubrosGastosCount = resumenDatos?.gastos.cantidad || 0;
  const balance = totalIngresos - totalGastos;
  const presupuestoBalanceado = balance === 0 && totalIngresos > 0;

  return (
    <div className="space-y-4 relative bg-pres-bg p-6 rounded-lg transition-colors">
      {/* Header principal con código del sistema */}
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <span className="pres-code text-pres-accent-blue transition-colors">
            [SYSTEM:PRESUPUESTAL]
          </span>
          <h1 className={cn('pres-value text-2xl', S.text)}>
            RUBROS PRESUPUESTALES
          </h1>
          <p className={cn('pres-description', S.textSecondary)}>
            Gestión integral de ingresos y gastos presupuestales según clasificación CCPET
          </p>
        </div>
        <div className="flex items-center gap-2">
          {/* Botón de ayuda/tutorial */}
          <Button
            variant="outline"
            size="sm"
            onClick={() => startTutorial(rubrosPresupuestalesTutorial, true)}
            className={cn('h-8 px-3 gap-2 rounded hover:bg-pres-bg-inset hover:border-pres-accent-blue', S.border)}
            title="Ver tutorial de ayuda"
          >
            <Info className="h-4 w-4 text-pres-accent-blue" />
            <span className={cn('pres-code', S.text)}>Ayuda</span>
          </Button>
          {/* Botón de cerrar */}
          <Button
            variant="ghost"
            size="sm"
            onClick={handleCerrar}
            className="h-8 w-8 p-0 bg-red-100 dark:bg-red-900/30 hover:bg-red-200 dark:hover:bg-red-900/50 rounded transition-colors"
            title="Cerrar y volver"
          >
            <X className="h-4 w-4 text-pres-accent-red" />
          </Button>
        </div>
      </div>

      {/* Resumen presupuestal */}
      {vigenciaActual ? (
        <div
          className={cn('rounded-lg border p-4', S.card)}
          data-tutorial="resumen-presupuestal"
        >
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-8 flex-wrap">
              {/* Vigencia */}
              <div className="space-y-0.5">
                <span className={cn('pres-code', S.textMuted)}>
                  VIGENCIA FISCAL
                </span>
                <div className="pres-value text-3xl text-pres-accent-blue transition-colors">
                  {vigenciaActual.anio}
                </div>
              </div>
              {/* Total Ingresos */}
              <div className="space-y-0.5">
                <span className="pres-code text-pres-accent-green transition-colors">
                  TOTAL INGRESOS
                </span>
                <div className="pres-value text-xl text-pres-accent-green transition-colors">
                  {formatNumber(totalIngresos)}
                </div>
              </div>
              {/* Total Gastos */}
              <div className="space-y-0.5">
                <span className="pres-code text-pres-accent-red transition-colors">
                  TOTAL GASTOS
                </span>
                <div className="pres-value text-xl text-pres-accent-red transition-colors">
                  {formatNumber(totalGastos)}
                </div>
              </div>
              {/* Balance */}
              <div className="space-y-0.5">
                <span className={cn('pres-code', S.textMuted)}>
                  BALANCE
                </span>
                <div className={`pres-value text-xl transition-colors ${
                  balance === 0
                    ? 'text-pres-text'
                    : balance > 0
                      ? 'text-pres-accent-green'
                      : 'text-pres-accent-red'
                }`}>
                  {formatNumber(balance)}
                </div>
              </div>
            </div>
            {/* Badge de balance */}
            {presupuestoBalanceado && (
              <div className="flex items-center gap-2 px-3 py-1.5 bg-green-100 dark:bg-green-900/30 rounded transition-colors">
                <Check className="h-4 w-4 text-pres-accent-green" />
                <span className="pres-code text-pres-accent-green">
                  Presupuesto Balanceado
                </span>
              </div>
            )}
          </div>
        </div>
      ) : (
        <Alert className="bg-amber-50 dark:bg-amber-900/20 border-amber-200 dark:border-amber-700 transition-colors">
          <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
          <AlertDescription className="text-amber-800 dark:text-amber-300">
            No hay vigencia fiscal activa. Por favor, selecciona o crea una vigencia desde el menú
            de Configuración.
          </AlertDescription>
        </Alert>
      )}

      <Separator className={S.separator} />

      {/* Selector de tipo de rubro */}
      <div className="space-y-4">
        <h2 className={cn('pres-title', S.text)}>
          GESTIÓN DE RUBROS PRESUPUESTALES
        </h2>

        <div className="grid md:grid-cols-2 gap-4">
          {/* Card para Ingresos */}
          <Card className={cn(S.cardHover, 'hover:border-green-300 dark:hover:border-green-700 group overflow-hidden')}>
            {/* Header */}
            <div className={cn('p-4 flex items-center justify-between border-b', S.borderSubtle)}>
              <div className="flex items-center gap-3">
                <div className="p-2 bg-green-100 dark:bg-green-900/40 rounded-md group-hover:bg-green-200 dark:group-hover:bg-green-800/50 transition-colors">
                  <TrendingUp className="h-5 w-5 text-pres-accent-green" />
                </div>
                <div>
                  <h3 className={cn('pres-title', S.text)}>INGRESOS</h3>
                  <p className={cn('pres-code', S.textMuted)}>
                    Gestión de rubros de ingresos
                  </p>
                </div>
              </div>
              <Badge
                variant="outline"
                className={cn(
                  'pres-code px-2 py-0.5 rounded transition-colors',
                  ingresosAprobados
                    ? 'border-green-500 text-pres-accent-green'
                    : cn(S.borderSubtle, S.textSecondary)
                )}
              >
                {ingresosAprobados ? 'Aprobado' : 'Pendiente'}
              </Badge>
            </div>
            {/* Content */}
            <CardContent className="p-4 space-y-3">
              {cargandoResumen ? (
                <div className="space-y-2">
                  <div className="h-16 bg-green-50 dark:bg-green-900/30 rounded animate-pulse" />
                  <div className="h-5 w-2/3 bg-green-50 dark:bg-green-900/30 rounded animate-pulse" />
                </div>
              ) : rubrosIngresosCount > 0 ? (
                <>
                  <div className="grid grid-cols-2 gap-2">
                    <div className="bg-green-50 dark:bg-green-900/30 p-3 rounded transition-colors">
                      <div className="pres-value text-lg text-pres-accent-green transition-colors">
                        {rubrosIngresosCount}
                      </div>
                      <div className="pres-code text-pres-accent-green transition-colors">
                        Rubros
                      </div>
                    </div>
                    <div className="bg-green-50 dark:bg-green-900/30 p-3 rounded transition-colors">
                      <div className="pres-value text-lg text-pres-accent-green transition-colors">
                        {formatNumber(totalIngresos)}
                      </div>
                      <div className="pres-code text-pres-accent-green transition-colors">
                        Total inicial
                      </div>
                    </div>
                  </div>
                </>
              ) : (
                <div className={cn('pres-code', S.textMuted)}>Sin datos</div>
              )}
              <div className="space-y-2">
                <Button
                  onClick={() => handleSeleccionTipo(TipoPresupuesto.INGRESO)}
                  className="w-full h-9 text-sm font-medium shadow-sm rounded bg-gradient-to-r from-green-500 to-green-600 hover:from-green-600 hover:to-green-700 text-white transition-all"
                  disabled={ingresosAprobados}
                >
                  <Calculator className="h-4 w-4 mr-2" />
                  {ingresosAprobados ? 'Aprobado (Bloqueado)' : 'Crear/Editar Ingresos'}
                </Button>
                {ingresosAprobados && rubrosIngresosCount > 0 && (
                  <Button
                    onClick={() => handleExportarExcel(TipoPresupuesto.INGRESO)}
                    variant="outline"
                    className="w-full h-9 text-sm font-medium border-green-500 dark:border-green-600 text-pres-accent-green hover:bg-green-50 dark:hover:bg-green-900/30 rounded transition-colors"
                  >
                    📥 Exportar a Excel
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Card para Gastos */}
          <Card className={cn(S.cardHover, 'hover:border-red-300 dark:hover:border-red-700 group overflow-hidden')}>
            {/* Header */}
            <div className={cn('p-4 flex items-center justify-between border-b', S.borderSubtle)}>
              <div className="flex items-center gap-3">
                <div className="p-2 bg-red-100 dark:bg-red-900/40 rounded-md group-hover:bg-red-200 dark:group-hover:bg-red-800/50 transition-colors">
                  <TrendingDown className="h-5 w-5 text-pres-accent-red" />
                </div>
                <div>
                  <h3 className={cn('pres-title', S.text)}>GASTOS</h3>
                  <p className={cn('pres-code', S.textMuted)}>
                    Gestión de rubros de gastos
                  </p>
                </div>
              </div>
              <Badge
                variant="outline"
                className={cn(
                  'pres-code px-2 py-0.5 rounded transition-colors',
                  gastosAprobados
                    ? 'border-red-500 text-pres-accent-red'
                    : cn(S.borderSubtle, S.textSecondary)
                )}
              >
                {gastosAprobados ? 'Aprobado' : 'Pendiente'}
              </Badge>
            </div>
            {/* Content */}
            <CardContent className="p-4 space-y-3">
              {cargandoResumen ? (
                <div className="space-y-2">
                  <div className="h-16 bg-red-50 dark:bg-red-900/30 rounded animate-pulse" />
                  <div className="h-5 w-2/3 bg-red-50 dark:bg-red-900/30 rounded animate-pulse" />
                </div>
              ) : rubrosGastosCount > 0 ? (
                <>
                  <div className="grid grid-cols-2 gap-2">
                    <div className="bg-red-50 dark:bg-red-900/30 p-3 rounded transition-colors">
                      <div className="pres-value text-lg text-pres-accent-red transition-colors">
                        {rubrosGastosCount}
                      </div>
                      <div className="pres-code text-pres-accent-red transition-colors">
                        Rubros
                      </div>
                    </div>
                    <div className="bg-red-50 dark:bg-red-900/30 p-3 rounded transition-colors">
                      <div className="pres-value text-lg text-pres-accent-red transition-colors">
                        {formatNumber(totalGastos)}
                      </div>
                      <div className="pres-code text-pres-accent-red transition-colors">
                        Total inicial
                      </div>
                    </div>
                  </div>
                </>
              ) : (
                <div className={cn('pres-code', S.textMuted)}>Sin datos</div>
              )}
              <div className="space-y-2">
                <Button
                  onClick={() => handleSeleccionTipo(TipoPresupuesto.GASTO)}
                  className="w-full h-9 text-sm font-medium shadow-sm rounded bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white transition-all"
                  disabled={gastosAprobados}
                >
                  <Calculator className="h-4 w-4 mr-2" />
                  {gastosAprobados ? 'Aprobado (Bloqueado)' : 'Crear/Editar Gastos'}
                </Button>
                {gastosAprobados && rubrosGastosCount > 0 && (
                  <Button
                    onClick={() => handleExportarExcel(TipoPresupuesto.GASTO)}
                    variant="outline"
                    className="w-full h-9 text-sm font-medium border-red-500 dark:border-red-600 text-pres-accent-red hover:bg-red-50 dark:hover:bg-red-900/30 rounded transition-colors"
                  >
                    📥 Exportar a Excel
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Exportar presupuesto consolidado con jerarquía */}
        {ambosAprobados && (
          <Card className={cn('border-2 border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20 transition-colors')}>
            <CardContent className="p-4">
              <div className="flex items-center justify-between flex-wrap gap-4">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 bg-blue-100 dark:bg-blue-900/50 rounded-md border border-blue-200 dark:border-blue-700 transition-colors">
                    <FileText className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                  </div>
                  <div>
                    <h3 className="pres-title text-blue-900 dark:text-blue-200 transition-colors">
                      Exportar Presupuesto Consolidado
                    </h3>
                    <p className="pres-code text-blue-700 dark:text-blue-400 transition-colors">
                      Ingresos y Gastos con jerarquía completa y sumas acumuladas en cuentas padre — vigencia {vigenciaActual?.anio}
                    </p>
                  </div>
                </div>
                <Button
                  onClick={handleExportarPresupuestoExcel}
                  disabled={generandoResolucion}
                  className="h-9 px-4 text-sm font-medium bg-blue-600 hover:bg-blue-700 text-white rounded transition-colors"
                >
                  {generandoResolucion ? (
                    <><RefreshCw className="h-4 w-4 mr-2 animate-spin" />Generando...</>
                  ) : (
                    <><FileText className="h-4 w-4 mr-2" />📥 Exportar Excel</>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Herramienta de Recalculación de Saldos */}
        <Card className="border-2 border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-900/20 transition-colors">
          <CardContent className="p-4">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div className="flex items-center gap-3">
                <div className="p-2.5 bg-amber-100 dark:bg-amber-900/50 rounded-md border border-amber-200 dark:border-amber-700 transition-colors">
                  <RefreshCw className="h-5 w-5 text-amber-600 dark:text-amber-400" />
                </div>
                <div>
                  <h3 className="pres-title text-amber-900 dark:text-amber-200 transition-colors">
                    Herramienta de Corrección de Saldos
                  </h3>
                  <p className="pres-code text-amber-700 dark:text-amber-400 transition-colors">
                    Recalcula presupuesto_actual y disponible basándose en modificaciones ejecutadas
                  </p>
                </div>
              </div>
              <Button
                onClick={handleRecalcularSaldos}
                disabled={
                  recalculando || (rubrosIngresosCount === 0 && rubrosGastosCount === 0)
                }
                variant="outline"
                className="h-9 px-4 text-sm font-medium rounded border-amber-500 dark:border-amber-600 text-amber-700 dark:text-amber-400 hover:bg-amber-100 dark:hover:bg-amber-900/40 transition-colors"
              >
                <RefreshCw className={`h-4 w-4 mr-2 ${recalculando ? 'animate-spin' : ''}`} />
                {recalculando ? 'Recalculando...' : 'Recalcular Saldos'}
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Botón de Aprobación General */}
        <Card
          className="border-2 border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20 transition-colors"
          data-tutorial="aprobar-presupuesto"
        >
          <CardContent className="p-4">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div className="flex items-center gap-3">
                <div className="p-2.5 bg-blue-100 dark:bg-blue-900/50 rounded-md border border-blue-200 dark:border-blue-700 transition-colors">
                  <Lock className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                </div>
                <div>
                  <h3 className="pres-title text-blue-900 dark:text-blue-200 transition-colors">
                    Aprobar Presupuesto General
                  </h3>
                  <p className="pres-code text-blue-700 dark:text-blue-400 transition-colors">
                    Valida y aprueba ambos presupuestos (Ingresos y Gastos) si están balanceados
                  </p>
                </div>
              </div>
              <div className="flex gap-2">
                {ambosAprobados ? (
                  <Button
                    onClick={handleDesaprobarGeneral}
                    disabled={cargandoAprobaciones}
                    variant="outline"
                    className="h-9 px-5 text-sm font-medium rounded border-red-500 dark:border-red-600 text-pres-accent-red hover:bg-red-50 dark:hover:bg-red-900/30 transition-colors"
                  >
                    <Lock className="h-4 w-4 mr-2" />
                    Desaprobar Presupuesto
                  </Button>
                ) : (
                  <Button
                    onClick={handleAprobarGeneral}
                    disabled={
                      ambosAprobados ||
                      rubrosIngresosCount === 0 ||
                      rubrosGastosCount === 0 ||
                      cargandoAprobaciones ||
                      sincronizando
                    }
                    className="h-9 px-5 text-sm font-medium shadow-sm rounded bg-gradient-to-r from-blue-500 to-indigo-500 hover:from-blue-600 hover:to-indigo-600 text-white transition-all"
                  >
                    <Lock className="h-4 w-4 mr-2" />
                    {sincronizando ? 'Sincronizando...' : 'Aprobar Presupuesto'}
                  </Button>
                )}
              </div>
            </div>
            {ambosAprobados && (
              <Alert className="mt-3 bg-green-50 dark:bg-green-900/30 border-green-200 dark:border-green-700 transition-colors">
                <AlertDescription className="pres-code text-green-800 dark:text-green-300">
                  ✅ El presupuesto general ya está aprobado. Ingresos y Gastos están bloqueados.
                </AlertDescription>
              </Alert>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Información adicional */}
      <Card className="mt-4 bg-blue-50 dark:bg-blue-900/20 border-blue-100 dark:border-blue-800 transition-colors">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <div className="p-2 bg-blue-100 dark:bg-blue-900/50 rounded-md border border-blue-200 dark:border-blue-700 transition-colors">
              <Calculator className="h-4 w-4 text-blue-600 dark:text-blue-400" />
            </div>
            <div className="space-y-1 flex-1">
              <h3 className="pres-title text-blue-900 dark:text-blue-200 transition-colors">
                Gestión Integrada de Presupuesto
              </h3>
              <p className={cn('pres-description text-sm', S.textSecondary)}>
                El sistema permite crear rubros tanto de forma manual como mediante importación de
                archivos CSV, garantizando la homologación automática con el catálogo CCPET y
                manteniendo el equilibrio presupuestal.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Modal de aprobación general */}
      {vigenciaActual && (
        <AprobarPresupuestoModal
          isOpen={modalAprobarOpen}
          onClose={() => setModalAprobarOpen(false)}
          onConfirm={handleConfirmarAprobacion}
          tipoPresupuesto="GENERAL"
          vigencia={vigenciaActual.anio}
          totalRubros={rubrosIngresosCount + rubrosGastosCount}
          totalRubrosIngresos={rubrosIngresosCount}
          totalRubrosGastos={rubrosGastosCount}
          isLoading={cargandoAprobaciones}
        />
      )}

    </div>
  );
}
