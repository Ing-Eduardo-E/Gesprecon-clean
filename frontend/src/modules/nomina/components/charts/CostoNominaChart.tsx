/**
 * Gráfico de Costo de Nómina
 * Componente Recharts adaptado al stack de Gesprecon
 *
 * Muestra el costo total (neto + aportes patronales + provisiones)
 * de los últimos 6 periodos aprobados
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
import { nominaColors, formatCurrency, getChartColor } from '../../styles/nomina-classes';
import type { ChartTooltipProps, CostoNominaTooltipData } from '@/types/charts.types';

export interface CostoNominaData {
  id: number;
  periodo: string;
  anio: number;
  mes: number;
  totalNeto: number;
  totalDevengado: number;
  totalAportesPatronales: number;
  totalProvisiones: number;
  costoTotal: number;
  empleadosCount: number;
}

interface CostoNominaChartProps {
  data?: CostoNominaData[];
  isLoading?: boolean;
}

const MESES_LABELS = [
  '',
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

  const data = payload[0].payload as CostoNominaTooltipData;
  return (
    <div
      className={`rounded-lg border p-3 shadow-lg ${
        isDark
          ? 'bg-slate-800 border-slate-700'
          : 'bg-white border-slate-200'
      }`}
    >
      <p className="font-semibold text-sm mb-1">{data.periodo}</p>
      <p className="text-sm text-muted-foreground mb-1">
        Costo total:{' '}
        <span className="font-medium text-foreground">
          {formatCurrency(data.costoTotal)}
        </span>
      </p>
      <p className="text-xs text-muted-foreground">
        {data.empleadosCount} empleados
      </p>
    </div>
  );
};

export function CostoNominaChart({
  data = [],
  isLoading = false,
}: CostoNominaChartProps) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';

  // Formatear datos para el gráfico
  const chartData = useMemo(() => {
    if (!data || data.length === 0) return [];

    // Ordenar por fecha descendente y tomar los últimos 6
    const sortedData = [...data]
      .sort((a, b) => {
        if (b.anio !== a.anio) return b.anio - a.anio;
        return b.mes - a.mes;
      })
      .slice(0, 6)
      .reverse(); // Invertir para mostrar en orden cronológico

    return sortedData.map((item) => {
      const costoTotal = item.costoTotal || 0;
      const mesLabel = MESES_LABELS[item.mes] || item.mes.toString();
      return {
        periodo: `${mesLabel} ${item.anio.toString().slice(-2)}`,
        costoTotal,
        costoTotalMillones: costoTotal / 1000000, // En millones para el eje Y
        empleadosCount: item.empleadosCount || 0,
      };
    });
  }, [data]);

  // Estado vacío
  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-muted-foreground">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-nomin-accent-copper mb-4" />
        <p className="text-sm">Cargando datos...</p>
      </div>
    );
  }

  if (chartData.length === 0) {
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
            d="M3.75 3v11.25A2.25 2.25 0 006 16.5v-8.25A2.25 2.25 0 018.25 7.5h3.75a2.25 2.25 0 012.25 2.25v8.25a2.25 2.25 0 01-2.25 2.25H3.75z"
          />
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M3.75 7.5h16.5M9 6.75h.75a.75.75 0 010 1.5h.75a.75.75 0 010-1.5H9z"
          />
        </svg>
        <p className="text-sm">No hay periodos aprobados</p>
        <p className="text-xs mt-1">Aprueba periodos de nómina para ver el gráfico</p>
      </div>
    );
  }

  const maxValue = Math.max(...chartData.map(d => d.costoTotalMillones));
  const chartColor = getChartColor('costoNomina', isDark);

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
            dataKey="periodo"
            className="text-xs fill-muted-foreground"
            tick={{ fontSize: 11 }}
            tickLine={false}
          />
          <YAxis
            tickFormatter={(value) => `$${value}M`}
            className="text-xs fill-muted-foreground"
            tick={{ fontSize: 11 }}
            domain={[0, Math.ceil(maxValue * 1.1)]}
            tickLine={false}
          />
          <Tooltip content={<CustomTooltip isDark={isDark} />} cursor={{ fill: 'transparent' }} />
          <Bar
            dataKey="costoTotalMillones"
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

export default CostoNominaChart;
