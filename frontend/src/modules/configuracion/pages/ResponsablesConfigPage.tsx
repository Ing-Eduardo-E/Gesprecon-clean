import React, { useEffect, useState } from 'react';
import { UserCheck, Plus } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { ListaResponsables } from '@/modules/presupuestal/responsables/components/ListaResponsables';
import ResponsableForm from '@/modules/presupuestal/responsables/components/ResponsableForm';
import { responsablesService } from '@/modules/presupuestal/responsables/services/responsables.service';
import type { ResponsableLista, ResponsableCreateUpdate } from '@/modules/presupuestal/responsables/types/responsables.types';
import { configuracionColors } from '../styles/configuracion-classes';
import { logger } from '@/utils/logger'

export function ResponsablesConfigPage() {
  const [data, setData] = useState<ResponsableLista[]>([]);
  const [loading, setLoading] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<ResponsableLista[]>([]);

  const load = async () => {
    setLoading(true);
    try {
      const res = await responsablesService.listar();
      setData(res);
    } catch (e) {
      logger.error('Error cargando responsables', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleCreate = () => { setEditing([]); setShowForm(true); };

  const handleEdit = (registros: ResponsableLista[]) => {
    setEditing(registros);
    setShowForm(true);
  };

  const handleDelete = async (registros: ResponsableLista[]) => {
    if (registros.length === 0) return;
    const nombre = registros[0].nombre_completo || registros[0].nombre_manual || 'este responsable';
    const cantidad = registros.length;
    if (!confirm(`¿Eliminar ${nombre} y todos sus roles (${cantidad} registros)? Esta acción es irreversible.`)) return;
    try {
      const ids = registros.map(r => r.id);
      await responsablesService.eliminarMultiples(ids);
      await load();
    } catch (e) {
      logger.error('Error eliminando responsables', e);
      alert('Error al eliminar los responsables');
    }
  };

  const handleSave = async (payload: ResponsableCreateUpdate) => {
    try {
      if (editing.length > 0) {
        const idsAEliminar = editing.map(r => r.id);
        try {
          await responsablesService.eliminarMultiples(idsAEliminar);
        } catch (deleteError) {
          logger.warn('Advertencia al eliminar registros antiguos:', deleteError);
        }
        await responsablesService.crearMultiple(payload);
      } else {
        await responsablesService.crearMultiple(payload);
      }
      await load();
      setShowForm(false);
      setEditing([]);
    } catch (e: unknown) {
      logger.error('Error guardando responsable', e);
      let mensajeError = 'Error al guardar el responsable';
      if (e && typeof e === 'object' && 'response' in e) {
        const axiosError = e as { response?: { data?: unknown } };
        const errData = axiosError.response?.data;
        if (typeof errData === 'string') {
          mensajeError = errData;
        } else if (errData && typeof errData === 'object') {
          if ('detail' in errData && typeof (errData as Record<string, unknown>).detail === 'string') {
            mensajeError = (errData as Record<string, unknown>).detail as string;
          } else if ('non_field_errors' in errData && Array.isArray((errData as Record<string, unknown>).non_field_errors)) {
            mensajeError = ((errData as Record<string, unknown>).non_field_errors as string[]).join(', ');
          } else {
            const primerError = Object.values(errData)[0];
            if (Array.isArray(primerError) && primerError.length > 0) {
              mensajeError = String(primerError[0]);
            } else if (typeof primerError === 'string') {
              mensajeError = primerError;
            }
          }
        }
      }
      alert(mensajeError);
    }
  };

  return (
    <div className="p-6 space-y-6 bg-background min-h-screen">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className={cn('h-9 w-9 rounded-xl flex items-center justify-center', configuracionColors.moduleIcon)}>
            <UserCheck className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-foreground">Responsables del Sistema</h1>
            <p className="text-muted-foreground text-sm mt-0.5">
              Configura quienes firman los documentos presupuestales y contables
            </p>
          </div>
        </div>
        <Button onClick={handleCreate} className="gap-2">
          <Plus className="h-4 w-4" />
          Nuevo Responsable
        </Button>
      </div>

      <Card>
        <CardContent className="p-6">
          <ListaResponsables
            data={data}
            onEdit={handleEdit}
            onDelete={handleDelete}
            isLoading={loading}
          />
        </CardContent>
      </Card>

      <ResponsableForm
        open={showForm}
        onClose={() => setShowForm(false)}
        onSave={handleSave}
        initial={editing.length > 0 ? {
          tipo_responsable: editing[0].tipo_responsable,
          nombre_manual: editing[0].nombre_manual || undefined,
          cargo_manual: editing[0].cargo_manual || undefined,
          beneficiario: editing[0].beneficiario?.id || null,
          // Presupuestal
          roles_cdp: editing[0].rol_en_cdp || null,
          roles_rp: editing[0].rol_en_rp || null,
          roles_obligacion: editing[0].rol_en_obligacion || null,
          roles_pago: editing[0].rol_en_pago || null,
          // Contabilidad
          roles_comprobante_egreso: editing[0].rol_en_comprobante_egreso || null,
          roles_comprobante_pila: editing[0].rol_en_comprobante_pila || null,
          // Nómina
          roles_nomina: editing[0].rol_en_nomina || null,
          roles_liquidacion_laboral: editing[0].rol_en_liquidacion_laboral || null,
          roles_prima_cesantias: editing[0].rol_en_prima_cesantias || null,
          // Contratación
          roles_estudio_previo: editing[0].rol_en_estudio_previo || null,
          roles_contrato: editing[0].rol_en_contrato || null,
          roles_acta_inicio: editing[0].rol_en_acta_inicio || null,
          roles_informe_supervision: editing[0].rol_en_informe_supervision || null,
          roles_acta_liquidacion_contrato: editing[0].rol_en_acta_liquidacion_contrato || null,
          // Comercial
          roles_factura_comercial: editing[0].rol_en_factura_comercial || null,
          roles_acuerdo_pago: editing[0].rol_en_acuerdo_pago || null,
          es_activo: editing[0].es_activo,
          orden_visualizacion: editing[0].orden_visualizacion,
          observaciones: editing[0].observaciones || undefined
        } : undefined}
      />
    </div>
  );
}

export default ResponsablesConfigPage;
