import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import {
  Settings, Building2, Percent, Users, AlertTriangle,
  CheckCircle, Calendar, FileText, ChevronRight, UserCheck, CalendarDays, Stamp, Receipt
} from 'lucide-react';
import { configuracionColors } from '../styles/configuracion-classes';
import { useVigencia } from '@/modules/vigencias/hooks/useVigencia';
import { useDistribucionVigencia } from '../hooks/useCentrosCostos';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';

type CardStatus = 'complete' | 'incomplete' | 'info';

interface ConfigCardProps {
  title: string;
  description: string;
  icon: React.ElementType;
  status: CardStatus;
  statusText: string;
  onClick: () => void;
  children?: React.ReactNode;
}

function ConfigCard({ title, description, icon: Icon, status, statusText, onClick, children }: ConfigCardProps) {
  const statusClass: Record<CardStatus, string> = {
    complete: configuracionColors.estados.activo,
    incomplete: configuracionColors.estados.pendiente,
    info: configuracionColors.estados.info,
  };
  const StatusIcon = status === 'complete' ? CheckCircle : status === 'incomplete' ? AlertTriangle : null;
  return (
    <Card className={cn('cursor-pointer hover:shadow-md transition-shadow border-l-4', configuracionColors.acciones.entidad)} onClick={onClick}>
      <CardContent className='p-5'>
        <div className='flex items-start justify-between gap-3'>
          <div className='flex items-center gap-3'>
            <div className={cn('p-2 rounded-lg shrink-0', configuracionColors.entidad.bgIcon)}>
              <Icon className={cn('h-5 w-5', configuracionColors.entidad.icon)} />
            </div>
            <div>
              <h3 className='font-semibold text-foreground'>{title}</h3>
              <p className='text-xs text-muted-foreground mt-0.5'>{description}</p>
            </div>
          </div>
          <Badge className={cn('shrink-0 flex items-center', statusClass[status])}>
            {StatusIcon && <StatusIcon className='h-3 w-3 mr-1' />}
            {statusText}
          </Badge>
        </div>
        {children}
        <div className='mt-3 flex justify-end'>
          <ChevronRight className='h-4 w-4 text-muted-foreground' />
        </div>
      </CardContent>
    </Card>
  );
}

