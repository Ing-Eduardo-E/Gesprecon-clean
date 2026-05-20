/**
 * Gráfico de Contrataciones Mensuales
 * Muestra el número de contrataciones por mes
 *
 * Basado en la fecha de ingreso de los empleados
 */

import { useMemo } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { useTheme } from '@/contexts/ThemeContext';
import { nominaColors, getChartColor } from '../../styles/nomina-classes';
import type { ChartTooltipProps, ContratacionesTooltipData } from '@/types/charts.types';

export interface EmpleadoData {
  id: number;
  nombreCompleto: string;
  fechaIngreso: string | Date;
  estado: string;
}

interface ContratacionesChartProps {
  empleados?: EmpleadoData[];
  isLoading?: boolean;
}

const MESES_LABELS = [
  '', // Placeholder para índice 0
  'Ene',
  'Feb',
  'Mar',
  'Abr',
  'May',
  'Jun',
  'Jul',
  'Ago',
  'Sep',
  'Oct',
  'Nov',
  'Dic',
];

// CustomTooltip definido fuera del componente para evitar re-creación
const CustomTooltip = ({ active, payload, isDark }: ChartTooltipProps) => {
  if (!active || !payload || !payload[0]) return null;

  const data = payload[0].payload as ContratacionesTooltipData;
  return (
    <div
      className={`rounded-lg border p-3 shadow-lg ${
        isDark
          ? 'bg-slate-800 border-slate-700'
          : 'bg-white border-slate-200'
      }`}
    >
      <p className="font-semibold text-sm mb-1">{data.mes}</p>
      <p className="text-sm text-muted-foreground">
        {data.contrataciones}{' '}
        {data.contrataciones === 1 ? 'contratación' : 'contrataciones'}
      </p>
    </div>
  );
};

export function ContratacionesChart({
  empleados = [],
  isLoading = false,
}: ContratacionesChartProps) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';

  // Calcular contrataciones por mes (últimos 6 meses)
  const chartData = useMemo(() => {
    if (!empleados || empleados.length === 0) return [];

    const hoy = new Date();
    const meses: { mes: string; mesIndex: number; contrataciones: number }[] = [];

    // Últimos 6 meses incluyendo el actual
    for (let i = 5; i >= 0; i--) {
      const fecha = new Date(hoy.getFullYear(), hoy.getMonth() - i, 1);
      const mesStr = MESES_LABELS[fecha.getMonth()] || fecha.getMonth().toString();

      // Contar empleados contratados en ese mes
      const contrataciones = empleados.filter((emp) => {
        if (!emp.fechaIngreso) return false;

        const fechaIngreso =
          typeof emp.fechaIngreso === 'string'
            ? new Date(emp.fechaIngreso)
            : emp.fechaIngreso;

        return (
          fechaIngreso.getMonth() === fecha.getMonth() &&
          fechaIngreso.getFullYear() === fecha.getFullYear()
        );
      }).length;

      meses.push({
        mes: mesStr,
        mesIndex: fecha.getMonth(),
        contrataciones,
      });
    }

    return meses;
  }, [empleados]);

  const totalContrataciones = chartData.reduce((sum, m) => sum + m.contrataciones, 0);
  const maxContrataciones = Math.max(...chartData.map(m => m.contrataciones), 1);
  const chartColor = getChartColor('contrataciones', isDark);

  // Estado vacío
  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-muted-foreground">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-nomin-accent-teal mb-4" />
        <p className="text-sm">Cargando datos...</p>
      </div>
    );
  }

  if (totalContrataciones === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-muted-foreground p-6">
        <svg
          className="h-12 w-12 mb-3 opacity-30"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M16 7a4 4 0 11-8 0M12 21a9 9 0 11-9 9m9-9v6a3 3 0 01-6 0v-6a3 3 0 006 0v6a3 3 0 01-3 3M16 3h13M5 21H3a2 2 0 01-2-2V6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 010 2h2a2 2 0 010-2V6a2 2 0 00-2-2m8 0V6a3 3 0 01-3 3m3 0a2 2 0 006 0V6a2 2 0 006 0V6a2 2 0 01-3 3m-3 0a2 2 0 00-2 2v10a4 4 0 004 4h4a4 4 0 004-4V6a2 2 0 00-2-2z"
          />
        </svg>
        <p className="text-sm">Sin contrataciones recientes</p>
        <p className="text-xs mt-1">Registra empleados para ver el gráfico</p>
      </div>
    );
  }

  return (
    <div className="w-full">
      <ResponsiveContainer width="100%" height={256} minWidth={0}>
        <BarChart data={chartData} margin={{ top: 10, right: 10, left: 10, bottom: 10 }}>
          <CartesianGrid
            strokeDasharray="3 3"
            vertical={false}
            className="stroke-muted"
            opacity={0.3}
          />
          <XAxis
            dataKey="mes"
            className="text-xs fill-muted-foreground"
            tick={{ fontSize: 11 }}
            tickLine={false}
          />
          <YAxis
            tickFormatter={(value) => value}
            className="text-xs fill-muted-foreground"
            tick={{ fontSize: 11 }}
            domain={[0, Math.ceil(maxContrataciones * 1.2)]}
            tickLine={false}
          />
          <Tooltip content={<CustomTooltip isDark={isDark} />} cursor={{ fill: 'transparent' }} />
          <Bar
            dataKey="contrataciones"
            fill={chartColor}
            radius={[4, 4, 0, 0]}
            maxBarSize={40}
            className="transition-all duration-300"
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default ContratacionesChart;
