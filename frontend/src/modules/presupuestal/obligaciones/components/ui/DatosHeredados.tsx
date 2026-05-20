/**
 * Componente para mostrar datos heredados del cronograma
 * Extraído de FormularioCrearDesdeCronograma.tsx para cumplir regla 400 líneas
 */
import { Label } from '@/components/ui/label';
import { formatearMonedaColombiana, formatearFechaLocal } from '../../utils/formateoObligaciones';

interface PlantillaObligacion {
  valor_obligacion: string;
  concepto_obligacion: string;
  periodo_causacion_inicio: string;
  periodo_causacion_fin: string;
  beneficiario: {
    nombre: string;
  };
  sugerencias: {
    documentos_soporte: string[];
  };
}

interface DatosHeredadosProps {
  plantilla: PlantillaObligacion;
}

export default function DatosHeredados({ plantilla }: DatosHeredadosProps) {
  return (
    <div className="space-y-4">
      <h4 className="font-medium text-pres-text">Datos Heredados del Cronograma</h4>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-4 bg-pres-bg-inset rounded-lg">
        <div>
          <Label className="text-sm font-medium text-pres-text-muted">Valor Obligación</Label>
          <p className="font-medium text-green-600 dark:text-green-400">
            {formatearMonedaColombiana(plantilla.valor_obligacion)}
          </p>
        </div>
        <div>
          <Label className="text-sm font-medium text-pres-text-muted">Concepto</Label>
          <p className="font-medium">{plantilla.concepto_obligacion}</p>
        </div>
        <div>
          <Label className="text-sm font-medium text-pres-text-muted">Período Causación</Label>
          <p className="font-medium">
            {formatearFechaLocal(plantilla.periodo_causacion_inicio)} - {formatearFechaLocal(plantilla.periodo_causacion_fin)}
          </p>
        </div>
        <div>
          <Label className="text-sm font-medium text-pres-text-muted">Beneficiario</Label>
          <p className="font-medium">{plantilla.beneficiario.nombre}</p>
        </div>
      </div>

      {/* Documentos sugeridos */}
      <div className="space-y-2">
        <Label className="text-sm font-medium text-pres-text-muted">
          Documentos Soporte Sugeridos
        </Label>
        <div className="p-3 bg-blue-50 dark:bg-blue-950/30 rounded-lg">
          <ul className="text-sm space-y-1">
            {plantilla.sugerencias.documentos_soporte.map((doc, index) => (
              <li key={index} className="flex items-center gap-2">
                <div className="w-1 h-1 bg-blue-600 rounded-full"></div>
                {doc}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}