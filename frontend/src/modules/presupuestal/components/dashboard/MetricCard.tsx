import React, { memo, useEffect, useRef } from 'react'
import './MetricCard.css'

interface MetricCardProps {
  code: string
  title: string
  value: string
  valueColor?: string
  progress?: { percent: number; label: string; color: string }
  indicator?: { label: string; color: string }
  borderColor?: string
}

export const MetricCard = memo(function MetricCard({
  code,
  title,
  value,
  valueColor = 'pres-value',
  progress,
  indicator,
  borderColor,
}: MetricCardProps) {
  const cardRef = useRef<HTMLDivElement>(null)
  const progressRef = useRef<HTMLDivElement>(null)
  const indicatorDotRef = useRef<HTMLSpanElement>(null)
  const indicatorLabelRef = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (cardRef.current && borderColor) {
      cardRef.current.style.setProperty('--metric-border-color', borderColor)
    }
  }, [borderColor])

  useEffect(() => {
    if (progressRef.current && progress) {
      progressRef.current.style.setProperty('--metric-progress-width', `${Math.min(progress.percent, 100)}%`)
      progressRef.current.style.setProperty('--metric-progress-color', progress.color)
    }
  }, [progress])

  useEffect(() => {
    if (indicator) {
      if (indicatorDotRef.current) {
        indicatorDotRef.current.style.setProperty('--metric-indicator-color', indicator.color)
      }
      if (indicatorLabelRef.current) {
        indicatorLabelRef.current.style.setProperty('--metric-indicator-color', indicator.color)
      }
    }
  }, [indicator])

  return (
    <div
      ref={cardRef}
      className={`pres-card flex flex-col gap-3 p-6 ${borderColor ? 'metric-card-border' : ''}`}
    >
      <span className="pres-code">{code}</span>
      <span className="pres-subtitle">{title}</span>
      <span className={`pres-value-lg ${valueColor}`}>{value}</span>
      {progress && (
        <div className="pres-progress-track">
          <div
            ref={progressRef}
            className="h-full rounded-sm metric-progress-bar"
          />
        </div>
      )}
      {indicator && (
        <div className="flex items-center gap-2">
          <span
            ref={indicatorDotRef}
            className="inline-block h-2 w-2 rounded-sm metric-indicator-dot"
          />
          <span
            ref={indicatorLabelRef}
            className="pres-code font-bold metric-indicator-label"
          >
            {indicator.label}
          </span>
        </div>
      )}
    </div>
  )
})
