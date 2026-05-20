/**
 * Diagrama de flujo visual mejorado
 * Mostrar de forma clara cómo funciona el cálculo de nómina
 */
import { Layers, ArrowRight, FilePlus, FileCheck, Users } from 'lucide-react';

export function FlujoDiagramaMejorado() {
  return (
    <div className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400 flex-wrap">
      {/* Iconos con buena legibilidad */}
      <div className="flex items-center gap-1.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg px-3 py-1.5">
        <Users className="h-4 w-4 text-slate-600 dark:text-slate-400" />
        <span className="text-slate-700 dark:text-slate-300 font-medium">Calcular Nómina</span>
      </div>
      <ArrowRight className="h-4 w-4 text-slate-400 flex-shrink-0" />
      <div className="flex items-center gap-1.5 bg-indigo-50 dark:bg-indigo-900 border border-indigo-200 dark:border-indigo-800 rounded-lg px-3 py-1.5">
        <Layers className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
        <span className="text-indigo-700 dark:text-indigo-300 font-medium">Rubros Configurados</span>
      </div>
      <ArrowRight className="h-4 w-4 text-slate-400 flex-shrink-0" />
      <div className="flex items-center gap-1.5 bg-emerald-50 dark:bg-emerald-900 border border-emerald-200 dark:border-emerald-800 rounded-lg px-3 py-1.5">
        <FilePlus className="h-4 w-4 text-blue-600 dark:text-blue-300" />
        <span className="text-emerald-700 dark:text-emerald-300 font-medium">CDP creado</span>
      </div>
      <ArrowRight className="h-4 w-4 text-slate-400 flex-shrink-0" />
      <div className="flex items-center gap-1.5 bg-blue-50 dark:bg-blue-900 border border-blue-200 dark:border-blue-800 rounded-lg px-3 py-1.5">
        <FileCheck className="h-4 w-4 text-blue-600 dark:text-blue-400" />
        <span className="text-blue-700 dark:text-blue-300 font-medium">RP creado</span>
      </div>
      <ArrowRight className="h-4 w-4 text-slate-400 flex-shrink-0" />
      <div className="flex items-center gap-1.5 bg-violet-50 dark:bg-violet-900 border border-violet-200 dark:border-violet-800 rounded-lg px-3 py-1.5">
        <FilePlus className="h-4 w-4 text-violet-600 dark:text-violet-400" />
        <span className="text-violet-700 dark:text-violet-300 font-medium">OP creada</span>
      </div>
      <ArrowRight className="h-4 w-4 text-slate-400 flex-shrink-0" />
      <div className="flex items-center gap-1.5 bg-amber-50 dark:bg-amber-900 border border-amber-200 dark:border-amber-800 rounded-lg px-3 py-1.5">
        <FilePlus className="h-4 w-4 text-amber-600 dark:text-amber-400" />
        <span className="text-amber-700 dark:text-amber-300 font-medium">PP creada</span>
      </div>
      <ArrowRight className="h-4 w-4 text-slate-400 flex-shrink-0" />
      <div className="flex items-center gap-1.5 bg-rose-50 dark:bg-rose-900 border border-rose-200 dark:border-rose-800 rounded-lg px-3 py-1.5">
        <FilePlus className="h-4 w-4 text-rose-600 dark:text-rose-400" />
        <span className="text-rose-700 dark:text-rose-300 font-medium">CE creada</span>
      </div>
      <ArrowRight className="h-4 w-4 text-slate-400 flex-shrink-0" />
      <div className="flex items-center gap-1.5 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg px-3 py-1.5">
        <FileCheck className="h-4 w-4 text-slate-600 dark:text-slate-400" />
        <span className="text-slate-700 dark:text-slate-300 font-medium">Cálculo de Nómina</span>
      </div>
    </div>
  );
}
