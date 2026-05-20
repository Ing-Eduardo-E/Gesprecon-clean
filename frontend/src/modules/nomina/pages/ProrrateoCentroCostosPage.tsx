/**
 * Página: Prorrateo de Centros de Costos (EICE)
 * Configura el porcentaje de distribución de costos administrativos
 * entre los 4 servicios: Acueducto, Alcantarillado, Aseo, Administrativo.
 */
import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Card, CardContent, CardDescription, CardHeader, CardTitle,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Loader2, Save, Percent, CheckCircle2, AlertCircle, Droplets, Trash2, Wind, Building2 } from 'lucide-react';
import { toast } from 'sonner';
import { prorrateoService, type ProrrateoCCData } from '../services/prorrateoService';
import { getErrorMessage } from '@/utils/getErrorMessage';
import { formatISODate } from '@/utils/dateUtils';

// ─── Configuración de Centros de Costos ─────────────────────────────────────
const CC_CONFIG = [
  {
    key: 'porcentaje_acueducto' as keyof ProrrateoCCData,
    label: 'Acueducto',
    codigo: 'ACU',
    color: 'bg-nomin-accent-copper/100',
    bgLight: 'bg-nomin-accent-copper/10',
    borderColor: 'border-blue-300',
    textColor: 'text-nomina-text',
    icon: Droplets,
    description: 'Servicio de agua potable',
  },
  {
    key: 'porcentaje_alcantarillado' as keyof ProrrateoCCData,
    label: 'Alcantarillado',
    codigo: 'ALC',
    color: 'bg-emerald-500',
    bgLight: 'bg-emerald-50',
    borderColor: 'border-emerald-300',
    textColor: 'text-emerald-700',
    icon: Trash2,
    description: 'Servicio de saneamiento básico',
  },
  {
    key: 'porcentaje_aseo' as keyof ProrrateoCCData,
    label: 'Aseo',
    codigo: 'ASE',
    color: 'bg-amber-500',
    bgLight: 'bg-amber-50',
    borderColor: 'border-amber-300',
    textColor: 'text-amber-700',
    icon: Wind,
    description: 'Servicio de aseo y residuos',
  },
  {
    key: 'porcentaje_administrativo' as keyof ProrrateoCCData,
    label: 'Administrativo',
    codigo: 'ADM',
    color: 'bg-purple-500',
    bgLight: 'bg-purple-50',
    borderColor: 'border-purple-300',
    textColor: 'text-purple-700',
    icon: Building2,
    description: 'Área administrativa general',
  },
];

// Sub-componente para cada segmento de la barra (evita style inline en el map)
interface BarraSegmentoProps {
  pct: number;
  color: string;
  label: string;
}
const BarraSegmento: React.FC<BarraSegmentoProps> = ({ pct, color, label }) => {
  const ref = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => {
    if (ref.current) ref.current.style.width = `${pct}%`;
  }, [pct]);
  return (
    <div
      ref={ref}
      className={`${color} flex items-center justify-center transition-all duration-500`}
      title={`${label}: ${pct}%`}
    >
      {pct >= 8 && (
        <span className="text-white text-xs font-bold px-1">{pct}%</span>
      )}
    </div>
  );
};

// ─── Barra Visual de Distribución ────────────────────────────────────────────
interface BarraDistribucionProps {
  valores: Record<string, number>;
}

