/**
 * Botón de ayuda para iniciar tutoriales
 * Sistema GESPRECON
 */

import { HelpCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useTutorial } from '@/hooks/tutorials/useTutorial'
import type { TutorialConfig } from '@/hooks/tutorials/useTutorial'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger
} from '@/components/ui/tooltip'

interface TutorialButtonProps {
  tutorial: TutorialConfig
  variant?: 'default' | 'outline' | 'ghost'
  size?: 'sm' | 'default' | 'lg'
  text?: string
  force?: boolean
  className?: string
}

export const TutorialButton: React.FC<TutorialButtonProps> = ({
  tutorial,
  variant = 'ghost',
  size = 'sm',
  text,
  force = false,
  className = ''
}) => {
  const { startTutorial } = useTutorial()

  const handleClick = () => {
    startTutorial(tutorial, force)
  }

  if (text) {
    return (
      <Button
        variant={variant}
        size={size}
        onClick={handleClick}
        className={`flex items-center gap-2 ${className}`}
      >
        <HelpCircle className="h-4 w-4" />
        {text}
      </Button>
    )
  }

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant={variant}
            size="icon"
            onClick={handleClick}
            className={`h-8 w-8 ${className}`}
            aria-label="Ver tutorial"
          >
            <HelpCircle className="h-4 w-4" />
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>Ver tutorial de ayuda</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  )
}
