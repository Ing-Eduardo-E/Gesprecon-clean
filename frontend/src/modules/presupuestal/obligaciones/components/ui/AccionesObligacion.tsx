/**
 * Componente para acciones de obligaciones
 * Extraído de ListaObligaciones.tsx para cumplir regla 400 líneas
 * Con soporte dark mode - estilo unificado con CDPs
 */
import { Download, Eye, Edit, CheckCircle, XCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';

import type { ObligacionPresupuestal } from '../../../services/obligacionesService';

interface AccionesObligacionProps {
  obligacion: ObligacionPresupuestal;
  onVerDetalle: (id: number) => void;
  onEditar: (id: number) => void;
  onCausar: (id: number) => void;
  onAnular: (id: number) => void;
  onDescargarPDF?: (id: number) => void;
}

export default function AccionesObligacion({
  obligacion,
  onVerDetalle,
  onEditar,
  onCausar,
  onAnular,
  onDescargarPDF
}: AccionesObligacionProps) {
  // Usar los flags del backend si están disponibles, sino calcular localmente
  const puedeEditar = obligacion.puede_editarse ?? obligacion.estado === 'ELABORADA';
  const puedeCausar = obligacion.puede_causarse ?? obligacion.estado === 'ELABORADA';
  const puedeAnular = obligacion.puede_anularse ?? (obligacion.estado !== 'ANULADA' && obligacion.estado !== 'PAGADA');

  return (
    <TooltipProvider>
      <div className="flex items-center justify-center gap-1">
        {/* Ver Detalle - Siempre activo */}
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="sm"
              className="h-7 w-7 p-0 hover:bg-blue-100 dark:hover:bg-blue-900/40 hover:text-blue-700 dark:hover:text-blue-400 text-slate-600 dark:text-slate-400"
              onClick={() => onVerDetalle(obligacion.id)}
            >
              <Eye className="h-4 w-4" />
            </Button>
          </TooltipTrigger>
          <TooltipContent side="top">
            <p>Ver detalle</p>
          </TooltipContent>
        </Tooltip>

        {/* Editar */}
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="sm"
              className={`h-7 w-7 p-0 ${puedeEditar
                ? 'hover:bg-yellow-100 dark:hover:bg-yellow-900/40 hover:text-yellow-700 dark:hover:text-yellow-400 text-slate-600 dark:text-slate-400'
                : 'text-slate-300 dark:text-slate-600 cursor-not-allowed'
                }`}
              onClick={() => puedeEditar && onEditar(obligacion.id)}
              disabled={!puedeEditar}
            >
              <Edit className="h-4 w-4" />
            </Button>
          </TooltipTrigger>
          <TooltipContent side="top">
            <p>{puedeEditar ? 'Editar obligación' : 'No se puede editar (estado actual)'}</p>
          </TooltipContent>
        </Tooltip>

        {/* Causar */}
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="sm"
              className={`h-7 w-7 p-0 ${puedeCausar
                ? 'hover:bg-green-100 dark:hover:bg-green-900/40 hover:text-green-700 dark:hover:text-green-400 text-slate-600 dark:text-slate-400'
                : 'text-slate-300 dark:text-slate-600 cursor-not-allowed'
                }`}
              onClick={() => puedeCausar && onCausar(obligacion.id)}
              disabled={!puedeCausar}
            >
              <CheckCircle className="h-4 w-4" />
            </Button>
          </TooltipTrigger>
          <TooltipContent side="top">
            <p>{puedeCausar ? 'Causar obligación' : 'No se puede causar (estado actual)'}</p>
          </TooltipContent>
        </Tooltip>

        {/* Anular */}
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="sm"
              className={`h-7 w-7 p-0 ${puedeAnular
                ? 'hover:bg-red-100 dark:hover:bg-red-900/40 hover:text-red-700 dark:hover:text-red-400 text-slate-600 dark:text-slate-400'
                : 'text-slate-300 dark:text-slate-600 cursor-not-allowed'
                }`}
              onClick={() => puedeAnular && onAnular(obligacion.id)}
              disabled={!puedeAnular}
            >
              <XCircle className="h-4 w-4" />
            </Button>
          </TooltipTrigger>
          <TooltipContent side="top">
            <p>{puedeAnular ? 'Anular obligación' : 'No se puede anular (estado actual)'}</p>
          </TooltipContent>
        </Tooltip>

        {/* Descargar PDF */}
        {onDescargarPDF && (
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="sm"
                className="h-7 w-7 p-0 hover:bg-indigo-100 dark:hover:bg-indigo-900/40 hover:text-indigo-700 dark:hover:text-indigo-400 text-slate-600 dark:text-slate-400"
                onClick={() => onDescargarPDF(obligacion.id)}
              >
                <Download className="h-4 w-4" />
              </Button>
            </TooltipTrigger>
            <TooltipContent side="top">
              <p>Descargar PDF</p>
            </TooltipContent>
          </Tooltip>
        )}
      </div>
    </TooltipProvider>
  );
}
