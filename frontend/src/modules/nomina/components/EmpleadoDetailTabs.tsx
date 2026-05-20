import React from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { TabsContent } from '@/components/ui/tabs'
import { Button } from '@/components/ui/button'
import { Plus, Phone, GraduationCap, Mail, MapPin, Briefcase } from 'lucide-react'
import type { Empleado, Novedad, Contrato } from '../types'
import { formatISODate } from '@/utils/dateUtils'

export const formatearMoneda = (valor: number) =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(valor)

export const formatearFecha = (fecha: string) =>
  formatISODate(fecha, { year: 'numeric', month: 'long', day: 'numeric' })

export function InformacionPersonalTab({ empleado }: { empleado: Empleado }) {
  return (
        <TabsContent value="informacion" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <User className="h-5 w-5" />
                  Datos Personales
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className="text-sm font-medium">Identificación</Label>
                    <p className="text-sm">{empleado.identificacion}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Fecha Nacimiento</Label>
                    <p className="text-sm">{formatearFecha(empleado.fecha_nacimiento)}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Lugar Nacimiento</Label>
                    <p className="text-sm">{empleado.lugar_nacimiento}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Género</Label>
                    <p className="text-sm">{empleado.genero}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Estado Civil</Label>
                    <p className="text-sm">{empleado.estado_civil}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Tipo Sangre</Label>
                    <p className="text-sm">{empleado.tipo_sangre}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <GraduationCap className="h-5 w-5" />
                  Educación y Contacto
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className="text-sm font-medium">Nivel Educación</Label>
                    <p className="text-sm">{empleado.nivel_educacion}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Profesión</Label>
                    <p className="text-sm">{empleado.profesion}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Email</Label>
                    <p className="text-sm flex items-center gap-1">
                      <Mail className="h-3 w-3" />
                      {empleado.email}
                    </p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Teléfono</Label>
                    <p className="text-sm flex items-center gap-1">
                      <Phone className="h-3 w-3" />
                      {empleado.telefono}
                    </p>
                  </div>
                  <div className="col-span-2">
                    <Label className="text-sm font-medium">Dirección</Label>
                    <p className="text-sm flex items-center gap-1">
                      <MapPin className="h-3 w-3" />
                      {empleado.direccion}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
        
  )
}

