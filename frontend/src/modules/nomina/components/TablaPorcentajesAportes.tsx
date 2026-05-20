/**
 * Tabla de Porcentajes de Aportes
 * Muestra los porcentajes de seguridad social para Colombia 2025
 *
 * Sector Público - No exento de ICBF/SENA (Ley 1607/2012 no aplica)
 */

import { useTheme } from '@/contexts/ThemeContext';
import { PARAMETROS_LEGALES_2025 } from '../styles/nomina-classes';

const APORTES = [
  {
    concepto: 'Salud',
    empleado: PARAMETROS_LEGALES_2025.aportes.salud.empleado,
    empleador: PARAMETROS_LEGALES_2025.aportes.salud.empleador,
    total: PARAMETROS_LEGALES_2025.aportes.salud.total,
    descripcion: 'Entidades Promotoras de Salud',
  },
  {
    concepto: 'Pensión',
    empleado: PARAMETROS_LEGALES_2025.aportes.pension.empleado,
    empleador: PARAMETROS_LEGALES_2025.aportes.pension.empleador,
    total: PARAMETROS_LEGALES_2025.aportes.pension.total,
    descripcion: 'Fondos de Pensión',
  },
  {
    concepto: 'ARL (Clase I)',
    empleado: 0,
    empleador: PARAMETROS_LEGALES_2025.aportes.arl.empleador,
    total: PARAMETROS_LEGALES_2025.aportes.arl.total,
    descripcion: 'Admin. Riesgos Laborales',
  },
  {
    concepto: 'Caja Compensación',
    empleado: 0,
    empleador: PARAMETROS_LEGALES_2025.aportes.ccf.empleador,
    total: PARAMETROS_LEGALES_2025.aportes.ccf.total,
    descripcion: 'Cajas de Compensación Familiar',
  },
  {
    concepto: 'FSP (>4 SMLMV)',
    empleado: PARAMETROS_LEGALES_2025.aportes.fsp.empleado,
    empleador: 0,
    total: PARAMETROS_LEGALES_2025.aportes.fsp.total,
    descripcion: 'Fondo de Solidaridad Pensional',
  },
  {
    concepto: 'ICBF',
    empleado: 0,
    empleador: PARAMETROS_LEGALES_2025.aportes.icbf.empleador,
    total: PARAMETROS_LEGALES_2025.aportes.icbf.total,
    descripcion: 'Instituto Colombiano de Bienestar Familiar',
  },
  {
    concepto: 'SENA',
    empleado: 0,
    empleador: PARAMETROS_LEGALES_2025.aportes.sena.empleador,
    total: PARAMETROS_LEGALES_2025.aportes.sena.total,
    descripcion: 'Servicio Nacional de Aprendizaje',
  },
  {
    concepto: 'ESAP',
    empleado: 0,
    empleador: PARAMETROS_LEGALES_2025.aportes.esap.empleador,
    total: PARAMETROS_LEGALES_2025.aportes.esap.total,
    descripcion: 'Escuela Superior de Admin. Pública',
  },
  {
    concepto: 'Min. Educación',
    empleado: 0,
    empleador: PARAMETROS_LEGALES_2025.aportes.minEducacion.empleador,
    total: PARAMETROS_LEGALES_2025.aportes.minEducacion.total,
    descripcion: 'Aportes Parafiscales - Educación',
  },
];

interface TablaPorcentajesAportesProps {
  showDescription?: boolean;
}

export function TablaPorcentajesAportes({
  showDescription = false,
}: TablaPorcentajesAportesProps) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';

  const formatPercent = (value: number) => {
    return `${(value * 100).toFixed(2)}%`;
  };

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border">
            <th className="text-left py-3 font-semibold text-foreground">Concepto</th>
            <th className="text-center py-3 font-semibold text-foreground">Empleado</th>
            <th className="text-center py-3 font-semibold text-foreground">Empleador</th>
            <th className="text-center py-3 font-semibold text-foreground">Total</th>
            {showDescription && (
              <th className="text-left py-3 font-semibold text-foreground">Descripción</th>
            )}
          </tr>
        </thead>
        <tbody>
          {APORTES.map((aporte, index) => (
            <tr
              key={aporte.concepto}
              className={`border-b border-border transition-colors ${
                index % 2 === 0
                  ? isDark
                    ? 'bg-slate-900/30'
                    : 'bg-slate-50'
                  : ''
              }`}
            >
              <td className="py-3 font-medium text-foreground">
                {aporte.concepto}
              </td>
              <td className="py-3 text-center text-muted-foreground">
                {aporte.empleado > 0 ? formatPercent(aporte.empleado) : '-'}
              </td>
              <td className="py-3 text-center text-muted-foreground">
                {formatPercent(aporte.empleador)}
              </td>
              <td className="py-3 text-center font-semibold text-foreground">
                {formatPercent(aporte.total)}
              </td>
              {showDescription && (
                <td className="py-3 text-xs text-muted-foreground">
                  {aporte.descripcion}
                </td>
              )}
            </tr>
          ))}
        </tbody>
        <tfoot className="border-t border-border bg-muted/30">
          <tr>
            <td
              colSpan={showDescription ? 5 : 4}
              className="py-2 text-xs text-muted-foreground text-center"
            >
              <strong>Nota:</strong> Sector público no exento de ICBF, SENA, ESAP ni aportes parafiscales de
              educación (Ley 1607/2012 no aplica)
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}

export default TablaPorcentajesAportes;
