import React, { useEffect, useRef } from 'react'

interface ColoredElementProps extends React.HTMLAttributes<HTMLElement> {
  color: string
  element?: 'div' | 'span' | 'button'
  colorProperty?: 'color' | 'backgroundColor' | 'borderTopColor' | 'borderLeftColor'
}

export const ColoredElement: React.FC<ColoredElementProps> = ({
  color,
  element = 'div',
  colorProperty = 'color',
  children,
  className = '',
  ...props
}) => {
  const ref = useRef<HTMLElement>(null)

  useEffect(() => {
    if (ref.current) {
      ref.current.style.setProperty('--dynamic-color', color)
    }
  }, [color])

  const Element = element as React.ElementType

  return (
    <Element ref={ref} className={className} {...props}>
      {children}
    </Element>
  )
}
