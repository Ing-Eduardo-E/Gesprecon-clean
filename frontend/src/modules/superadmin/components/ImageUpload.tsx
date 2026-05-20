/**
 * ImageUpload - Componente para carga de imágenes
 * Usado en el módulo SuperAdmin para logos de empresa
 */
import { useRef, useState } from 'react';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Upload, X } from 'lucide-react';

interface ImageUploadProps {
  label?: string;
  onFileSelect: (file: File | null) => void;
  maxSizeMB?: number;
  helpText?: string;
  currentImageUrl?: string;
}

export function ImageUpload({ label, onFileSelect, maxSizeMB = 2, helpText, currentImageUrl }: ImageUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [preview, setPreview] = useState<string | null>(currentImageUrl || null);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] || null;
    setError(null);

    if (file) {
      if (file.size > maxSizeMB * 1024 * 1024) {
        setError(`El archivo supera el tamaño máximo de ${maxSizeMB}MB`);
        return;
      }
      const url = URL.createObjectURL(file);
      setPreview(url);
      onFileSelect(file);
    }
  };

  const handleClear = () => {
    setPreview(null);
    setError(null);
    onFileSelect(null);
    if (inputRef.current) inputRef.current.value = '';
  };

  return (
    <div className="space-y-2">
      {label && <Label>{label}</Label>}
      <div className="flex items-center gap-3">
        {preview ? (
          <div className="relative">
            <img src={preview} alt="Preview" className="h-16 w-16 rounded-lg object-cover border" />
            <button
              type="button"
              onClick={handleClear}
              className="absolute -top-2 -right-2 h-5 w-5 rounded-full bg-destructive text-destructive-foreground flex items-center justify-center"
            >
              <X className="h-3 w-3" />
            </button>
          </div>
        ) : (
          <div className="h-16 w-16 rounded-lg border-2 border-dashed border-muted-foreground/30 flex items-center justify-center bg-muted/20">
            <Upload className="h-6 w-6 text-muted-foreground/50" />
          </div>
        )}
        <div className="flex-1">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => inputRef.current?.click()}
          >
            <Upload className="h-4 w-4 mr-2" />
            {preview ? 'Cambiar imagen' : 'Seleccionar imagen'}
          </Button>
          {helpText && <p className="text-xs text-muted-foreground mt-1">{helpText}</p>}
          {error && <p className="text-xs text-red-500 mt-1">{error}</p>}
        </div>
      </div>
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/svg+xml,image/webp"
        className="hidden"
        onChange={handleFileChange}
      />
    </div>
  );
}

export default ImageUpload;
