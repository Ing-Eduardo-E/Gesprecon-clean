import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { ProtectedRoute } from '@/components/auth';
import { ComercialDashboardPage } from '../modules/comercial';
import SuscriptoresPage from '../modules/comercial/pages/SuscriptoresPage';
import FacturacionPage from '../modules/comercial/pages/FacturacionPage';
import RecaudosPage from '../modules/comercial/pages/RecaudosPage';

export const ComercialRoutes: React.FC = () => {
    return (
        <Routes>
            <Route
                index
                element={
                    <ProtectedRoute>
                        <ComercialDashboardPage />
                    </ProtectedRoute>
                }
            />
            <Route
                path="suscriptores"
                element={
                    <ProtectedRoute>
                        <SuscriptoresPage />
                    </ProtectedRoute>
                }
            />
            <Route
                path="facturacion"
                element={
                    <ProtectedRoute>
                        <FacturacionPage />
                    </ProtectedRoute>
                }
            />
            <Route
                path="recaudos"
                element={
                    <ProtectedRoute>
                        <RecaudosPage />
                    </ProtectedRoute>
                }
            />
        </Routes>
    );
};
