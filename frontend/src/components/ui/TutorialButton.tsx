/**
 * Componente reutilizable para botón de tutorial
 * Muestra un botón de ayuda consistente en toda la aplicación
 */

import React from 'react';
import { HelpCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useTutorial } from '@/hooks/tutorials/useTutorial';
import type { TutorialConfig } from '@/hooks/tutorials/useTutorial';

interface TutorialButtonProps {
  tutorial: TutorialConfig;
  className?: string;
}

export const TutorialButton: React.FC<TutorialButtonProps> = ({ 
  tutorial, 
  className = '' 
}) => {
  const { startTutorial } = useTutorial();

  return (
    <Button
      variant="outline"
      size="sm"
      onClick={() => startTutorial(tutorial, true)}
      className={`h-7 px-2 gap-1 hover:bg-blue-50 hover:border-blue-300 ${className}`}
      title="Ver tutorial de ayuda"
    >
      <HelpCircle className="h-3 w-3 text-blue-600" />
      <span className="text-xs">Ayuda</span>
    </Button>
  );
};

export default TutorialButton;