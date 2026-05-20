import React, { useState, useEffect } from 'react';
import api from '@/services/api';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Download, Loader2 } from 'lucide-react';
import type { Empleado, EmpleadoListItem, HistoricoSalario, HistoricoCargo } from '../types/empleado.types';
import { empleadoService } from '../services/empleadoService';

interface NominaEmpleadoListItem {
  id: number;
  periodo_codigo?: string;
  periodo?: string;
  tipo_periodo?: string;
  tipo?: string;
  total_devengados?: string;
  total_deducciones?: string;
  neto_pagar?: string;
  estado?: string;
}

// Componente de detalle del empleado
interface EmpleadoDetailViewProps {
  empleado: EmpleadoListItem;
  onBack: () => void;
}

// Tipo extendido que incluye el beneficiario anidado que retorna el endpoint de detalle
interface EmpleadoDetalle extends Empleado {
  beneficiario?: {
    email?: string;
    telefono?: string;
    celular?: string;
    direccion?: string;
    ciudad?: string;
    departamento?: string;
  };
}

const EmpleadoDetailView: React.FC<EmpleadoDetailViewProps> = ({ empleado, onBack }) => {
  const [historicoSalarios, setHistoricoSalarios] = useState<HistoricoSalario[]>([]);
  const [historicoCargos, setHistoricoCargos] = useState<HistoricoCargo[]>([]);
  const [nominas, setNominas] = useState<NominaEmpleadoListItem[]>([]);
  const [loadingHistorial, setLoadingHistorial] = useState(false);
  const [loadingNominas, setLoadingNominas] = useState(false);
  // Datos completos del empleado (incluye beneficiario con email, teléfono, etc.)
  const [detalle, setDetalle] = useState<EmpleadoDetalle | null>(null);

  // Cargar datos completos del empleado al abrir el detalle
  useEffect(() => {
    const cargarDetalle = async () => {
      try {
        const data = await empleadoService.obtener(empleado.id);
        setDetalle(data as EmpleadoDetalle);
      } catch { /* usar datos básicos del listado como fallback */ }
    };
    cargarDetalle();
  }, [empleado.id]);

  // Cargar históricos cuando se abre el detalle
  useEffect(() => {
    const cargar = async () => {
      setLoadingHistorial(true);
      try {
        const [sal, car] = await Promise.allSettled([
          empleadoService.obtenerHistoricoSalarios(empleado.id),
          empleadoService.obtenerHistoricoCargos(empleado.id),
        ]);
        if (sal.status === 'fulfilled') setHistoricoSalarios(sal.value);
        if (car.status === 'fulfilled') setHistoricoCargos(car.value);
      } catch { /* silencioso */ }
      finally { setLoadingHistorial(false); }
    };
    cargar();
  }, [empleado.id]);

  // Cargar nóminas del empleado
  useEffect(() => {
    const cargar = async () => {
      setLoadingNominas(true);
      try {
        const resp = await api.get(`/nomina/nominas-empleados/?empleado=${empleado.id}`);
        const data = resp.data;
        setNominas(Array.isArray(data) ? data : (data.results ?? []));
      } catch { /* silencioso */ }
      finally { setLoadingNominas(false); }
    };
    cargar();
  }, [empleado.id]);

  const fmt = (n: number) => new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(n);

  return (
    <div className="space-y-6">
      {/* Header con botón de regreso */}
      <div className="flex justify-between items-center">
        <div>
          <Button variant="ghost" onClick={onBack} className="mb-2">
            ← Volver a la lista
          </Button>
          <h1 className="text-3xl font-bold text-blue-600 dark:text-blue-400">
            {empleado.nombre_completo}
          </h1>
          <p className="text-gray-600 mt-1">{empleado.cargo}</p>
        </div>
        <Badge className={empleado.estado === 'ACTIVO' ? 'bg-green-100 text-green-800' : ''}>
          {empleado.estado}
        </Badge>
      </div>

      {/* Tabs de información */}
      <Tabs defaultValue="general" className="w-full">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="general">Información General</TabsTrigger>
          <TabsTrigger value="historial-salario">Historial Salarial</TabsTrigger>
          <TabsTrigger value="historial-cargo">Historial de Cargos</TabsTrigger>
          <TabsTrigger value="nominas">Nóminas</TabsTrigger>
          <TabsTrigger value="documentos">Documentos</TabsTrigger>
        </TabsList>

        <TabsContent value="general" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card>
              <CardHeader><CardTitle>Datos Personales</CardTitle></CardHeader>
              <CardContent className="space-y-2">
                <div><label className="text-sm font-medium text-gray-600">Documento</label>
                  <p className="text-base">{empleado.tipo_identificacion} {empleado.numero_identificacion}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Email</label>
                  <p className="text-base">{detalle?.beneficiario?.email || empleado.email || '—'}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Teléfono</label>
                  <p className="text-base">{detalle?.beneficiario?.telefono || detalle?.beneficiario?.celular || empleado.telefono || '—'}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Dirección</label>
                  <p className="text-base">{detalle?.beneficiario?.direccion || '—'}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Ciudad</label>
                  <p className="text-base">{detalle?.beneficiario?.ciudad || '—'}</p></div>
                <div><label className="text-sm font-medium text-gray-600">EPS</label>
                  <p className="text-base">{empleado.eps_nombre || '—'}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Fondo Pens.</label>
                  <p className="text-base">{empleado.fondo_pension_nombre || '—'}</p></div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle>Información Laboral</CardTitle></CardHeader>
              <CardContent className="space-y-2">
                <div><label className="text-sm font-medium text-gray-600">Código</label>
                  <p className="text-base">{empleado.codigo || '—'}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Fecha Ingreso</label>
                  <p className="text-base">{empleado.fecha_ingreso}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Tipo Contrato</label>
                  <p className="text-base">{empleado.tipo_contrato || '—'}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Área</label>
                  <p className="text-base">{empleado.area || empleado.dependencia || '—'}</p></div>
                <div><label className="text-sm font-medium text-gray-600">Salario Base</label>
                  <p className="text-base font-bold">{fmt(empleado.salario_base)}</p></div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Historial Salarial */}
        <TabsContent value="historial-salario">
          <Card>
            <CardHeader><CardTitle>Historial de Salarios</CardTitle></CardHeader>
            <CardContent>
              {loadingHistorial ? (
                <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-blue-500" /></div>
              ) : historicoSalarios.length === 0 ? (
                <p className="text-gray-500 text-sm py-4 text-center">Sin registros de cambios salariales.</p>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Salario Anterior</TableHead>
                      <TableHead>Salario Nuevo</TableHead>
                      <TableHead>Diferencia</TableHead>
                      <TableHead>% Cambio</TableHead>
                      <TableHead>Fecha Efectiva</TableHead>
                      <TableHead>Motivo</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {historicoSalarios.map((h) => (
                      <TableRow key={h.id}>
                        <TableCell>{fmt(h.salario_anterior)}</TableCell>
                        <TableCell className="font-bold">{fmt(h.salario_nuevo)}</TableCell>
                        <TableCell className={h.diferencia >= 0 ? 'text-green-600' : 'text-red-600'}>
                          {h.diferencia >= 0 ? '+' : ''}{fmt(h.diferencia)}
                        </TableCell>
                        <TableCell>{Number(h.porcentaje_cambio).toFixed(1)}%</TableCell>
                        <TableCell>{h.fecha_cambio}</TableCell>
                        <TableCell className="max-w-xs truncate">{h.motivo || '—'}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Historial de Cargos */}
        <TabsContent value="historial-cargo">
          <Card>
            <CardHeader><CardTitle>Historial de Cargos</CardTitle></CardHeader>
            <CardContent>
              {loadingHistorial ? (
                <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-blue-500" /></div>
              ) : historicoCargos.length === 0 ? (
                <p className="text-gray-500 text-sm py-4 text-center">Sin registros de cambios de cargo.</p>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Cargo Anterior</TableHead>
                      <TableHead>Cargo Nuevo</TableHead>
                      <TableHead>Fecha Efectiva</TableHead>
                      <TableHead>Motivo</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {historicoCargos.map((h) => (
                      <TableRow key={h.id}>
                        <TableCell>{h.cargo_anterior}</TableCell>
                        <TableCell className="font-bold">{h.cargo_nuevo}</TableCell>
                        <TableCell>{h.fecha_cambio}</TableCell>
                        <TableCell className="max-w-xs truncate">{h.motivo || '—'}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Nóminas */}
        <TabsContent value="nominas">
          <Card>
            <CardHeader><CardTitle>Nóminas Liquidadas</CardTitle></CardHeader>
            <CardContent>
              {loadingNominas ? (
                <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-blue-500" /></div>
              ) : nominas.length === 0 ? (
                <p className="text-gray-500 text-sm py-4 text-center">Este empleado no tiene nóminas liquidadas.</p>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Período</TableHead>
                      <TableHead>Tipo</TableHead>
                      <TableHead>Total Devengado</TableHead>
                      <TableHead>Total Deducciones</TableHead>
                      <TableHead>Neto a Pagar</TableHead>
                      <TableHead>Estado</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {nominas.map((n) => (
                      <TableRow key={n.id}>
                        <TableCell className="font-mono text-xs">
                          {n.periodo_codigo ?? n.periodo ?? '—'}
                        </TableCell>
                        <TableCell>{n.tipo_periodo ?? n.tipo ?? '—'}</TableCell>
                        <TableCell className="text-blue-600">{fmt(parseFloat(n.total_devengados ?? '0'))}</TableCell>
                        <TableCell className="text-red-600">{fmt(parseFloat(n.total_deducciones ?? '0'))}</TableCell>
                        <TableCell className="font-bold">{fmt(parseFloat(n.neto_pagar ?? '0'))}</TableCell>
                        <TableCell>
                          <Badge variant="outline" className={
                            n.estado === 'aprobada' ? 'bg-green-100 text-green-700 border-green-300' :
                            n.estado === 'cerrada' ? 'bg-gray-100 text-gray-600' :
                            'bg-yellow-100 text-yellow-700'
                          }>{n.estado}</Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Documentos */}
        <TabsContent value="documentos">
          <Card>
            <CardHeader><CardTitle>Documentos del Empleado</CardTitle></CardHeader>
            <CardContent>
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <div className="w-12 h-12 rounded-full bg-gray-100 flex items-center justify-center mb-3">
                  <Download className="h-6 w-6 text-gray-400" />
                </div>
                <p className="text-sm font-medium text-gray-700">Gestión documental no configurada</p>
                <p className="text-xs text-gray-500 mt-1 max-w-xs">
                  La carga y visualización de documentos del empleado estará disponible en una próxima actualización.
                </p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};


export { EmpleadoDetailView };
