import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import CDPResponsableSection from './CDPResponsableSection'
import type { CDPFormData } from '../types/cdp.types'

interface CDPFormValidacionProps {
  formData: Partial<CDPFormData>
  updateField: (field: keyof CDPFormData, value: unknown) => void
  errors?: Record<string, string>
}

export const CDPFormValidacion: React.FC<CDPFormValidacionProps> = ({
  formData,
  updateField,
  errors = {}
}) => {
  return (
    <>
      {/* Responsable del CDP */}
      <Card className="rounded-sm border-pres-border shadow-sm transition-colors">
        <CardHeader className="px-1.5 py-0.5 bg-pres-bg-inset border-b border-pres-border transition-colors">
          <CardTitle className="pres-subtitle text-pres-text transition-colors">Responsable del CDP</CardTitle>
        </CardHeader>
        <CardContent className="px-1.5 py-1 bg-pres-bg-card transition-colors">
          <CDPResponsableSection
            formData={formData}
            updateField={updateField}
            errors={errors}
          />
        </CardContent>
      </Card>
    </>
  )
}