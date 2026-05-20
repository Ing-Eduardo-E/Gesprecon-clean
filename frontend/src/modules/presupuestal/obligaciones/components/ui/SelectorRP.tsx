/**
 * Componente para selección de RP disponibles
 * Extraído de FormularioCrearDesdeRP.tsx para cumplir regla 400 líneas
 */
import { useState } from 'react';
import { Search, FileText, CheckCircle } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import type { RPDisponible } from '../../../services/obligacionesService';

interface SelectorRPProps {
  rpsDisponibles: RPDisponible[];
  rpSeleccionado: RPDisponible | null;
  cargandoRPs: boolean;
  onSeleccionarRP: (rp: RPDisponible) => void;
}

export default function SelectorRP({
  rpsDisponibles,
  rpSeleccionado,
  cargandoRPs,
  onSeleccionarRP
}: SelectorRPProps) {
  const [buscarRP, setBuscarRP] = useState('');

  // Filtrar RPs según búsqueda
  const rpsFiltrados = rpsDisponibles.filter(rp =>
    rp.numero_rp.toLowerCase().includes(buscarRP.toLowerCase()) ||
    rp.beneficiario_nombre.toLowerCase().includes(buscarRP.toLowerCase()) ||
    rp.numero_contrato.toLowerCase().includes(buscarRP.toLowerCase())
  );

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2">
          <Search className="h-5 w-5 text-blue-600" />
          Seleccionar Registro Presupuestal
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Buscador */}
        <div className="relative">
          <Input
            placeholder="Buscar RP por número, beneficiario o contrato..."
            value={buscarRP}
            onChange={(e) => setBuscarRP(e.target.value)}
            className="pl-10"
          />
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-400 dark:text-gray-500" />
        </div>

        {/* Lista de RPs */}
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {cargandoRPs ? (
            <div className="flex items-center justify-center py-8">
              <div className="text-pres-text-muted">Cargando RPs disponibles...</div>
            </div>
          ) : rpsFiltrados.length === 0 ? (
            <div className="text-center py-8">
              <FileText className="h-8 w-8 text-gray-300 dark:text-gray-600 mx-auto mb-2" />
              <p className="text-pres-text-muted text-sm">
                {buscarRP ? 'No se encontraron RPs con ese término' : 'No hay RPs disponibles'}
              </p>
            </div>
          ) : (
            rpsFiltrados.map((rp) => (
            <div
              key={rp.id}
              className={`p-3 rounded-lg border cursor-pointer transition-all ${
                rpSeleccionado?.id === rp.id
                  ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/30'
                  : 'border-pres-border hover:border-blue-300 dark:hover:border-blue-600 hover:bg-pres-bg-inset'
              }`}
              onClick={() => onSeleccionarRP(rp)}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-medium text-blue-900 dark:text-blue-300">{rp.numero_rp}</span>
                    <Badge variant="outline" className="text-xs">
                      {rp.numero_contrato}
                    </Badge>
                    {rpSeleccionado?.id === rp.id && (
                      <CheckCircle className="h-4 w-4 text-blue-600" />
                    )}
                  </div>
                  
                  <div className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    {rp.beneficiario_nombre}
                  </div>
                  
                  <div className="text-xs text-pres-text-muted line-clamp-2 mb-2">
                    {rp.objeto_contractual}
                  </div>
                  
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-pres-text-secondary">
                      Valor: ${rp.valor_contrato.toLocaleString()}
                    </span>
                    <span className="text-green-600 dark:text-green-400 font-medium">
                      Disponible: ${rp.saldo_disponible.toLocaleString()}
                    </span>
                  </div>
                </div>
              </div>
            </div>
            ))
          )}
        </div>
      </CardContent>
    </Card>
  );
}