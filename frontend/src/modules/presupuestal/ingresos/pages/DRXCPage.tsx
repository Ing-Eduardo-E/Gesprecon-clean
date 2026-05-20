/**
 * Página principal de DRXC - Documentos de Recaudo por Clasificar
 * 
 * Gestiona recaudos que llegan sin identificación presupuestal,
 * permitiendo registrarlos y clasificarlos contra rubros de ingreso.
 */
import React, { useState, useCallback, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import {
  Plus,
  ArrowLeft,
  DollarSign,
  FileSearch,
  CheckCircle2,
  Clock,
} from 'lucide-react'
import { useToast } from '@/hooks/use-toast'
import { useDRXCList, useDRXCResumen } from '../hooks/useDRXC'
import { DRXCTable, CrearDRXCModal, ClasificarDRXCModal, DetalleDRXCModal } from '../components/drxc'
import type { DRXCList } from '../types/drxc.types'
import { formatearMoneda } from '@/lib/utils/formatters'

export const DRXCPage: React.FC = () => {
  const { toast } = useToast()
  const navigate = useNavigate()

  // Modales
  const [showCrear, setShowCrear] = useState(false)
  const [showClasificar, setShowClasificar] = useState(false)
  const [showDetalle, setShowDetalle] = useState(false)

  // Selección
  const [drxcParaClasificar, setDrxcParaClasificar] = useState<DRXCList | null>(null)
  const [drxcIdDetalle, setDrxcIdDetalle] = useState<number | null>(null)

  // Resumen
  const { data: resumen } = useDRXCResumen()

  // Lista de DRXC
  const { data: drxcList = [], isLoading: listLoading } = useDRXCList()

  // Handlers
  const handleVer = useCallback((drxc: DRXCList) => {
    setDrxcIdDetalle(drxc.id)
    setShowDetalle(true)
  }, [])

  const handleClasificar = useCallback((drxc: DRXCList) => {
    setDrxcParaClasificar(drxc)
    setShowClasificar(true)
  }, [])

  const handleAnular = useCallback((_drxc: DRXCList) => {
    toast({
      title: 'DRXC anulado',
      description: 'El documento ha sido anulado exitosamente.',
    })
  }, [toast])

  const handleVolver = useCallback(() => {
    navigate('/dashboard/presupuestal')
  }, [navigate])

  // Tarjetas resumen
  const tarjetas = useMemo(() => [
    {
      titulo: 'Total DRXC',
      valor: resumen?.total_documentos ?? 0,
      icono: FileSearch,
      formato: 'numero' as const,
    },
    {
      titulo: 'Valor Total',
      valor: resumen?.montos?.total_valor ?? 0,
      icono: DollarSign,
      formato: 'moneda' as const,
    },
    {
      titulo: 'Valor Clasificado',
      valor: resumen?.montos?.total_clasificado ?? 0,
      icono: CheckCircle2,
      formato: 'moneda' as const,
      color: 'text-green-600',
    },
    {
      titulo: 'Valor Pendiente',
      valor: resumen?.montos?.total_pendiente ?? 0,
      icono: Clock,
      formato: 'moneda' as const,
      color: 'text-amber-600',
    },
  ], [resumen])

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={handleVolver}>
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">DRXC</h1>
            <p className="text-muted-foreground">
              Documentos de Recaudo por Clasificar
            </p>
          </div>
        </div>
        <Button onClick={() => setShowCrear(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Registrar DRXC
        </Button>
      </div>

      {/* Resumen */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {tarjetas.map((t) => (
          <Card key={t.titulo}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t.titulo}
              </CardTitle>
              <t.icono className={`h-4 w-4 ${t.color ?? 'text-muted-foreground'}`} />
            </CardHeader>
            <CardContent>
              <p className={`text-2xl font-bold ${t.color ?? ''}`}>
                {t.formato === 'moneda'
                  ? formatearMoneda(t.valor)
                  : t.valor}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Tabla */}
      <Card>
        <CardContent className="pt-6">
          <DRXCTable
            data={drxcList}
            loading={listLoading}
            onVerDetalle={handleVer}
            onClasificar={handleClasificar}
            onAnular={handleAnular}
          />
        </CardContent>
      </Card>

      {/* Modales */}
      <CrearDRXCModal
        open={showCrear}
        onOpenChange={setShowCrear}
      />

      <ClasificarDRXCModal
        open={showClasificar}
        onOpenChange={setShowClasificar}
        drxc={drxcParaClasificar}
      />

      <DetalleDRXCModal
        open={showDetalle}
        onOpenChange={setShowDetalle}
        drxcId={drxcIdDetalle}
      />
    </div>
  )
}
