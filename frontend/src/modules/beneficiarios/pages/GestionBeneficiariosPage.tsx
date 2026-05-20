/**
 * Página de Gestión de Beneficiarios
 * Sistema GESPRECON - Módulo Independiente
 *
 * Propósito:
 * - Vista principal del módulo Beneficiarios
 * - Integra lista y formulario de beneficiarios
 * - Gestión completa CRUD
 *
 * Acceso:
 * - ADMIN_GENERAL: Gestión completa
 * - SUPERADMIN: Solo lectura (empresas gestionan sus propios beneficiarios)
 * - USUARIO: Según permisos del módulo PRESUPUESTO
 */

import React, { useState } from 'react'
import { Users, Plus, ArrowLeft, FileSpreadsheet, Download } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { useToast } from '@/hooks/use-toast'
import { ListaBeneficiarios } from '../components/ListaBeneficiarios'
import { FormularioBeneficiario } from '../components/FormularioBeneficiario'
import { ModalImportarExcel } from '../components/ModalImportarExcel'
import { beneficiariosService } from '../services/beneficiariosService'
import type { Beneficiario } from '../types/beneficiarios.types'
import { logger } from '@/utils/logger'

type Vista = 'lista' | 'crear' | 'editar'

export const GestionBeneficiariosPage: React.FC = () => {
  const [vista, setVista] = useState<Vista>('lista')
  const [beneficiarioSeleccionado, setBeneficiarioSeleccionado] = useState<Beneficiario | undefined>()
  const [mostrarImportacion, setMostrarImportacion] = useState(false)
  const [exportando, setExportando] = useState(false)
  const { toast } = useToast()

  const handleCrear = () => {
    setBeneficiarioSeleccionado(undefined)
    setVista('crear')
  }

  const handleEditar = (beneficiario: Beneficiario) => {
    setBeneficiarioSeleccionado(beneficiario)
    setVista('editar')
  }

  const handleVolver = () => {
    setBeneficiarioSeleccionado(undefined)
    setVista('lista')
  }

  const handleSuccess = () => {
    setVista('lista')
    setBeneficiarioSeleccionado(undefined)
  }

  const handleImportSuccess = () => {
    // El modal se cierra automáticamente, solo necesitamos refrescar la lista
    // La lista se refrescará automáticamente al cerrar el modal
    setMostrarImportacion(false)
  }

  const handleExportar = async () => {
    try {
      setExportando(true)
      await beneficiariosService.exportarAExcel()
      toast({
        title: '✅ Exportación exitosa',
        description: 'El archivo Excel se ha descargado correctamente',
        variant: 'default'
      })
    } catch (error) {
      logger.error('Error al exportar:', error)
      toast({
        title: '❌ Error al exportar',
        description: 'No se pudo generar el archivo Excel',
        variant: 'destructive'
      })
    } finally {
      setExportando(false)
    }
  }

  if (vista === 'lista') {
    return (
      <div className="container mx-auto py-6 space-y-6">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Users className="h-6 w-6 text-gesprecon-primary" />
              <h1 className="text-3xl font-bold tracking-tight">Beneficiarios</h1>
            </div>
            <p className="text-muted-foreground">
              Gestión de terceros, proveedores, empleados y responsables
            </p>
          </div>
          
          <div className="flex gap-2">
            <Button 
              variant="outline" 
              onClick={handleExportar}
              disabled={exportando}
              className="gap-2 border-green-600 text-green-700 hover:bg-green-50"
            >
              <Download className="h-4 w-4" />
              {exportando ? 'Exportando...' : 'Exportar Excel'}
            </Button>
            
            <Button 
              variant="outline" 
              onClick={() => setMostrarImportacion(true)} 
              className="gap-2 border-blue-600 text-blue-700 hover:bg-blue-50"
            >
              <FileSpreadsheet className="h-4 w-4" />
              Importar Excel
            </Button>
            
            <Button 
              onClick={handleCrear} 
              className="gap-2 bg-blue-600 text-white hover:bg-blue-700 shadow-md"
            >
              <Plus className="h-4 w-4" />
              Nuevo Beneficiario
            </Button>
          </div>
        </div>

        <Card className="gesprecon-card-transparent">
          <CardContent className="p-6">
            <ListaBeneficiarios onEditar={handleEditar} />
          </CardContent>
        </Card>

        <ModalImportarExcel 
          open={mostrarImportacion}
          onClose={() => setMostrarImportacion(false)}
          onSuccess={handleImportSuccess}
        />
      </div>
    )
  }

  return (
    <div className="container mx-auto py-6 space-y-6 pt-[50px]">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={handleVolver}>
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Users className="h-6 w-6 text-gesprecon-primary" />
              <h1 className="text-3xl font-bold tracking-tight">
                {vista === 'crear' ? 'Nuevo Beneficiario' : 'Editar Beneficiario'}
              </h1>
            </div>
            <p className="text-muted-foreground">
              {vista === 'crear' 
                ? 'Complete los datos del nuevo beneficiario' 
                : `Actualizar información de ${beneficiarioSeleccionado?.razon_social || beneficiarioSeleccionado?.nombre_completo}`
              }
            </p>
          </div>
        </div>
        <Button 
          onClick={handleVolver}
          className="gap-2 bg-red-600 text-white hover:bg-red-700 shadow-lg"
        >
          <ArrowLeft className="h-4 w-4" />
          Cerrar y Volver
        </Button>
      </div>

      <Card className="gesprecon-card-transparent">
        <CardContent className="p-6">
          <FormularioBeneficiario
            onBack={handleVolver}
            beneficiario={beneficiarioSeleccionado}
            mode={vista === 'crear' ? 'create' : 'edit'}
            onSuccess={handleSuccess}
          />
        </CardContent>
      </Card>
    </div>
  )
}

export default GestionBeneficiariosPage