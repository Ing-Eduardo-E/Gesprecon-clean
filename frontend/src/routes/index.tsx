import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { RoleProtectedRoute } from './ProtectedRoute';
import { DashboardRoutes } from './DashboardRoutes';
// 🔧 TEMPORALMENTE COMENTADO - Módulo requiere MUI, formik, yup
// import { NominaRoutes } from './NominaRoutes';
import { ModuleStub } from './ModuleStub';

export { DashboardRoutes };

/**
 * Rutas principales de la aplicación
 * 🔧 FASE 1: Solo autenticación y dashboard básico
 */
export const AppRoutes: React.FC = () => {
  return (
    <Routes>
      {/* Ruta principal del dashboard - redirige al selector de módulos */}
      <Route index element={<Navigate to="/dashboard" replace />} />
      
      {/* Rutas del dashboard */}
      <Route path="dashboard/*" element={<DashboardRoutes />} />
      
      {/* 🔧 TEMPORALMENTE DESACTIVADO - Requiere dependencias MUI */}
      {/* Rutas del módulo de nómina */}
      {/* <Route path="nomina/*" element={<NominaRoutes />} /> */}
      <Route 
        path="nomina/*" 
        element={
          <ModuleStub
            moduleName="Módulo de Nómina"
            description="Gestión de nómina y recursos humanos"
            features={[
              'Gestión de empleados',
              'Novedades de nómina',
              'Liquidación de nómina',
              'Seguridad social'
            ]}
          />
        } 
      />
      
      {/* Ruta para módulos no implementados */}
      <Route
        path="*"
        element={
          <ModuleStub
            moduleName="Módulo No Disponible"
            description="Este módulo aún no está disponible"
            features={[]}
          />
        }
      />
    </Routes>
  );
};
