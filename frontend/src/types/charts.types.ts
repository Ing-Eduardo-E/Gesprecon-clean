/**
 * Tipos centralizados para componentes de gráficos (Recharts)
 *
 * Estos tipos ayudan a tipar correctamente los componentes CustomTooltip
 * y eliminar el uso de `any` en gráficos.
 */

/**
 * Props estándar para tooltips de gráficos de Recharts
 */
export interface ChartTooltipProps {
  active?: boolean;
  payload?: Array<{
    name?: string;
    value?: number | string;
    payload?: {
      [key: string]: unknown;
    };
  }>;
  isDark?: boolean;
}

/**
 * Datos de tooltip para gráfico de contrataciones
 */
export interface ContratacionesTooltipData {
  mes: string;
  contrataciones: number;
}

/**
 * Datos de tooltip para gráfico de costo de nómina
 */
export interface CostoNominaTooltipData {
  periodo: string;
  costoTotal: number;
  empleadosCount: number;
}

/**
 * Datos de tooltip para gráfico de aging de cartera
 */
export interface AgingTooltipData {
  rango: string;
  valor: number;
  cantidad: number;
}

/**
 * Opciones de color para gráficos
 */
export interface ChartColorOptions {
  primary: string;
  secondary?: string;
  background?: string;
  text?: string;
}

/**
 * Colores para gráficos en modo claro
 */
export const CHART_COLORS_LIGHT: ChartColorOptions = {
  primary: '#3b82f6',
  secondary: '#10b981',
  background: '#ffffff',
  text: '#1e293b',
};

/**
 * Colores para gráficos en modo oscuro
 */
export const CHART_COLORS_DARK: ChartColorOptions = {
  primary: '#60a5fa',
  secondary: '#3b82f6',
  background: '#1e293b',
  text: '#f8fafc',
};
