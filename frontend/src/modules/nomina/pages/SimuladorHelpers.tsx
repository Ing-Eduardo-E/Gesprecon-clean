import React from 'react';
import { TrendingUp, TrendingDown } from 'lucide-react';
import type { NivelRiesgoARL } from '../types/aportes.types';

interface EmpleadoFila {
  _id: string;
  nombre: string;
  cargo: string;
  ibcActual: string;
  ibcProyectado: string;
  /** ID del empleado real vinculado (null = fila manual) */
  empleadoId: number | null;
  /** Campos para cálculo de prestaciones */
  subsidioTransporte: boolean;
  subsidioAlimentacion: boolean;
  auxilioConectividad: boolean;
  esSalarioIntegral: boolean;
}

interface Config {
  tipoEntidad: 'PUBLICA' | 'PRIVADA';
  nivelRiesgoARL: NivelRiesgoARL;
  modoComparacion: boolean;
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

const fmt = (n: number) =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(n);

const parseSalario = (v: string): number => {
  const n = parseInt(v.replace(/\D/g, ''), 10);
  return isNaN(n) || n < 0 ? 0 : n;
};

const formatInput = (v: string): string => {
  const n = v.replace(/\D/g, '');
  if (!n) return '';
  return new Intl.NumberFormat('es-CO').format(parseInt(n, 10));
};

function DeltaBadge({ actual, proyectado }: { actual: number; proyectado: number }) {
  const delta = proyectado - actual;
  if (delta === 0) return <span className="text-gray-400 text-xs">sin cambio</span>;
  const isPos = delta > 0;
  return (
    <span className={`text-xs font-medium flex items-center gap-0.5 ${isPos ? 'text-amber-600' : 'text-green-600'}`}>
      {isPos ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
      {isPos ? '+' : ''}{fmt(delta)}
    </span>
  );
}

// ─── Componente principal ─────────────────────────────────────────────────────

const CONCEPTOS_LABELS: Record<string, string> = {
  salud: 'Salud (12.5%)',
  pension: 'Pensión (16%)',
  arl: 'ARL',
  ccf: 'Caja Comp. (4%)',
  sena: 'SENA',
  icbf: 'ICBF (3%)',
  esap: 'ESAP (0.5%)',
  minedu: 'Min. Educación (1%)',
};

const PRESTACIONES_LABELS: Record<string, string> = {
  bonificacionServicios: 'Bonificación de Servicios',
  primaServicios: 'Prima de Servicios (15 días)',
  primaVacaciones: 'Prima de Vacaciones (15 días)',
  primaNavidad: 'Prima de Navidad (30 días)',
  cesantias: 'Cesantías',
  interesesCesantias: 'Intereses sobre Cesantías (12%)',
  bonificacionRecreacion: 'Bonificación de Recreación (2 días)',
  vacaciones: 'Vacaciones (15 días)',
};

const NIVELES_ARL: { value: NivelRiesgoARL; label: string }[] = [
  { value: 1, label: 'Nivel I — 0.522%' },
  { value: 2, label: 'Nivel II — 1.044%' },
  { value: 3, label: 'Nivel III — 2.436%' },
  { value: 4, label: 'Nivel IV — 4.350%' },
  { value: 5, label: 'Nivel V — 6.960%' },
];

let _seq = 0;
const nextId = () => `emp-${++_seq}`;

const FILA_VACIA = (): EmpleadoFila => ({
  _id: nextId(), nombre: '', cargo: '', ibcActual: '', ibcProyectado: '', empleadoId: null,
  subsidioTransporte: true, subsidioAlimentacion: false, auxilioConectividad: false, esSalarioIntegral: false,
});


export { fmt, parseSalario, formatInput, DeltaBadge, CONCEPTOS_LABELS, PRESTACIONES_LABELS, NIVELES_ARL, nextId, FILA_VACIA };
export type { EmpleadoFila, Config };
