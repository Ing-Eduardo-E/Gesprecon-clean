/**
 * Página: Reporte INPANUT (Indicador de PAC No Utilizado)
 */
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { ArrowLeft } from 'lucide-react'
import { useEmpresa } from '@/modules/gestion-empresas'
import { Card, CardContent } from '@/components/ui/card'
import ReporteINPANUT from '../components/ReporteINPANUT'

export default function ReporteINPANUTPage() {
  const navigate = useNavigate()
  const { empresa: empresaActual } = useEmpresa()

  if (!empresaActual) {
    return (
      <div className="p-8">
        <Card className="border-pres-border bg-pres-bg-card">
          <CardContent className="p-8">
            <p className="text-center text-pres-text-muted">
              Seleccione una empresa para continuar
            </p>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="icon" onClick={() => navigate(-1)}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <h1 className="text-xl font-semibold text-pres-text">
          INPANUT — Indicador de PAC No Utilizado
        </h1>
      </div>

      <ReporteINPANUT />
    </div>
  )
}
