import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Settings, RefreshCw, Info, Calendar } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import api from '@/services/api';
import { ConfiguracionTab } from './ConfiguracionTab';
import { ParametrosLegalesTab } from './ParametrosLegalesTab';

// ---------------------------------------------------------------------------
// Main Component: ConfiguracionNominaPage
// ---------------------------------------------------------------------------

export function ConfiguracionNominaPage() {
  const [activeTab, setActiveTab] = useState('configuracion');

  const { refetch: refetchAll } = useQuery({
    queryKey: ['nomina', 'configuracion'],
    queryFn: async () => {
      const res = await api.get('/nomina/configuracion/');
      return res.data;
    },
    enabled: false, // solo se llama via refetch
  });

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-blue-900 dark:text-cyan-200 flex items-center gap-2">
            <Settings className="w-7 h-7 text-nomin-accent-copper dark:text-nomin-accent-copper" />
            Configuración de Nómina
          </h1>
          <p className="text-sm text-nomin-accent-copper dark:text-cyan-500 mt-1">
            Parámetros generales y valores legales para la liquidación de nómina
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refetchAll()}
          className="border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/60 text-nomin-accent-copper dark:text-nomin-accent-copper hover:bg-nomin-accent-copper/10 dark:hover:bg-cyan-900/30"
        >
          <RefreshCw className="w-4 h-4 mr-1" />
          Actualizar
        </Button>
      </div>

      {/* Nota informativa */}
      <div className="flex items-start gap-2 p-3 bg-nomin-accent-copper/10 dark:bg-nomin-accent-copper/10/30 border border-nomin-accent-copper/30 dark:border-nomin-accent-copper/40/40 rounded-lg text-sm text-nomin-accent-copper dark:text-nomin-accent-copper">
        <Info className="w-4 h-4 mt-0.5 flex-shrink-0 text-nomin-accent-copper dark:text-nomin-accent-copper" />
        <span>
          Los parámetros legales (SMMLV, aportes de ley) son gestionados por el administrador del
          sistema y corresponden a los valores oficiales del Ministerio de Trabajo para cada vigencia.
        </span>
      </div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="bg-nomin-accent-copper/10 dark:bg-nomin-accent-copper/10/40 border border-nomin-accent-copper/20 dark:border-nomin-accent-copper/30/40">
          <TabsTrigger
            value="configuracion"
            className="text-nomin-accent-copper dark:text-nomin-accent-copper data-[state=active]:bg-nomin-accent-copper dark:data-[state=active]:bg-cyan-700 data-[state=active]:text-white"
          >
            <Settings className="w-4 h-4 mr-1.5" />
            Configuración
          </TabsTrigger>
          <TabsTrigger
            value="parametros"
            className="text-nomin-accent-copper dark:text-nomin-accent-copper data-[state=active]:bg-nomin-accent-copper dark:data-[state=active]:bg-cyan-700 data-[state=active]:text-white"
          >
            <Calendar className="w-4 h-4 mr-1.5" />
            Parámetros Legales
          </TabsTrigger>
        </TabsList>

        <TabsContent value="configuracion" className="mt-4">
          <ConfiguracionTab />
        </TabsContent>

        <TabsContent value="parametros" className="mt-4">
          <ParametrosLegalesTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default ConfiguracionNominaPage;