export function ConfiguracionPage() {
  const navigate = useNavigate();
  const { vigenciaActual } = useVigencia();
  const { user } = useAuth();
  const esEICE = user?.empresa?.tipo === 'EICE';

  const { data: distribucion } = useDistribucionVigencia(
    esEICE ? vigenciaActual?.id : null
  );
  const configuracionCompleta = !esEICE || (distribucion?.es_valido ?? false);

  return (
    <div className='p-6 space-y-6 bg-background min-h-screen'>
      {/* Encabezado */}
      <div>
        <h1 className='text-2xl font-bold text-foreground flex items-center gap-2'>
          <div className={cn('h-9 w-9 rounded-xl flex items-center justify-center', configuracionColors.moduleIcon)}>
            <Settings className='h-5 w-5 text-white' />
          </div>
          Configuración del Sistema
        </h1>
        <p className='text-muted-foreground'>
          Parámetros generales y configuración de la entidad
        </p>
      </div>

      {/* Alerta EICE sin configurar */}
      {esEICE && !configuracionCompleta && (
        <Alert variant='destructive'>
          <AlertTriangle className='h-4 w-4' />
          <AlertDescription>
            <strong>Configuración incompleta:</strong> Los porcentajes de centros de costo no suman 100%.{' '}
            <Button
              variant='link'
              className='p-0 h-auto'
              onClick={() => navigate('/dashboard/configuracion/centros-costos')}
            >
              Configurar ahora →
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {/* Resumen de la entidad */}
      <Card>
        <CardHeader>
          <CardTitle className='flex items-center gap-2'>
            <div className={cn('h-7 w-7 rounded-lg flex items-center justify-center', configuracionColors.entidad.bgIcon)}>
              <Building2 className={cn('h-4 w-4', configuracionColors.entidad.icon)} />
            </div>
            Información de la Entidad
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className='grid grid-cols-1 md:grid-cols-4 gap-4'>
            <div className='p-4 rounded-lg bg-muted'>
              <p className='text-xs text-muted-foreground'>Nombre</p>
              <p className='font-semibold truncate'>{user?.empresa?.nombre ?? '—'}</p>
            </div>
            <div className='p-4 rounded-lg bg-muted'>
              <p className='text-xs text-muted-foreground'>NIT</p>
              <p className='font-semibold'>{user?.empresa?.nit ?? '—'}</p>
            </div>
            <div className='p-4 rounded-lg bg-muted'>
              <p className='text-xs text-muted-foreground'>Tipo de Entidad</p>
              <div className='flex items-center gap-2 mt-1'>
                <p className='font-semibold'>{esEICE ? 'EICE' : 'Pública'}</p>
                <Badge variant={esEICE ? 'default' : 'secondary'}>
                  {esEICE ? '4 Centros de Costo' : '1 Centro de Costo'}
                </Badge>
              </div>
            </div>
            <div className='p-4 rounded-lg bg-muted'>
              <p className='text-xs text-muted-foreground'>Vigencia Activa</p>
              <p className='font-semibold'>{vigenciaActual?.anio ?? '—'}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Grilla de módulos de configuración */}
      <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4'>
        {/* Información de la Entidad — visible para todos */}
        <ConfigCard
          title='Información de la Entidad'
          description='Datos generales, NIT y tipo de entidad'
          icon={Building2}
          status='info'
          statusText='Ver detalles'
          onClick={() => navigate('/dashboard/configuracion/entidad')}
        />

        {/* Responsables — visible para todos */}
        <ConfigCard
          title='Responsables del Sistema'
          description='Ordenadores, contadores, tesoreros y jefes de presupuesto'
          icon={UserCheck}
          status='info'
          statusText='Administrar'
          onClick={() => navigate('/dashboard/configuracion/responsables')}
        />

        {/* Centros de Costos — solo EICE */}
        {esEICE && (
          <ConfigCard
            title='Centros de Costos'
            description='Distribución de porcentajes por servicio público'
            icon={Percent}
            status={configuracionCompleta ? 'complete' : 'incomplete'}
            statusText={configuracionCompleta ? 'Configurado' : 'Pendiente'}
            onClick={() => navigate('/dashboard/configuracion/centros-costos')}
          >
            {distribucion?.distribucion.length ? (
              <div className='mt-3 space-y-1 text-sm'>
                {distribucion.distribucion.map((d) => (
                  <div key={d.codigo} className='flex justify-between text-muted-foreground'>
                    <span>{d.nombre}</span>
                    <span className='font-medium text-foreground'>{d.porcentaje}%</span>
                  </div>
                ))}
                <div className='flex justify-between pt-2 border-t font-medium'>
                  <span>Total</span>
                  <span className={distribucion.es_valido ? 'text-green-600' : 'text-red-600'}>
                    {distribucion.total_porcentaje}%
                  </span>
                </div>
              </div>
            ) : null}
          </ConfigCard>
        )}

        {/* Usuarios y Roles */}
        <ConfigCard
          title='Usuarios y Roles'
          description='Administración de accesos del sistema'
          icon={Users}
          status='complete'
          statusText='Activo'
          onClick={() => navigate('/dashboard/usuarios')}
        />

        {/* Vigencias Fiscales */}
        <ConfigCard
          title='Vigencias Fiscales'
          description='Gestión de periodos presupuestales'
          icon={Calendar}
          status='complete'
          statusText='Activo'
          onClick={() => navigate('/dashboard/presupuestal')}
        />

        {/* Reportes SSPD — solo EICE */}
        {esEICE && (
          <ConfigCard
            title='Reportes SSPD'
            description='Configuración para Superintendencia de Servicios Públicos'
            icon={FileText}
            status='info'
            statusText='Disponible'
            onClick={() => navigate('/dashboard/contabilidad')}
          />
        )}

        {/* Días Hábiles — visible para todos */}
        <ConfigCard
          title='Días Hábiles y Festivos'
          description='Gestiona festivos de empresa y consulta el calendario'
          icon={CalendarDays}
          status='info'
          statusText='Configurar'
          onClick={() => navigate('/dashboard/configuracion/dias-habiles')}
        />

        {/* Estampillas Fiscales — visible para todos */}
        <ConfigCard
          title='Estampillas Fiscales'
          description='Configura las estampillas y tasas aplicables en pagos y contratos'
          icon={Stamp}
          status='info'
          statusText='Administrar'
          onClick={() => navigate('/dashboard/configuracion/estampillas')}
        />

        {/* Retenciones Tributarias — visible para todos */}
        <ConfigCard
          title='Retenciones Tributarias'
          description='Retención en la fuente, ReteICA, ReteIVA y otras retenciones por entidad'
          icon={Receipt}
          status='info'
          statusText='Administrar'
          onClick={() => navigate('/dashboard/configuracion/retenciones')}
        />
      </div>
    </div>
  );
}

export default ConfiguracionPage;
