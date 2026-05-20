import React, { memo } from 'react'

interface PipelineStep {
  tag: string
  tagColorClass: string
  borderColorClass: string
  value: string
  label: string
}

interface PipelineSectionProps {
  code: string
  title: string
  steps: PipelineStep[]
  actionLabel?: string
}

export const PipelineSection = memo(function PipelineSection({
  code,
  title,
  steps,
  actionLabel = 'VER DETALLE >',
}: PipelineSectionProps) {
  return (
    <div className="pres-card flex flex-col gap-5 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <span className="pres-code">{code}</span>
          <span className="pres-title">{title}</span>
        </div>
        <span className="font-mono text-[11px] tracking-widest text-pres-accent-yellow">
          {actionLabel}
        </span>
      </div>

      {/* Flow */}
      <div className="flex flex-wrap items-center gap-2 lg:flex-nowrap">
        {steps.map((step, i) => (
          <div key={step.tag} className="flex items-center gap-2 min-w-0 flex-1">
            <div
              className={`pres-inset flex w-full flex-col items-center gap-2 rounded border-2 p-5 ${step.borderColorClass}`}
            >
              <span className={`text-xl font-bold ${step.tagColorClass}`}>
                {step.tag}
              </span>
              <span className="pres-value text-lg">{step.value}</span>
              <span className="pres-code text-[9px]">{step.label}</span>
            </div>
            {i < steps.length - 1 && (
              <span className="hidden text-2xl font-bold text-pres-border-subtle lg:inline">
                →
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  )
})
