import React, { memo, useEffect, useRef } from 'react'
import './DocumentCountCard.css'

interface DocumentCountCardProps {
  letter: string
  letterBg: string
  count: string | number
  label: string
}

export const DocumentCountCard = memo(function DocumentCountCard({
  letter,
  letterBg,
  count,
  label,
}: DocumentCountCardProps) {
  const bgRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (bgRef.current) {
      bgRef.current.style.setProperty('--document-letter-bg-color', letterBg)
    }
  }, [letterBg])

  return (
    <div className="pres-card flex items-center gap-4 px-6 py-5">
      <div
        ref={bgRef}
        className="flex h-14 w-14 shrink-0 items-center justify-center document-letter-bg"
      >
        <span className="text-2xl font-bold text-[#1A1A1A]">{letter}</span>
      </div>
      <div className="flex flex-col gap-1">
        <span className="pres-value-md leading-tight">{count}</span>
        <span className="pres-code">{label}</span>
      </div>
    </div>
  )
})
