import React, { useState } from 'react';
import { useFestivosNacionales, useFestivosEmpresa, useCalendarioMes, useCreateFestivoEmpresa, useDeleteFestivoEmpresa } from '../hooks';
import { Calendar, Plus, Trash2, Info, ChevronLeft, ChevronRight, Calendar as CalendarIcon } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '../../../components/ui/card';
import { Button } from '../../../components/ui/button';
import { formatISODate } from '@/utils/dateUtils';
import { Input } from '../../../components/ui/input';
import { Label } from '../../../components/ui/label';
import {
  AlertDialog,
  AlertDialogTrigger,
  AlertDialogContent,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogFooter,
  AlertDialogCancel,
} from '../../../components/ui/alert-dialog';
import { Textarea } from '../../../components/ui/textarea';
import { Switch } from '../../../components/ui/switch';
import { toast } from 'sonner';
import { cn } from '../../../lib/utils';
import { configuracionColors } from '../styles/configuracion-classes';
import type { InfoFecha } from '../types/festivo.types';
import { logger } from '@/utils/logger'

/**
 * Página de configuración de días hábiles y festivos
 *
 * Permite:
 * - Ver festivos nacionales del año
 * - Agregar/eliminar festivos personalizados de la empresa
 * - Ver calendario mensual con indicadores de días hábiles
 * - Ver estadísticas de días hábiles del mes
 */
