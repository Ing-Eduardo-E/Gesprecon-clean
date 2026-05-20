/**
 * Componente para validación de cuotas de cronograma
 * Extraído de FormularioCrearDesdeCronograma.tsx para cumplir regla 400 líneas
 */
import { Check, X, AlertTriangle } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';

interface ValidacionCuotaProps {
  validacion: {
    puede_crear: boolean;
    errores: string[];
    advertencias: string[];
  };
  onCancel?: () => void;
}

export default function ValidacionCuota({ validacion, onCancel }: ValidacionCuotaProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg flex items-center gap-2">
          <Check className="h-5 w-5" />
          Validación de la Cuota
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {/* Estado general */}
          <div className="flex items-center gap-2">
            {validacion.puede_crear ? (
              <Badge variant="default" className="gap-1 bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-300 border-green-200 dark:border-green-800">
                <Check className="h-3 w-3" />
                Cuota válida para OP
              </Badge>
            ) : (
              <Badge variant="destructive" className="gap-1">
                <X className="h-3 w-3" />
                Cuota no válida
              </Badge>
            )}
          </div>

          {/* Errores */}
          {validacion.errores.length > 0 && (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                <div className="space-y-1">
                  <p className="font-medium">Errores encontrados:</p>
                  {validacion.errores.map((error, index) => (
                    <p key={index} className="text-sm">• {error}</p>
                  ))}
                </div>
              </AlertDescription>
            </Alert>
          )}

          {/* Advertencias */}
          {validacion.advertencias.length > 0 && (
            <Alert>
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                <div className="space-y-1">
                  <p className="font-medium">Advertencias:</p>
                  {validacion.advertencias.map((advertencia, index) => (
                    <p key={index} className="text-sm">• {advertencia}</p>
                  ))}
                </div>
              </AlertDescription>
            </Alert>
          )}

          {/* No permitir continuar si hay errores */}
          {!validacion.puede_crear && (
            <div className="text-center py-4">
              <X className="h-12 w-12 text-red-500 mx-auto mb-4" />
              <p className="text-red-600 dark:text-red-400 font-medium mb-2">
                No se puede crear la OP
              </p>
              <p className="text-pres-text-muted text-sm">
                Debe corregir los errores antes de continuar
              </p>
              {onCancel && (
                <Button variant="outline" onClick={onCancel} className="mt-4">
                  Volver
                </Button>
              )}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}