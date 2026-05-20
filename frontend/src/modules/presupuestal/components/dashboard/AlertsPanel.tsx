import React, { memo } from 'react'

interface AlertItem {
  title: string
  description: string
  borderColorClass: string
  badge?: { label: string; bgColorClass: string }
}

interface AlertsPanelProps {
  code: string
  title: string
  titleColorClass?: string
  items: AlertItem[]
}

export const AlertsPanel = memo(function AlertsPanel({
  code,
  title,
  titleColorClass = 'text-[#FF6B35]',
  items,
}: AlertsPanelProps) {
  return (
    <div className="pres-panel">
      {/* Header */}
      <div className="pres-panel-header">
        <div className="flex items-center gap-4">
          <span className={`pres-code ${titleColorClass}`}>
            {code}
          </span>
          <span className="pres-title">{title}</span>
        </div>
      </div>

      {/* Items */}
      <div className="flex flex-1 flex-col gap-2 p-4">
        {items.map((item) => (
          <div
            key={item.title}
            className={`pres-inset flex items-center gap-3 px-4 py-3 border-l-4 ${item.borderColorClass}`}
          >
            <div className="flex flex-1 flex-col gap-1">
              <span className="pres-subtitle text-pres-text">{item.title}</span>
              <span className="pres-code text-[9px]">{item.description}</span>
            </div>
            {item.badge && (
              <span
                className={`shrink-0 px-2.5 py-1 font-mono text-[8px] font-bold tracking-widest text-[#1A1A1A] ${item.badge.bgColorClass}`}
              >
                {item.badge.label}
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  )
})
