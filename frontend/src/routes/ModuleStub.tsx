import React from 'react'
import { useNavigate } from 'react-router-dom'

interface ModuleStubProps {
  moduleName: string
  description: string
  features?: string[]
}

export const ModuleStub: React.FC<ModuleStubProps> = ({ 
  moduleName, 
  description, 
  features = [] 
}) => {
  const navigate = useNavigate()

  const handleBack = () => {
    navigate('/dashboard')
  }

  return (
    <div className="min-h-screen bg-gesprecon-neutral-50 p-6">
      <div className="max-w-4xl mx-auto">
        <div className="mb-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <button
                onClick={handleBack}
                className="hover:bg-gesprecon-primary-100 p-2 rounded-lg transition-colors"
                aria-label="Regresar al dashboard"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                </svg>
              </button>
              <div>
                <h1 className="text-2xl font-bold text-gesprecon-neutral-900">
                  {moduleName}
                </h1>
                <p className="text-sm text-gesprecon-neutral-600">
                  {description}
                </p>
              </div>
            </div>
          </div>
          <div className="h-px bg-gesprecon-neutral-200" />
        </div>

        <div className="gesprecon-card-transparent p-8 text-center">
          <div className="w-16 h-16 bg-yellow-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
            </svg>
          </div>
          <h2 className="text-xl font-semibold text-gesprecon-neutral-900 mb-2">
            Módulo en Desarrollo
          </h2>
          <p className="text-gesprecon-neutral-600 mb-4">
            {moduleName} está en desarrollo activo.
          </p>
          
          {features.length > 0 && (
            <div className="mt-6 text-left max-w-md mx-auto">
              <p className="text-sm font-medium text-gesprecon-neutral-700 mb-3">
                Funcionalidades planificadas:
              </p>
              <ul className="space-y-2">
                {features.map((feature, index) => (
                  <li key={index} className="flex items-start gap-2 text-sm text-gesprecon-neutral-600">
                    <svg className="w-5 h-5 text-gesprecon-primary-500 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    {feature}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="mt-8">
            <button
              onClick={handleBack}
              className="px-4 py-2 bg-gesprecon-primary-600 text-white rounded-lg hover:bg-gesprecon-primary-700 transition-colors"
            >
              Regresar al Dashboard
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
