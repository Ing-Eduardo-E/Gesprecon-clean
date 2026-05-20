import React from 'react'

/**
 * Hook para optimizar la carga de componentes basados en la visibilidad
 */
export const useLazyLoad = () => {
  const [hasIntersected, setHasIntersected] = React.useState(false)
  const elementRef = React.useRef<HTMLDivElement>(null)

  React.useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setHasIntersected(true)
          observer.disconnect()
        }
      },
      {
        threshold: 0.1
      }
    )

    if (elementRef.current) {
      observer.observe(elementRef.current)
    }

    return () => {
      observer.disconnect()
    }
  }, [])

  return { hasIntersected, elementRef }
}