import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'

export function FacturaDetallePage() {
  const { id }   = useParams<{ id: string }>()
  const navigate = useNavigate()
  return (
    <div className="space-y-4">
      <button
        type="button"
        onClick={() => navigate(-1)}
        className="flex items-center gap-2 text-sm text-neutral-500 hover:text-neutral-700"
      >
        <ArrowLeft className="h-4 w-4" /> Volver
      </button>
      <h1 className="text-xl font-semibold text-neutral-900">Detalle de factura {id}</h1>
      <p className="text-sm text-neutral-500">(En construcción)</p>
    </div>
  )
}
