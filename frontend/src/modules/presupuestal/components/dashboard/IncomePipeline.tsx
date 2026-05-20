import React, { memo } from 'react'

interface IncomeStep {
  tag: string
  tagColorClass: string
  borderColorClass: string
  value: string
  label: string
}

interface SaldoItem {
  label: string
  value: string
  valueColorClass: string
  percent: string
  percentColorClass: string
}

interface IncomePipelineProps {
  code: string
  title: string
  steps: IncomeStep[]
  saldos: SaldoItem[]
}

export const IncomePipeline = memo(function IncomePipeline({
  code,
  title,
  steps,
  saldos,
}: IncomePipelineProps) {
  return (
    <div className="pres-panel">
      {/* Header */}
      <div className="pres-panel-header">
        <div className="flex items-center gap-4">
          <span className="pres-code">{code}</span>
          <span className="pres-title">{title}</span>
        </div>
      </div>

      {/* Body */}
      <div className="flex flex-1 flex-col justify-center gap-6 p-6">
        {/* Flow */}
        <div className="flex flex-wrap items-center gap-2 lg:flex-nowrap">
          {steps.map((step, i) => (
            <div key={step.tag} className="flex min-w-0 flex-1 items-center gap-2">
              <div
                className={`pres-inset flex w-full flex-col items-center gap-2 rounded border-2 p-5 ${step.borderColorClass}`}
              >
                <span className={`text-sm font-bold ${step.tagColorClass}`}>
                  {step.tag}
                </span>
                <span className="pres-value text-xl">{step.value}</span>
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

        {/* Saldos */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {saldos.map((s) => (
            <div key={s.label} className="pres-deep flex flex-col items-center gap-1.5 p-4">
              <span className="pres-code text-[9px]">{s.label}</span>
              <span className={`text-xl font-bold ${s.valueColorClass}`}>
                {s.value}
              </span>
              <span className={`pres-code text-[9px] ${s.percentColorClass}`}>
                {s.percent}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
})
