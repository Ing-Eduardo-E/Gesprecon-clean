import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

/**
 * Combina clases Tailwind de forma segura.
 * Equivale a la utilidad `cn` del @gesprecon/ds.
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
