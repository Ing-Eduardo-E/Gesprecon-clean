import React, { useState, useEffect } from 'react';
import {
  useServiciosPublicos,
  useDistribucionVigencia,
  useGuardarDistribucion,
  useCopiarDistribucionVigencia,
} from '../hooks/useCentrosCostos';
import type { CodigoCentroCosto } from '../types/centrosCostos.types';
import { BADGE_COLOR_CENTRO, NOMBRE_CENTRO } from '../types/centrosCostos.types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { Save, Copy, Percent } from 'lucide-react';

interface DistribucionPorcentajesFormProps {
  vigenciaId: number;
  vigenciaAnio: number;
  vigenciaAnteriorId?: number;
}

interface LocalItem {
  centro_costo_id: number;
  codigo: CodigoCentroCosto;
  nombre: string;
  activo: boolean;
  porcentaje: number;
}

export function DistribucionPorcentajesForm({
  vigenciaId,
  vigenciaAnio,
  vigenciaAnteriorId,
}: DistribucionPorcentajesFormProps) {
  const { data: servicios } = useServiciosPublicos();
  const { data: distribucion } = useDistribucionVigencia(vigenciaId);
  const guardar = useGuardarDistribucion();
  const copiar = useCopiarDistribucionVigencia();

  const [items, setItems] = useState<LocalItem[]>([]);

  // Inicializar items desde distribucion o desde catalogo
  useEffect(() => {
    if (distribucion?.distribucion?.length) {
      setItems(
        distribucion.distribucion.map((d) => ({
          centro_costo_id: d.centro_costo_id,
          codigo: d.codigo,
          nombre: d.nombre,
          activo: d.activo,
          porcentaje: d.porcentaje,
        }))
      );
    } else if (servicios?.length) {
      setItems(
        servicios.map((s) => ({
          centro_costo_id: s.id,
          codigo: s.codigo,
          nombre: s.nombre,
          activo: false,
          porcentaje: 0,
        }))
      );
    }
  }, [distribucion, servicios]);

  const totalActivos = items.filter((i) => i.activo).length;
  const totalPorcentaje = items.reduce((acc, i) => acc + (i.activo ? i.porcentaje : 0), 0);
  const esValido = Math.abs(totalPorcentaje - 100) < 0.01 && totalActivos > 0;
  const colorTotal = esValido
    ? 'text-green-600'
    : totalPorcentaje > 100
    ? 'text-red-600'
    : 'text-yellow-600';

  function handleToggle(id: number, activo: boolean) {
    setItems((prev) => prev.map((i) => (i.centro_costo_id === id ? { ...i, activo, porcentaje: activo ? i.porcentaje : 0 } : i)));
  }

  function handlePorcentaje(id: number, val: string) {
    const num = parseFloat(val) || 0;
    setItems((prev) => prev.map((i) => (i.centro_costo_id === id ? { ...i, porcentaje: num } : i)));
  }

  function handleEquitativo() {
    if (totalActivos === 0) return;
    const base = parseFloat((100 / totalActivos).toFixed(2));
    setItems((prev) => prev.map((i) => (i.activo ? { ...i, porcentaje: base } : i)));
  }

  function handleGuardar() {
    guardar.mutate({
      vigencia_id: vigenciaId,
      centros: items.map((i) => ({
        centro_costo_id: i.centro_costo_id,
        activo: i.activo,
        porcentaje_aporte: i.activo ? i.porcentaje : 0,
      })),
    });
  }

  function handleCopiar() {
    if (!vigenciaAnteriorId) return;
    copiar.mutate({
      vigencia_origen_id: vigenciaAnteriorId,
      vigencia_destino_id: vigenciaId,
    });
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base flex items-center gap-2">
            <Percent className="h-4 w-4" />
            Distribucion de Porcentajes — Vigencia {vigenciaAnio}
          </CardTitle>
          {vigenciaAnteriorId && (
            <Button
              variant="outline"
              size="sm"
              onClick={handleCopiar}
              disabled={copiar.isPending}
            >
              <Copy className="h-3 w-3 mr-1" />
              Copiar de {vigenciaAnio - 1}
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Servicios */}
        {items.map((item) => (
          <div key={item.centro_costo_id} className="flex items-center gap-4 p-3 rounded-lg border bg-card/50">
            <Switch
              checked={item.activo}
              onCheckedChange={(v) => handleToggle(item.centro_costo_id, v)}
            />
            <div className="flex-1 min-w-0">
              <Badge variant="secondary" className={BADGE_COLOR_CENTRO[item.codigo]}>
                {item.codigo}
              </Badge>{' '}
              <span className="text-sm font-medium">{NOMBRE_CENTRO[item.codigo] || item.nombre}</span>
            </div>
            <div className="flex items-center gap-2 w-36">
              <Input
                type="number"
                min={0}
                max={100}
                step={0.01}
                disabled={!item.activo}
                value={item.activo ? item.porcentaje : ''}
                placeholder="0.00"
                className="h-8 text-sm text-right"
                onChange={(e) => handlePorcentaje(item.centro_costo_id, e.target.value)}
              />
              <span className="text-muted-foreground text-sm">%</span>
            </div>
          </div>
        ))}

        {/* Barra progreso */}
        <div className="space-y-1 pt-2">
          <div className="flex justify-between text-xs text-muted-foreground">
            <span>Total asignado</span>
            <span className={colorTotal + ' font-semibold'}>{totalPorcentaje.toFixed(2)}%</span>
          </div>
          <Progress value={Math.min(totalPorcentaje, 100)} className="h-2" />
          {!esValido && totalActivos > 0 && (
            <p className="text-xs text-yellow-600">El total debe ser exactamente 100%</p>
          )}
        </div>

        {/* Acciones */}
        <div className="flex justify-between pt-2">
          <Button
            variant="outline"
            size="sm"
            onClick={handleEquitativo}
            disabled={totalActivos === 0}
          >
            Distribuir equitativamente
          </Button>
          <Button
            size="sm"
            onClick={handleGuardar}
            disabled={!esValido || guardar.isPending}
          >
            <Save className="h-3 w-3 mr-1" />
            Guardar
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

export default DistribucionPorcentajesForm;
