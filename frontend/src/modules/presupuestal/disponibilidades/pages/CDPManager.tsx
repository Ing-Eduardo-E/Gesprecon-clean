import React, { useState } from 'react'
import ListaCDPPage from './ListaCDPPage'
import CrearCDPPage from './CrearCDPPage'
import EditarCDPPage from './EditarCDPPage'
import DetalleCDPPage from './DetalleCDPPage'

type VistaActual = 'lista' | 'crear' | 'editar' | 'detalle'

interface CDPManagerProps {
  onCerrar?: () => void
}

const CDPManager: React.FC<CDPManagerProps> = ({ onCerrar }) => {
  const [vistaActual, setVistaActual] = useState<VistaActual>('lista')
  const [cdpSeleccionado, setCdpSeleccionado] = useState<number | null>(null)

  const handleVolverLista = () => {
    setVistaActual('lista')
    setCdpSeleccionado(null)
  }

  const handleNuevoCDP = () => {
    setVistaActual('crear')
  }

  const handleEditarCDP = (id: number) => {
    setCdpSeleccionado(id)
    setVistaActual('editar')
  }

  const handleVerDetalleCDP = (id: number) => {
    setCdpSeleccionado(id)
    setVistaActual('detalle')
  }

  const renderVistaActual = () => {
    switch (vistaActual) {
      case 'crear':
        return (
          <CrearCDPPage onCerrar={handleVolverLista} />
        )
      case 'editar':
        return cdpSeleccionado ? (
          <EditarCDPPage
            onCerrar={handleVolverLista}
            cdpId={cdpSeleccionado}
          />
        ) : (
          <div className="text-center py-6">
            <p className="text-muted-foreground text-xs">No se ha seleccionado un CDP para editar</p>
          </div>
        )
      case 'detalle':
        return cdpSeleccionado ? (
          <DetalleCDPPage
            onCerrar={handleVolverLista}
            onEditar={handleEditarCDP}
            cdpId={cdpSeleccionado}
          />
        ) : (
          <div className="text-center py-6">
            <p className="text-muted-foreground text-xs">No se ha seleccionado un CDP para ver</p>
          </div>
        )
      case 'lista':
      default:
        return (
          <ListaCDPPage
            onCerrar={onCerrar}
            onNuevoCDP={handleNuevoCDP}
            onEditarCDP={handleEditarCDP}
            onVerDetalleCDP={handleVerDetalleCDP}
          />
        )
    }
  }

  return (
    <div>
      {renderVistaActual()}
    </div>
  )
}

export default CDPManager
