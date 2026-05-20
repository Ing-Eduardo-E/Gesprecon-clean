import React, { useState } from 'react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Clock, Filter, Users, Calendar } from 'lucide-react';
import NovedadList from '../components/NovedadList';
import { useNominaPeriodos } from '../hooks/useNominaPeriodos';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Label } from '@/components/ui/label';

const NovedadManagementPage: React.FC = () => {
  const { periodos, loading: loadingPeriodos } = useNominaPeriodos();
  const [selectedPeriodo, setSelectedPeriodo] = useState<number | undefined>(undefined);

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-nomina-text flex items-center gap-3">
            <Clock className="h-8 w-8 text-indigo-600" />
            Gestión de Novedades
          </h1>
          <p className="text-nomina-text-muted mt-1">
            Administre las horas extras, recargos y licencias que afectan la nómina.
          </p>
        </div>
      </div>

      <Card className="border-none shadow-sm bg-slate-50/50">
        <CardContent className="pt-6">
          <div className="flex flex-col md:flex-row gap-4 items-end">
            <div className="space-y-2 flex-1 max-w-sm">
              <Label className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-indigo-600" />
                Filtrar por Periodo de Nómina
              </Label>
              <Select
                onValueChange={(val) => setSelectedPeriodo(Number(val))}
                value={selectedPeriodo ? String(selectedPeriodo) : undefined}
                disabled={loadingPeriodos}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccione un periodo..." />
                </SelectTrigger>
                <SelectContent>
                  {periodos.map(p => (
                    <SelectItem key={p.id} value={String(p.id)}>
                      {p.mes}/{p.anio} - {p.estado}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            {selectedPeriodo && (
              <Badge variant="outline" className="h-10 px-4 py-2 border-indigo-200 bg-indigo-50 text-indigo-700">
                Periodo Seleccionado: {periodos.find(p => p.id === selectedPeriodo)?.mes}/{periodos.find(p => p.id === selectedPeriodo)?.anio}
              </Badge>
            )}
          </div>
        </CardContent>
      </Card>

      <Tabs defaultValue="todos" className="w-full">
        <TabsList className="bg-slate-100 p-1 mb-4">
          <TabsTrigger value="todos" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
            <Filter className="h-4 w-4 mr-2" />
            Todas las Novedades
          </TabsTrigger>
          <TabsTrigger value="empleado" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
            <Users className="h-4 w-4 mr-2" />
            Por Empleado
          </TabsTrigger>
        </TabsList>

        <TabsContent value="todos">
          <NovedadList periodoId={selectedPeriodo} />
        </TabsContent>

        <TabsContent value="empleado">
          <Card className="border-none shadow-sm">
            <CardHeader>
              <CardTitle>Búsqueda por Empleado</CardTitle>
              <CardDescription>Visualice y gestione novedades de un colaborador específico.</CardDescription>
            </CardHeader>
            <CardContent>
              {/* Aquí se podría integrar un buscador de empleados */}
              <p className="text-sm text-nomina-text-muted italic mb-4">Seleccione un periodo y use el buscador interno de la lista para filtrar por empleado.</p>
              <NovedadList periodoId={selectedPeriodo} />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default NovedadManagementPage;