export function DiasHabilesPage() {
  const currentYear = new Date().getFullYear();
  const [selectedYear, setSelectedYear] = useState(currentYear);
  const [selectedMonth, setSelectedMonth] = useState(new Date().getMonth() + 1);

  // Queries
  const { data: festivosNacionales, isLoading: loadingNacionales } = useFestivosNacionales(selectedYear);
  const { data: festivosEmpresa, isLoading: loadingEmpresa } = useFestivosEmpresa();
  const { data: calendario, isLoading: loadingCalendario } = useCalendarioMes(selectedYear, selectedMonth);

  // Mutations
  const createFestivo = useCreateFestivoEmpresa();
  const deleteFestivo = useDeleteFestivoEmpresa();

  // Estado del formulario
  const [dialogOpen, setDialogOpen] = useState(false);
  const [formData, setFormData] = useState({
    fecha: '',
    nombre: '',
    descripcion: '',
    es_recurrente: false,
  });

  // Manejar cerrar el diálogo
  const handleDialogOpenChange = (open: boolean) => {
    setDialogOpen(open);
    if (!open) {
      // Limpiar formulario al cerrar
      setFormData({ fecha: '', nombre: '', descripcion: '', es_recurrente: false });
    }
  };

  const meses = [
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
  ];

  // Obtener festivos de empresa del año seleccionado
  const festivosEmpresaAnio = React.useMemo(() => {
    if (!festivosEmpresa) return [];
    return festivosEmpresa.filter((f) => {
      const fechaFestivo = new Date(f.fecha);
      return f.es_recurrente || fechaFestivo.getFullYear() === selectedYear;
    });
  }, [festivosEmpresa, selectedYear]);

  // Filtrar festivos del mes actual para el calendario
  const festivosDelMes = React.useMemo(() => {
    if (!calendario?.festivos_nacionales && !festivosEmpresaAnio) return [];

    const festivosMes: InfoFecha[] = [];

    // Agregar festivos del calendario (si tiene propiedad festivos)
    if (calendario?.calendario) {
      calendario.calendario.forEach((dia) => {
        if (dia.es_festivo && dia.nombre_festivo) {
          festivosMes.push(dia);
        }
      });
    }

    return festivosMes;
  }, [calendario, festivosEmpresaAnio]);

  // Manejar cambio de mes
  const handleMonthChange = (delta: number) => {
    let newMonth = selectedMonth + delta;
    let newYear = selectedYear;

    if (newMonth > 12) {
      newMonth = 1;
      newYear += 1;
    } else if (newMonth < 1) {
      newMonth = 12;
      newYear -= 1;
    }

    setSelectedMonth(newMonth);
    setSelectedYear(newYear);
  };

  // Manejar submit del formulario
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!formData.fecha || !formData.nombre) {
      toast.error('Por favor completa todos los campos requeridos');
      return;
    }

    try {
      // Convertir fecha de formato input (yyyy-mm-dd)
      await createFestivo.mutateAsync({
        fecha: formData.fecha,
        nombre: formData.nombre,
        descripcion: formData.descripcion || undefined,
        es_recurrente: formData.es_recurrente,
      });

      setDialogOpen(false);
      setFormData({ fecha: '', nombre: '', descripcion: '', es_recurrente: false });
    } catch (error) {
      logger.error('Error al crear festivo:', error);
    }
  };

  // Manejar eliminar festivo
  const handleDelete = async (id: number, nombre: string) => {
    if (confirm(`¿Estás seguro de eliminar el festivo "${nombre}"?`)) {
      try {
        await deleteFestivo.mutateAsync(id);
      } catch (error) {
        logger.error('Error al eliminar festivo:', error);
      }
    }
  };

  // Obtener clases para un día del calendario
  const getDiaClasses = (dia: InfoFecha) => {
    if (dia.es_festivo) {
      return 'bg-red-50 text-red-700 border-red-200';
    }
    if (dia.es_fin_de_semana) {
      return 'bg-gray-50 text-gray-500 border-gray-200';
    }
    return 'bg-white text-foreground border-gray-200 hover:bg-gray-50';
  };

  // Agrupar días por semana
  const semanas = React.useMemo(() => {
    if (!calendario?.calendario) return [];

    const semanasArray: InfoFecha[][] = [];
    const semanaActual: InfoFecha[] = [];
    let diaSemana = 0; // 0 = Lunes, 6 = Domingo

    // Ajustar el primer día del mes para que empiece en el día de la semana correcto
    const primerDia = new Date(selectedYear, selectedMonth - 1, 1);
    const diaSemanaInicio = (primerDia.getDay() + 6) % 7; // 0 = Lunes, 6 = Domingo

    // Agregar días vacíos antes del primer día del mes
    for (let i = 0; i < diaSemanaInicio; i++) {
      semanaActual.push({
        fecha: '',
        dia_semana: '',
        es_fin_de_semana: false,
        es_festivo: false,
        nombre_festivo: null,
        es_dia_habil: false,
      });
    }

    calendario.calendario.forEach((dia) => {
      semanaActual.push(dia);
      if (semanaActual.length === 7) {
        semanasArray.push([...semanaActual]);
        semanaActual.length = 0;
      }
    });

    // Agregar la última semana si tiene días
    if (semanaActual.length > 0) {
      // Rellenar hasta completar la semana
      while (semanaActual.length < 7) {
        semanaActual.push({
          fecha: '',
          dia_semana: '',
          es_fin_de_semana: false,
          es_festivo: false,
          nombre_festivo: null,
          es_dia_habil: false,
        });
      }
      semanasArray.push(semanaActual);
    }

    return semanasArray;
  }, [calendario, selectedYear, selectedMonth]);

  return (
    <div className="p-6 space-y-6">
      {/* Encabezado */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className={cn('h-10 w-10 rounded-xl flex items-center justify-center', configuracionColors.moduleIcon)}>
            <Calendar className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-foreground">Días Hábiles y Festivos</h1>
            <p className="text-sm text-muted-foreground">
              Gestiona los festivos de la empresa y consulta el calendario
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setSelectedYear(selectedYear - 1)}
          >
            <ChevronLeft className="h-4 w-4 mr-1" />
            Año anterior
          </Button>
          <span className="font-semibold min-w-[4rem] text-center">{selectedYear}</span>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setSelectedYear(selectedYear + 1)}
          >
            Año siguiente
            <ChevronRight className="h-4 w-4 ml-1" />
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Columna Izquierda: Festivos */}
        <div className="lg:col-span-1 space-y-6">
          {/* Festivos Nacionales */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <CalendarIcon className="h-5 w-5" />
                Festivos Nacionales
                <span className="text-sm font-normal text-muted-foreground">
                  ({festivosNacionales?.total || 0})
                </span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loadingNacionales ? (
                <p className="text-sm text-muted-foreground">Cargando...</p>
              ) : festivosNacionales?.festivos && festivosNacionales.festivos.length > 0 ? (
                <div className="space-y-2 max-h-[300px] overflow-y-auto">
                  {festivosNacionales.festivos.map((festivo) => (
                    <div
                      key={festivo.fecha}
                      className={cn(
                        'p-3 rounded-lg border',
                        festivo.es_ley_emiliani
                          ? 'bg-amber-50 border-amber-200'
                          : 'bg-blue-50 border-blue-200'
                      )}
                    >
                      <div className="flex justify-between items-start">
                        <div>
                          <p className="font-medium text-sm">{festivo.nombre}</p>
                          <p className="text-xs text-muted-foreground">
                            {formatISODate(festivo.fecha, {
                              weekday: 'long',
                              day: 'numeric',
                              month: 'long',
                            })}
                          </p>
                        </div>
                        {festivo.es_ley_emiliani && (
                          <span className="text-xs bg-amber-100 text-amber-800 px-2 py-1 rounded">
                            Ley Emiliani
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted-foreground">No hay festivos para este año</p>
              )}
            </CardContent>
          </Card>

          {/* Festivos de Empresa */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Plus className="h-5 w-5" />
                  Festivos de Empresa
                  <span className="text-sm font-normal text-muted-foreground">
                    ({festivosEmpresaAnio.length})
                  </span>
                </div>
                <AlertDialog open={dialogOpen} onOpenChange={handleDialogOpenChange}>
                  <AlertDialogTrigger asChild>
                    <Button size="sm" variant="outline">
                      <Plus className="h-4 w-4 mr-1" />
                      Agregar
                    </Button>
                  </AlertDialogTrigger>
                  <AlertDialogContent>
                    <AlertDialogHeader>
                      <AlertDialogTitle>Nuevo Festivo de Empresa</AlertDialogTitle>
                    </AlertDialogHeader>
                    <form onSubmit={handleSubmit} className="space-y-4">
                      <div className="space-y-2">
                        <Label htmlFor="fecha">Fecha *</Label>
                        <Input
                          id="fecha"
                          type="date"
                          value={formData.fecha}
                          onChange={(e) => setFormData({ ...formData, fecha: e.target.value })}
                          required
                        />
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="nombre">Nombre *</Label>
                        <Input
                          id="nombre"
                          value={formData.nombre}
                          onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                          placeholder="Ej: Aniversario de la empresa"
                          required
                        />
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="descripcion">Descripción</Label>
                        <Textarea
                          id="descripcion"
                          value={formData.descripcion}
                          onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })}
                          placeholder="Descripción opcional del festivo"
                          rows={2}
                        />
                      </div>
                      <div className="flex items-center justify-between">
                        <Label htmlFor="recurrente">Festivo recurrente anual</Label>
                        <Switch
                          id="recurrente"
                          checked={formData.es_recurrente}
                          onCheckedChange={(checked) => setFormData({ ...formData, es_recurrente: checked })}
                        />
                      </div>
                      <AlertDialogFooter>
                        <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>
                          Cancelar
                        </Button>
                        <Button type="submit" disabled={createFestivo.isPending}>
                          {createFestivo.isPending ? 'Guardando...' : 'Guardar'}
                        </Button>
                      </AlertDialogFooter>
                    </form>
                  </AlertDialogContent>
                </AlertDialog>
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loadingEmpresa ? (
                <p className="text-sm text-muted-foreground">Cargando...</p>
              ) : festivosEmpresaAnio.length > 0 ? (
                <div className="space-y-2 max-h-[200px] overflow-y-auto">
                  {festivosEmpresaAnio.map((festivo) => (
                    <div
                      key={festivo.id}
                      className="p-3 rounded-lg border bg-green-50 border-green-200 flex justify-between items-start"
                    >
                      <div className="flex-1">
                        <p className="font-medium text-sm">{festivo.nombre}</p>
                        <p className="text-xs text-muted-foreground">
                          {formatISODate(festivo.fecha, {
                            day: 'numeric',
                            month: 'long',
                          })}
                          {festivo.es_recurrente && ' (recurrente)'}
                        </p>
                        {festivo.descripcion && (
                          <p className="text-xs text-muted-foreground mt-1">{festivo.descripcion}</p>
                        )}
                      </div>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleDelete(festivo.id, festivo.nombre)}
                        disabled={deleteFestivo.isPending}
                      >
                        <Trash2 className="h-4 w-4 text-red-500" />
                      </Button>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted-foreground">
                  No hay festivos personalizados. Agrega uno para días especiales de tu empresa.
                </p>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Columna Derecha: Calendario */}
        <div className="lg:col-span-2 space-y-6">
          {/* Navegación de mes */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <Button variant="ghost" size="sm" onClick={() => handleMonthChange(-1)}>
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                <CardTitle className="text-xl">
                  {meses[selectedMonth - 1]} {selectedYear}
                </CardTitle>
                <Button variant="ghost" size="sm" onClick={() => handleMonthChange(1)}>
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {loadingCalendario ? (
                <p className="text-sm text-muted-foreground text-center py-8">Cargando calendario...</p>
              ) : calendario ? (
                <>
                  {/* Calendario */}
                  <div className="space-y-4">
                    {/* Encabezado de días */}
                    <div className="grid grid-cols-7 gap-1 text-center">
                      {['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'].map((dia) => (
                        <div key={dia} className="text-sm font-medium text-muted-foreground py-2">
                          {dia}
                        </div>
                      ))}
                    </div>

                    {/* Días */}
                    <div className="space-y-1">
                      {semanas.map((semana, idx) => (
                        <div key={idx} className="grid grid-cols-7 gap-1">
                          {semana.map((dia, diaIdx) => (
                            <div
                              key={diaIdx}
                              className={cn(
                                'p-2 text-center text-sm border rounded min-h-[3rem] flex flex-col items-center justify-center',
                                dia.fecha ? getDiaClasses(dia) : 'border-transparent'
                              )}
                              title={dia.nombre_festivo || undefined}
                            >
                              {dia.fecha ? (
                                <>
                                  <span className={cn(
                                    dia.es_dia_habil ? 'font-medium' : 'font-normal'
                                  )}>
                                    {new Date(dia.fecha).getDate()}
                                  </span>
                                  {dia.nombre_festivo && (
                                    <span className="text-[10px] leading-tight mt-0.5 line-clamp-2">
                                      {dia.nombre_festivo}
                                    </span>
                                  )}
                                </>
                              ) : null}
                            </div>
                          ))}
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Leyenda */}
                  <div className="flex flex-wrap gap-4 mt-6 pt-4 border-t text-xs text-muted-foreground">
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 rounded bg-white border border-gray-200"></div>
                      <span>Día hábil</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 rounded bg-gray-50 border border-gray-200"></div>
                      <span>Fin de semana</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 rounded bg-blue-50 border border-blue-200"></div>
                      <span>Festivo nacional (fijo)</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 rounded bg-amber-50 border border-amber-200"></div>
                      <span>Festivo nacional (Emiliani/Pascua)</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 rounded bg-green-50 border border-green-200"></div>
                      <span>Festivo de empresa</span>
                    </div>
                  </div>
                </>
              ) : null}
            </CardContent>
          </Card>

          {/* Estadísticas del mes */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <Info className="h-5 w-5" />
                Estadísticas del Mes
              </CardTitle>
            </CardHeader>
            <CardContent>
              {calendario ? (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="p-4 rounded-lg bg-muted">
                    <p className="text-xs text-muted-foreground">Días del mes</p>
                    <p className="text-2xl font-bold">{calendario.total_dias}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-green-50 border border-green-200">
                    <p className="text-xs text-muted-foreground">Días hábiles</p>
                    <p className="text-2xl font-bold text-green-700">{calendario.dias_habiles}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-red-50 border border-red-200">
                    <p className="text-xs text-muted-foreground">No hábiles</p>
                    <p className="text-2xl font-bold text-red-700">{calendario.dias_no_habiles}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-blue-50 border border-blue-200">
                    <p className="text-xs text-muted-foreground">Festivos mes</p>
                    <p className="text-2xl font-bold text-blue-700">
                      {festivosDelMes.length}
                    </p>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-muted-foreground">Cargando estadísticas...</p>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default DiasHabilesPage;
