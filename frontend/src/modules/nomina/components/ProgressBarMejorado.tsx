/**
 * Barra de progreso mejorada para Configuración de Rubros
 * Con buen contraste y tema aplicado
 */
import React from 'react';
import { CheckCircle, AlertCircle, RefreshCw } from 'lucide-react';

export interface ProgressBarProps {
  configured: number;
  total: number;
}

export function ProgressBar({ configured, total }: ProgressBarProps) {
  const pct = total > 0 ? Math.round((configured / total) * 100) : 0;
  const allDone = configured === total;

  return (
    <div className="flex items-center gap-4">
      <div className="flex-1">
        <div className="flex justify-between items-center mb-1.5">
          <span className="text-sm font-medium text-slate-700 dark:text-slate-300">
            {configured} de {total} grupos configurados
          </span>
          <span className={`text-xs font-semibold ${allDone
            ? 'text-emerald-600 dark:text-emerald-400'
            : 'text-slate-700 dark:text-slate-200'
          }`}>
            {pct}%
          </span>
        </div>
      </div>

      {/* Barra de progreso con mejor contraste */}
      <div className="h-2 flex-1 bg-emerald-100 dark:bg-emerald-900/50 rounded-full overflow-hidden">
        <div
          ref={(ref) => {
            if (ref.current) {
              ref.current.style.width = `${pct}%`;
            }
          }}
          className={`h-full rounded-full transition-all duration-500 ease-out ${
            allDone
              ? 'bg-gradient-to-r from-blue-500 to-indigo-400'
              : pct < 100
              ? 'bg-gradient-to-r from-blue-500 to-indigo-400'
              : 'bg-slate-200 dark:bg-slate-700'
          }`}
        />
      </div>

      {/* Indicador de estado */}
      <div className="flex items-center justify-center">
        {allDone ? (
          <div className="h-5 w-5 rounded-full bg-emerald-100 dark:bg-emerald-900 flex items-center justify-center">
            <CheckCircle className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
          </div>
        ) : (
          <div className="h-5 w-5 rounded-full bg-slate-300 dark:bg-slate-700 flex items-center justify-center">
            <RefreshCw className="h-3 w-3 text-slate-700 dark:text-slate-600 animate-spin" />
          </div>
        )}
      </div>
    </div>
  );
}

export default ProgressBar;
