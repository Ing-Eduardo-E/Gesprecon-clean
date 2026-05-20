import { useVigencia } from '@/modules/vigencias/hooks/useVigencia';
import { DistribucionPorcentajesForm } from '../components/DistribucionPorcentajesForm';
import { Percent, Info } from 'lucide-react';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { cn } from '@/lib/utils';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { configuracionColors } from '../styles/configuracion-classes';

export function CentrosCostosPage() {
  const { vigenciaActual, vigencias } = useVigencia();
  const { user } = useAuth();
  const tipoEmpresa = (user?.empresa as { tipo?: string } | undefined)?.tipo;
  const esEICE = tipoEmpresa === 'EICE';

  const vigenciaAnterior = vigencias.find(
    (v) => vigenciaActual && v.anio === vigenciaActual.anio - 1
  );

  return (
    <div className='p-6 space-y-6'>
      <div className='flex items-center gap-3'>
        <div className={cn('h-10 w-10 rounded-xl flex items-center justify-center', configuracionColors.moduleIcon)}>
          <Percent className='h-5 w-5 text-white' />
        </div>
        <div>
          <h1 className='text-xl font-bold text-foreground'>Centros de Costos</h1>
          <p className='text-sm text-muted-foreground'>
            Configura la distribucion de porcentajes entre los servicios publicos.
          </p>
        </div>
      </div>

      {!esEICE && (
        <Alert>
          <Info className='h-4 w-4' />
          <AlertDescription>
            Esta configuracion solo aplica para <strong>Empresas Industriales y Comerciales del Estado (EICE)</strong>.
            Tu empresa es de tipo Entidad Publica y usa solo el centro <strong>ADMINISTRATIVO</strong>.
          </AlertDescription>
        </Alert>
      )}

      {esEICE && vigenciaActual && (
        <DistribucionPorcentajesForm
          vigenciaId={vigenciaActual.id}
          vigenciaAnio={vigenciaActual.anio}
          vigenciaAnteriorId={vigenciaAnterior?.id}
        />
      )}

      {esEICE && !vigenciaActual && (
        <Alert variant='destructive'>
          <AlertDescription>
            No hay vigencia fiscal activa. Por favor, crea o activa una vigencia fiscal para configurar
            los centros de costo.
          </AlertDescription>
        </Alert>
      )}
    </div>
  );
}

export default CentrosCostosPage;