export function InformacionLaboralTab({ empleado, contratos }: { empleado: Empleado; contratos: Contrato[] }) {
  return (
        <TabsContent value="laboral" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Briefcase className="h-5 w-5" />
                  Información Laboral
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className="text-sm font-medium">Fecha Ingreso</Label>
                    <p className="text-sm">{formatearFecha(empleado.fecha_ingreso)}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Tipo Contrato</Label>
                    <p className="text-sm">{empleado.tipo_contrato}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Cargo</Label>
                    <p className="text-sm">{empleado.cargo}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Departamento</Label>
                    <p className="text-sm">{empleado.departamento}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Ciudad</Label>
                    <p className="text-sm">{empleado.ciudad}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Estado</Label>
                    <Badge className={getColorEstado(empleado.estado)}>
                      {empleado.estado}
                    </Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
            
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <DollarSign className="h-5 w-5" />
                  Información Salarial y Bancaria
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className="text-sm font-medium">Salario Básico</Label>
                    <p className="text-sm font-semibold">{formatearMoneda(empleado.salario_base ?? empleado.salario)}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Beneficios Laborales</Label>
                    <div className="flex flex-col gap-1 mt-1">
                      <span className={`text-xs font-medium px-2 py-0.5 rounded w-fit ${empleado.subsidio_transporte ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                        {empleado.subsidio_transporte ? '✓' : '✗'} Auxilio Transporte
                      </span>
                      <span className={`text-xs font-medium px-2 py-0.5 rounded w-fit ${empleado.auxilio_conectividad ? 'bg-nomin-accent-copper/10 text-nomina-text' : 'bg-gray-100 text-gray-500'}`}>
                        {empleado.auxilio_conectividad ? '✓' : '✗'} Conectividad Digital
                      </span>
                      <span className={`text-xs font-medium px-2 py-0.5 rounded w-fit ${empleado.subsidio_alimentacion ? 'bg-orange-100 text-orange-700' : 'bg-gray-100 text-gray-500'}`}>
                        {empleado.subsidio_alimentacion ? '✓' : '✗'} Subsidio Alimentación
                      </span>
                    </div>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Banco</Label>
                    <p className="text-sm">{empleado.banco}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Tipo Cuenta</Label>
                    <p className="text-sm">{empleado.tipo_cuenta}</p>
                  </div>
                  <div className="col-span-2">
                    <Label className="text-sm font-medium">Número Cuenta</Label>
                    <p className="text-sm">{empleado.numero_cuenta}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            
            <Card>
              <CardHeader>
                <CardTitle>Seguridad Social</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className="text-sm font-medium">EPS</Label>
                    <p className="text-sm">{empleado.eps}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Fondo de Pensiones</Label>
                    <p className="text-sm">{empleado.fondo_pension}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Fondo de Cesantías</Label>
                    <p className="text-sm">{empleado.fondo_cesantias}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Caja de Compensación</Label>
                    <p className="text-sm">{empleado.caja_compensacion}</p>
                  </div>
                  <div className="col-span-2">
                    <Label className="text-sm font-medium">ARL</Label>
                    <p className="text-sm">{empleado.arl}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
        
  )
}

export function NovedadesTab({ novedades, tiposNovedad, onAddNovedad }: {
  novedades: Novedad[];
  tiposNovedad: { value: string; label: string }[];
  onAddNovedad: () => void;
}) {
  return (
        <TabsContent value="novedades" className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex justify-between items-center">
                <div>
                  <CardTitle>Historial de Novedades</CardTitle>
                  <CardDescription>
                    Registro de todas las novedades del empleado
                  </CardDescription>
                </div>
                <Button
                  onClick={() => onAddNovedad()}
                  className="bg-nomin-accent-copper hover:bg-nomin-accent-copper text-white"
                >
                  <Plus className="h-4 w-4 mr-2" />
                  Agregar Novedad
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {novedades.length === 0 ? (
                <Alert className="bg-yellow-50 border-yellow-200">
                  <AlertDescription>
                    No hay novedades registradas para este empleado.
                  </AlertDescription>
                </Alert>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Tipo</TableHead>
                      <TableHead>Descripción</TableHead>
                      <TableHead>Fecha Inicio</TableHead>
                      <TableHead>Fecha Fin</TableHead>
                      <TableHead>Valor</TableHead>
                      <TableHead>Estado</TableHead>
                      <TableHead>Fecha Registro</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {novedades.map((novedad) => (
                      <TableRow key={novedad.id}>
                        <TableCell>
                          <Badge variant="outline">
                            {tiposNovedad.find(t => t.value === novedad.tipo)?.label}
                          </Badge>
                        </TableCell>
                        <TableCell>{novedad.descripcion}</TableCell>
                        <TableCell>{formatearFecha(novedad.fecha_inicio)}</TableCell>
                        <TableCell>
                          {novedad.fecha_fin ? formatearFecha(novedad.fecha_fin) : '-'}
                        </TableCell>
                        <TableCell>
                          {novedad.valor ? formatearMoneda(novedad.valor) : '-'}
                        </TableCell>
                        <TableCell>
                          <Badge className={getColorEstado(novedad.estado)}>
                            {novedad.estado}
                          </Badge>
                        </TableCell>
                        <TableCell>{formatearFecha(novedad.fecha_registro)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>
        
  )
}

export function ContratosTab({ contratos, tiposContrato }: {
  contratos: Contrato[];
  tiposContrato: { value: string; label: string }[];
}) {
  return (
        <TabsContent value="contratos" className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex justify-between items-center">
                <div>
                  <CardTitle>Historial de Contratos</CardTitle>
                  <CardDescription>
                    Registro de todos los contratos del empleado
                  </CardDescription>
                </div>
                <Button
                  className="bg-nomin-accent-copper hover:bg-nomin-accent-copper text-white"
                >
                  <Plus className="h-4 w-4 mr-2" />
                  Nuevo Contrato
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {contratos.length === 0 ? (
                <Alert className="bg-yellow-50 border-yellow-200">
                  <AlertDescription>
                    No hay contratos registrados para este empleado.
                  </AlertDescription>
                </Alert>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Tipo</TableHead>
                      <TableHead>Fecha Inicio</TableHead>
                      <TableHead>Fecha Fin</TableHead>
                      <TableHead>Cargo</TableHead>
                      <TableHead>Salario</TableHead>
                      <TableHead>Jornada</TableHead>
                      <TableHead>Estado</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {contratos.map((contrato) => (
                      <TableRow key={contrato.id}>
                        <TableCell>
                          <Badge variant="outline">
                            {tiposContrato.find(t => t.value === contrato.tipo)?.label}
                          </Badge>
                        </TableCell>
                        <TableCell>{formatearFecha(contrato.fecha_inicio)}</TableCell>
                        <TableCell>
                          {contrato.fecha_fin ? formatearFecha(contrato.fecha_fin) : 'Indefinido'}
                        </TableCell>
                        <TableCell>{contrato.cargo}</TableCell>
                        <TableCell>{formatearMoneda(contrato.salario)}</TableCell>
                        <TableCell>{contrato.jornada}</TableCell>
                        <TableCell>
                          <Badge className={getColorEstado(contrato.estado)}>
                            {contrato.estado}
                          </Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>
  )
}
