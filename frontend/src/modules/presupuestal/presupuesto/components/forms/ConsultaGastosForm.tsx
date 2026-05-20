/**
 * Formulario de consulta de catálogos de gastos - COMPACTO
 * Muestra catálogos CCPET o EICE según tipo de empresa
 * Usa variables CSS y shadcn/ui estándar
 */

import { Card, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { TrendingDown, Building2, AlertCircle } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { useAuth } from '@/modules/autenticacion'
import { useCatalogos } from '../../../hooks/useCatalogos'
import { usePaginacionExportacion } from '../../../hooks/usePaginacionExportacion'
import { TipoPresupuesto } from '../../../shared/types/presupuestal.types'
import { TablaCatalogos } from '../ui/TablaCatalogos'
import { ControlesCatalogos } from '../ui/ControlesCatalogos'

interface ConsultaGastosFormProps {
  className?: string
}

export function ConsultaGastosForm({ className = '' }: ConsultaGastosFormProps) {
  const { user } = useAuth()
  const {
    datos: catalogos,
    cargando,
    error,
    tipoEmpresa,
    metadatos,
    esEmpresaPublica
  } = useCatalogos(TipoPresupuesto.GASTO)
  
  // Hook de paginación y exportación
  const {
    paginaActual,
    totalPaginas,
    catalogosPaginados,
    filtros,
    actualizarFiltros,
    irAPagina,
    nivelesDisponibles,
    estadisticas,
    exportarATodos,
    exportarAuxiliares,
    exportarFinales,
    exportarPorNivel,
    exportarFiltrados,
    itemsPorPagina
  } = usePaginacionExportacion(catalogos)

  // Información de la empresa
  const empresaInfo = {
    nombre: user?.empresa?.nombre || 'Empresa no identificada',
    tipo: tipoEmpresa,
    descripcion: esEmpresaPublica 
      ? 'Entidad Pública Territorial' 
      : 'Empresa Industrial y Comercial del Estado'
  }

  // Información del tipo de catálogo que se está mostrando
  const catalogoInfo = {
    titulo: esEmpresaPublica ? 'CCPET - Catálogo de Gastos' : 'EICE - Catálogo de Gastos',
    descripcion: esEmpresaPublica 
      ? 'Clasificación presupuestal de gastos para entidades territoriales'
      : 'Clasificación presupuestal de gastos para empresas del estado',
    sigla: esEmpresaPublica ? 'CCPET' : 'EICE'
  }

  return (
    <div className={`space-y-4 bg-pres-bg min-h-screen p-6 ${className}`}>
      {/* Header compacto */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <TrendingDown className="w-5 h-5 text-primary" />
              <div>
                <CardTitle className="gesprecon-text-info-strong text-lg">
                  Consulta de Catálogos de Gastos
                </CardTitle>
                <CardDescription className="gesprecon-text-info-muted">
                  {empresaInfo.nombre} - {catalogoInfo.titulo}
                </CardDescription>
              </div>
            </div>
            
            <Badge variant="secondary" className="gesprecon-btn-info">
              <Building2 className="w-3 h-3 mr-1" />
              {catalogoInfo.sigla}
            </Badge>
          </div>
        </CardHeader>
      </Card>

      {/* Información de acceso compacta */}
      {metadatos && (
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            Acceso autorizado a {metadatos.total_registros} registros del catálogo {metadatos.tabla}.
          </AlertDescription>
        </Alert>
      )}

      {/* Controles de filtrado y exportación */}
      <ControlesCatalogos
        filtros={filtros}
        onFiltrosChange={actualizarFiltros}
        nivelesDisponibles={nivelesDisponibles}
        estadisticas={estadisticas}
        onExportarTodos={() => exportarATodos(`gastos_${catalogoInfo.sigla.toLowerCase()}_completo`)}
        onExportarAuxiliares={() => exportarAuxiliares(`gastos_${catalogoInfo.sigla.toLowerCase()}_auxiliares`)}
        onExportarFinales={() => exportarFinales(`gastos_${catalogoInfo.sigla.toLowerCase()}_finales`)}
        onExportarPorNivel={(nivel) => exportarPorNivel(nivel, `gastos_${catalogoInfo.sigla.toLowerCase()}_nivel_${nivel}`)}
        onExportarFiltrados={() => exportarFiltrados(`gastos_${catalogoInfo.sigla.toLowerCase()}_filtrados`)}
        tipoPresupuesto="Gastos"
        tipoEmpresa={catalogoInfo.sigla}
      />

      {/* Tabla de catálogos con paginación */}
      <TablaCatalogos
        catalogos={catalogosPaginados}
        cargando={cargando}
        error={error}
        titulo={catalogoInfo.titulo}
        descripcion={`${catalogoInfo.descripcion} - Mostrando ${catalogosPaginados.length} de ${estadisticas.filtrados} registros`}
        // Props de paginación
        mostrarPaginacion={true}
        paginaActual={paginaActual}
        totalPaginas={totalPaginas}
        totalRegistros={estadisticas.filtrados}
        registrosPorPagina={itemsPorPagina}
        onCambiarPagina={irAPagina}
      />
    </div>
  )
}