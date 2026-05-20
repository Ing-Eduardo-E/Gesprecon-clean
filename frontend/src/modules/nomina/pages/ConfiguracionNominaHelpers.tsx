import React from 'react';
import {
  Building2, User, Phone, Mail, MapPin, ShieldCheck, FileText, CheckCircle,
} from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import type { ParametrosAnuales } from '../types';

export interface ConfiguracionNomina {
  empresa_id?: number;
  razon_social?: string;
  nit?: string;
  digito_verificacion?: string;
  tipo_persona?: string; // juridica | natural
  representante_legal?: string;
  representante_legal_documento?: string;
  email?: string;
  telefono?: string;
  direccion?: string;
  municipio?: string;
  departamento?: string;
  clase_riesgo_arl?: string; // I | II | III | IV | V
  arl_id?: number;
  periodicidad_pago?: string; // quincenal | mensual
  metodo_pago?: string; // transferencia | efectivo | cheque
  fecha_inicio_calculo?: string;
  nomina_electronica_activa?: boolean;
  logo_url?: string;
  [key: string]: string | number | boolean | null | undefined;
}


export function formatMoney(value: number | string | undefined): string {
  const n = typeof value === 'string' ? parseFloat(value) : (value ?? 0);
  if (isNaN(n)) return '—';
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(n);
}

export function formatPct(value: number | string | undefined): string {
  const n = typeof value === 'string' ? parseFloat(value) : (value ?? 0);
  if (isNaN(n)) return '—';
  return `${(n * 100).toFixed(2)}%`;
}


export const FieldRow: React.FC<{
  label: string;
  value: React.ReactNode;
  icon?: React.ElementType;
}> = ({ label, value, icon: Icon }) => (
  <div className="flex items-center justify-between py-2 border-b border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/30 last:border-0">
    <span className="text-sm text-nomin-accent-copper dark:text-nomin-accent-copper flex items-center gap-1.5">
      {Icon && <Icon className="w-3.5 h-3.5" />}
      {label}
    </span>
    <span className="text-sm font-semibold text-blue-900 dark:text-slate-100">{value ?? '—'}</span>
  </div>
);

// ---------------------------------------------------------------------------
// ParametrosHistoricoTable
// ---------------------------------------------------------------------------

export const ParametrosHistoricoTable: React.FC<{
  parametros: ParametrosAnuales[];
  activeAnio: number | null;
}> = ({ parametros, activeAnio }) => (
  <div className="mt-6">
    <h3 className="text-sm font-semibold text-nomina-text dark:text-cyan-200 mb-2">Histórico de Parámetros</h3>
    <Card className="border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/40 dark:bg-nomina-bg-card/50">
      <CardContent className="p-0">
        <Table>
          <TableHeader>
            <TableRow className="bg-nomin-accent-copper/10 dark:bg-nomin-accent-copper/10/40 border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/40">
              <TableHead className="text-nomin-accent-copper dark:text-nomin-accent-copper">Año</TableHead>
              <TableHead className="text-nomin-accent-copper dark:text-nomin-accent-copper text-right">SMMLV</TableHead>
              <TableHead className="text-nomin-accent-copper dark:text-nomin-accent-copper text-right">Auxilio Transporte</TableHead>
              <TableHead className="text-nomin-accent-copper dark:text-nomin-accent-copper text-center">Vigente</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {parametros.map((p) => (
              <TableRow
                key={p.anio}
                className={p.anio === activeAnio ? 'bg-nomin-accent-copper/10/60 dark:bg-nomin-accent-copper/10/30' : 'dark:border-nomin-accent-copper/30/20'}
              >
                <TableCell className="font-semibold text-nomina-text dark:text-slate-100">
                  {p.anio}
                  {p.anio === activeAnio && (
                    <span className="ml-2 text-xs text-nomin-accent-copper dark:text-nomin-accent-copper font-normal">(activa)</span>
                  )}
                </TableCell>
                <TableCell className="text-right font-mono text-sm dark:text-slate-200">{formatMoney(p.smlmv)}</TableCell>
                <TableCell className="text-right font-mono text-sm dark:text-slate-200">{formatMoney(p.auxilio_transporte)}</TableCell>
                <TableCell className="text-center">
                  {p.vigente ? (
                    <CheckCircle className="w-4 h-4 text-green-500 dark:text-green-400 mx-auto" />
                  ) : (
                    <span className="text-gray-300 dark:text-slate-600">—</span>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  </div>
);