const BarraDistribucion: React.FC<BarraDistribucionProps> = ({ valores }) => {
  return (
    <div className="space-y-2">
      <div className="flex h-8 w-full rounded-full overflow-hidden border border-muted shadow-sm">
        {CC_CONFIG.map((cc) => {
          const pct = valores[cc.key] ?? 0;
          if (pct <= 0) return null;
          return (
            <BarraSegmento key={cc.key} pct={pct} color={cc.color} label={cc.label} />
          );
        })}
        {CC_CONFIG.reduce((s, cc) => s + (valores[cc.key] ?? 0), 0) === 0 && (
          <div className="flex-1 bg-muted flex items-center justify-center text-xs text-muted-foreground">
            Configure los porcentajes
          </div>
        )}
      </div>
      <div className="flex flex-wrap gap-3">
        {CC_CONFIG.map((cc) => (
          <div key={cc.key} className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <span className={`w-3 h-3 rounded-full ${cc.color}`} />
            <span>{cc.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

// ─── Página Principal ─────────────────────────────────────────────────────────
const ProrrateoCentroCostosPage: React.FC = () => {
  const queryClient = useQueryClient();

  // Estado local de los porcentajes
  const [porcentajes, setPorcentajes] = useState<Record<string, string>>({
    porcentaje_acueducto: '0',
    porcentaje_alcantarillado: '0',
    porcentaje_aseo: '0',
    porcentaje_administrativo: '0',
  });
  const [observaciones, setObservaciones] = useState('');

  // Query: cargar configuración actual
  const { data: prorrateoActual, isLoading } = useQuery({
    queryKey: ['nomina', 'prorrateo-cc', 'me'],
    queryFn: prorrateoService.getMio,
    retry: 1,
  });

  // Inicializar estado cuando llegan datos
  useEffect(() => {
    if (prorrateoActual) {
      setPorcentajes({
        porcentaje_acueducto: String(prorrateoActual.porcentaje_acueducto ?? 0),
        porcentaje_alcantarillado: String(prorrateoActual.porcentaje_alcantarillado ?? 0),
        porcentaje_aseo: String(prorrateoActual.porcentaje_aseo ?? 0),
        porcentaje_administrativo: String(prorrateoActual.porcentaje_administrativo ?? 0),
      });
      setObservaciones(prorrateoActual.observaciones ?? '');
    }
  }, [prorrateoActual]);

  // Mutation: guardar
  const mutation = useMutation({
    mutationFn: prorrateoService.guardar,
    onSuccess: () => {
      toast.success('Prorrateo guardado correctamente');
      queryClient.invalidateQueries({ queryKey: ['nomina', 'prorrateo-cc', 'me'] });
    },
    onError: (err: unknown) => {
      toast.error(getErrorMessage(err));
    },
  });

  // Calcular totales
  const valoresNumericos: Record<string, number> = {};
  CC_CONFIG.forEach((cc) => {
    valoresNumericos[cc.key] = parseFloat(porcentajes[String(cc.key)] || '0') || 0;
  });
  const total = CC_CONFIG.reduce((s, cc) => s + (valoresNumericos[cc.key] ?? 0), 0);
  const totalRedondeado = Math.round(total * 100) / 100;
  const esValido = Math.abs(totalRedondeado - 100) < 0.01;

  // Handlers
  const handleCambio = (campo: string, valor: string) => {
    // Permitir solo números decimales
    if (valor !== '' && !/^\d*\.?\d*$/.test(valor)) return;
    setPorcentajes((prev) => ({ ...prev, [campo]: valor }));
  };

  const handleDistribuirEquitativamente = () => {
    const serv = CC_CONFIG.filter((cc) => valoresNumericos[cc.key] > 0 || true);
    const valorIgual = (100 / serv.length).toFixed(2);
    const nuevo: Record<string, string> = {};
    serv.forEach((cc, idx) => {
      // Compensar error de redondeo en el último ítem
      if (idx === serv.length - 1) {
        const parcial = serv.slice(0, -1).reduce((s, c) => s + parseFloat(nuevo[String(c.key)]), 0);
        nuevo[String(cc.key)] = String(Math.round((100 - parcial) * 100) / 100);
      } else {
        nuevo[String(cc.key)] = valorIgual;
      }
    });
    setPorcentajes(nuevo);
  };

  const handleGuardar = () => {
    if (!esValido) {
      toast.error(`La suma debe ser 100%. Actualmente es ${totalRedondeado}%`);
      return;
    }
    mutation.mutate({
      porcentaje_acueducto: valoresNumericos['porcentaje_acueducto'],
      porcentaje_alcantarillado: valoresNumericos['porcentaje_alcantarillado'],
      porcentaje_aseo: valoresNumericos['porcentaje_aseo'],
      porcentaje_administrativo: valoresNumericos['porcentaje_administrativo'],
      observaciones,
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64 gap-3">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
        <span className="text-muted-foreground">Cargando configuración...</span>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6 p-6">
      {/* Encabezado */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Prorrateo Centros de Costos</h1>
        <p className="text-muted-foreground mt-1">
          Defina cómo se distribuyen los costos de los empleados administrativos entre los servicios EICE.
        </p>
      </div>

      {/* Tarjeta principal */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base flex items-center gap-2">
                <Percent className="h-4 w-4 text-primary" />
                Distribución de Costos Administrativos
              </CardTitle>
              <CardDescription className="mt-1">
                Los empleados marcados como "Prorrateo" tendrán sus costos de nómina
                distribuidos entre los servicios según estos porcentajes.
              </CardDescription>
            </div>
            {prorrateoActual?.updated_at && (
              <span className="text-xs text-muted-foreground">
                Actualizado: {formatISODate(prorrateoActual.updated_at)}
              </span>
            )}
          </div>
        </CardHeader>

        <CardContent className="space-y-6">
          {/* Barra visual */}
          <BarraDistribucion valores={valoresNumericos} />

          <Separator />

          {/* Inputs por servicio */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {CC_CONFIG.map((cc) => {
              const Icon = cc.icon;
              const valor = valoresNumericos[cc.key] ?? 0;
              return (
                <div
                  key={cc.key}
                  className={`rounded-lg border-2 p-4 transition-all ${
                    valor > 0 ? `${cc.borderColor} ${cc.bgLight}` : 'border-muted bg-muted/20'
                  }`}
                >
                  <div className="flex items-center gap-2 mb-3">
                    <div className={`p-1.5 rounded-md ${valor > 0 ? cc.bgLight : 'bg-muted'}`}>
                      <Icon className={`h-4 w-4 ${valor > 0 ? cc.textColor : 'text-muted-foreground'}`} />
                    </div>
                    <div>
                      <p className={`font-medium text-sm ${valor > 0 ? cc.textColor : 'text-foreground'}`}>
                        {cc.label}
                      </p>
                      <p className="text-xs text-muted-foreground">{cc.description}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Input
                      type="text"
                      inputMode="decimal"
                      value={porcentajes[String(cc.key)] ?? '0'}
                      onChange={(e) => handleCambio(String(cc.key), e.target.value)}
                      className="h-9 text-right font-mono"
                      placeholder="0"
                      min={0}
                      max={100}
                    />
                    <span className={`text-sm font-medium w-4 ${valor > 0 ? cc.textColor : 'text-muted-foreground'}`}>%</span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Total */}
          <div className={`flex items-center justify-between rounded-lg p-3 ${
            esValido ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'
          }`}>
            <div className="flex items-center gap-2">
              {esValido
                ? <CheckCircle2 className="h-4 w-4 text-green-600" />
                : <AlertCircle className="h-4 w-4 text-red-600" />
              }
              <span className={`text-sm font-medium ${esValido ? 'text-green-800' : 'text-red-800'}`}>
                {esValido ? 'Distribución correcta — suma 100%' : `La suma debe ser 100% (actual: ${totalRedondeado}%)`}
              </span>
            </div>
            <Badge variant={esValido ? 'default' : 'destructive'} className="font-mono text-sm">
              {totalRedondeado}%
            </Badge>
          </div>

          {/* Observaciones */}
          <div className="space-y-2">
            <Label htmlFor="observaciones">Observaciones (opcional)</Label>
            <Input
              id="observaciones"
              value={observaciones}
              onChange={(e) => setObservaciones(e.target.value)}
              placeholder="Ej: Distribución según estudio tarifario vigencia 2025"
            />
          </div>

          {/* Acciones */}
          <div className="flex items-center justify-between pt-2 border-t">
            <Button
              variant="outline"
              size="sm"
              type="button"
              onClick={handleDistribuirEquitativamente}
            >
              Distribuir en partes iguales (25%)
            </Button>
            <Button
              type="button"
              onClick={handleGuardar}
              disabled={!esValido || mutation.isPending}
              className="gap-2 bg-nomin-accent-copper hover:bg-blue-700"
            >
              {mutation.isPending
                ? <><Loader2 className="h-4 w-4 animate-spin" /> Guardando...</>
                : <><Save className="h-4 w-4" /> Guardar Prorrateo</>
              }
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Nota informativa */}
      <Card className="border-amber-200 bg-amber-50">
        <CardContent className="pt-4 pb-4">
          <div className="flex gap-3 text-sm text-amber-800">
            <AlertCircle className="h-4 w-4 mt-0.5 shrink-0 text-amber-600" />
            <div>
              <p className="font-medium mb-1">¿Cómo funciona el prorrateo?</p>
              <ul className="space-y-1 text-amber-700 list-disc list-inside">
                <li>Los empleados con tipo <strong>"DIRECTA"</strong> generan documentos presupuestales cargados 100% a su servicio.</li>
                <li>Los empleados con tipo <strong>"PRORRATEADA"</strong> generan documentos divididos según los porcentajes configurados aquí.</li>
                <li>Se crea un CDP y RP por cada servicio con porcentaje mayor a 0%.</li>
                <li>Los porcentajes deben sumar exactamente 100%.</li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default ProrrateoCentroCostosPage;
