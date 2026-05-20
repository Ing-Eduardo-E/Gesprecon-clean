/**
 * Tabla de rubros presupuestales para gastos
 * Extraído de FormularioPresupuestoGastos.tsx para cumplir regla de 400 líneas
 */

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Search, AlertTriangle, FileBarChart } from 'lucide-react'
import type { RubroPresupuestoGasto } from '../../types/presupuesto.types'

interface TablaRubrosGastosProps {
  rubros: RubroPresupuestoGasto[]
  filtro: string
  onFiltroChange: (filtro: string) => void
}

export function TablaRubrosGastos({ 
  rubros, 
  filtro, 
  onFiltroChange 
}: TablaRubrosGastosProps) {
  const formatCurrency = (value: number): string => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value)
  }

  // Función para ordenar jerárquicamente los rubros
  const ordenarJerarquicamente = (rubros: RubroPresupuestoGasto[]): RubroPresupuestoGasto[] => {
    return [...rubros].sort((a, b) => {
      return a.codigo_completo.localeCompare(b.codigo_completo)
    })
  }

  // Filtrar rubros por búsqueda
  const rubrosFiltrados = ordenarJerarquicamente(
    rubros.filter(rubro =>
      rubro.codigo_completo.toLowerCase().includes(filtro.toLowerCase()) ||
      rubro.nombre_cuenta.toLowerCase().includes(filtro.toLowerCase())
    )
  )

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-lg flex items-center gap-2">
          <FileBarChart className="h-5 w-5" />
          Árbol Presupuestal - Solo Cuentas Finales - Gastos ({rubrosFiltrados.length} rubros)
        </CardTitle>
        <div className="flex items-center space-x-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
            <Input
              placeholder="Buscar por código o nombre..."
              value={filtro}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => onFiltroChange(e.target.value)}
              className="pl-10"
            />
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Código</TableHead>
              <TableHead>Nombre de la Cuenta</TableHead>
              <TableHead>Tipo</TableHead>
              <TableHead className="text-right">Presupuesto Actual</TableHead>
              <TableHead className="text-right">Comprometido</TableHead>
              <TableHead className="text-right">CDPs Elaborados</TableHead>
              <TableHead className="text-right">Disponible</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rubrosFiltrados.map((rubro) => (
              <TableRow key={rubro.id} className={rubro.error ? "bg-red-50 dark:bg-red-900/20" : ""}>
                <TableCell className="font-mono text-sm">
                  <div className={`flex items-center pl-${(rubro.nivel - 1) * 5}`}>
                    {rubro.codigo_completo}
                  </div>
                </TableCell>
                <TableCell>
                  <div className={`text-sm pl-${(rubro.nivel - 1) * 5} ${rubro.tipo === 'A' ? 'font-semibold text-gesprecon-fog' : ''}`}>
                    {rubro.nombre_cuenta}
                    {rubro.error && (
                      <div className="flex items-center gap-1 mt-1 text-red-600">
                        <AlertTriangle className="h-3 w-3" />
                        <span className="text-xs">{rubro.error}</span>
                      </div>
                    )}
                  </div>
                </TableCell>
                <TableCell>
                  <Badge 
                    variant={rubro.tipo === 'C' ? "default" : "secondary"}
                    className="text-xs"
                  >
                    {rubro.tipo === 'C' ? 'Cuenta Final' : 'Auxiliar'}
                  </Badge>
                </TableCell>
                <TableCell className="text-right font-mono text-sm">
                  {rubro.tipo === 'C' ? formatCurrency(rubro.presupuesto_actual) : '-'}
                </TableCell>
                <TableCell className="text-right font-mono text-sm">
                  {rubro.tipo === 'C' ? (
                    <span className="text-orange-600">
                      {formatCurrency(rubro.valor_comprometido)}
                    </span>
                  ) : '-'}
                </TableCell>
                <TableCell className="text-right font-mono text-sm">
                  {rubro.tipo === 'C' ? (
                    <span className="text-yellow-600">
                      {formatCurrency(rubro.valor_cdps_elaborados)}
                    </span>
                  ) : '-'}
                </TableCell>
                <TableCell className="text-right font-mono text-sm">
                  {rubro.tipo === 'C' ? (
                    <span className={rubro.disponible > 0 ? "text-green-600" : "text-red-600"}>
                      {formatCurrency(rubro.disponible)}
                    </span>
                  ) : '-'}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  )
}
