/**
 * Componente para tabla de obligaciones
 * Extraído de ListaObligaciones.tsx para cumplir regla 400 líneas
 * Con soporte completo para dark mode - estilo unificado con CDPs
 */
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { formatearMonedaColombiana, formatearFechaLocal, obtenerColorEstado } from '../../utils/formateoObligaciones';
import AccionesObligacion from './AccionesObligacion';
import type { ObligacionPresupuestal } from '../../../services/obligacionesService';

interface TablaObligacionesProps {
  obligaciones: ObligacionPresupuestal[];
  cargando: boolean;
  onVerDetalle: (id: number) => void;
  onEditar: (id: number) => void;
  onCausar: (id: number) => void;
  onAnular: (id: number) => void;
  onDescargarPDF?: (id: number) => void;
}

export default function TablaObligaciones({
  obligaciones,
  cargando,
  onVerDetalle,
  onEditar,
  onCausar,
  onAnular,
  onDescargarPDF
}: TablaObligacionesProps) {
  if (cargando) {
    return (
      <div className="rounded-lg overflow-hidden">
        <Table>
          <TableBody>
            <TableRow>
              <TableCell colSpan={7} className="py-8 text-center text-xs text-muted-foreground">
                <div className="flex flex-col items-center justify-center">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-orange-600 dark:border-orange-400 mb-3"></div>
                  <span>Cargando obligaciones...</span>
                </div>
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
    );
  }

  if (obligaciones.length === 0) {
    return (
      <div className="rounded-lg overflow-hidden">
        <Table>
          <TableBody>
            <TableRow>
              <TableCell colSpan={7} className="py-12 text-center text-xs text-muted-foreground">
                <p className="font-medium">No se encontraron obligaciones presupuestales</p>
                <p className="text-[10px] mt-1">Intente ajustar los filtros o crear una nueva OP</p>
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
    );
  }

  return (
    <Table>
      <TableHeader>
        <TableRow className="text-xs">
          <TableHead className="h-8">Número OP</TableHead>
          <TableHead className="h-8">RP Origen</TableHead>
          <TableHead className="h-8">Beneficiario</TableHead>
          <TableHead className="h-8">Valor</TableHead>
          <TableHead className="h-8">Estado</TableHead>
          <TableHead className="h-8">Fecha Exp.</TableHead>
          <TableHead className="w-24 h-8">Acciones</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {obligaciones.map((obligacion) => (
          <TableRow key={obligacion.id} className="text-xs">
            <TableCell className="py-1">
              <div className="font-medium text-primary text-xs font-mono">
                {obligacion.numero_op}
              </div>
            </TableCell>
            <TableCell className="py-1">
              <div className="text-xs font-mono">
                {obligacion.rp_numero}
              </div>
            </TableCell>
            <TableCell className="py-1">
              <div className="max-w-[250px]">
                <div
                  className="text-xs font-medium text-orange-600 dark:text-orange-400 truncate"
                  title={obligacion.beneficiario_nombre}
                >
                  {obligacion.beneficiario_nombre}
                </div>
                <div
                  className="text-[10px] text-muted-foreground truncate mt-0.5"
                  title={obligacion.concepto_obligacion}
                >
                  {obligacion.concepto_obligacion}
                </div>
              </div>
            </TableCell>
            <TableCell className="py-1">
              <div className="text-xs font-semibold text-green-700 dark:text-green-400">
                {formatearMonedaColombiana(obligacion.valor_obligacion)}
              </div>
            </TableCell>
            <TableCell className="py-1">
              <Badge 
                variant={obtenerColorEstado(obligacion.estado)} 
                className="text-[10px] px-1 py-0"
              >
                {obligacion.estado}
              </Badge>
            </TableCell>
            <TableCell className="py-1">
              <div className="text-xs">
                {obligacion.fecha_expedicion ? formatearFechaLocal(obligacion.fecha_expedicion) : '-'}
              </div>
            </TableCell>
            <TableCell className="py-1">
              <AccionesObligacion
                obligacion={obligacion}
                onVerDetalle={onVerDetalle}
                onEditar={onEditar}
                onCausar={onCausar}
                onAnular={onAnular}
                onDescargarPDF={onDescargarPDF}
              />
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}