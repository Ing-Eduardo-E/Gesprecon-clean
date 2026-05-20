import React, { useState } from 'react';
import {
    Play,
    Search,
    Calendar,
    AlertCircle,
    CheckCircle2
} from 'lucide-react';

const FacturacionPage: React.FC = () => {
    const [periodo, setPeriodo] = useState('2025-12');

    const historial = [
        { periodo: '2025-11', estado: 'FINALIZADO', total: '$124,500,000', fecha: '2025-11-25', dnf: 1245 },
        { periodo: '2025-10', estado: 'FINALIZADO', total: '$122,300,000', fecha: '2025-10-24', dnf: 1240 },
    ];

    return (
        <div className="p-8 space-y-8">
            <div>
                <h1 className="text-3xl font-bold tracking-tight text-comercial-text">Proceso de Facturación</h1>
                <p className="text-lg text-comercial-text-muted mt-2">Generación masiva y liquidación de servicios públicos.</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                <div className="comercial-card p-6 space-y-6">
                    <h2 className="text-lg font-semibold text-comercial-text flex items-center">
                        <Calendar className="h-5 w-5 mr-2 text-comercial-accent-cyan" />
                        Nueva Generación
                    </h2>

                    <div className="space-y-4">
                        <div>
                            <label className="block text-sm font-medium text-comercial-text mb-1">Período de Facturación</label>
                            <input
                                type="month"
                                value={periodo}
                                onChange={(e) => setPeriodo(e.target.value)}
                                className="w-full px-4 py-2 bg-comercial-bg-inset border border-comercial-border-subtle rounded-lg text-comercial-text focus:border-comercial-accent-cyan focus:ring-1 focus:ring-comercial-accent-cyan outline-none transition-colors"
                            />
                        </div>

                        <div className="p-4 bg-comercial-bg-inset rounded-lg border border-comercial-border-subtle">
                            <div className="flex gap-3">
                                <AlertCircle className="h-5 w-5 text-comercial-accent-teal shrink-0" />
                                <p className="text-sm text-comercial-text-secondary">
                                    Esta acción generará facturaciones para todos los suscriptores activos basándose en lecturas y/o promedios configurados.
                                </p>
                            </div>
                        </div>

                        <button className="w-full flex items-center justify-center p-3 bg-comercial-accent-cyan text-white rounded-lg hover:brightness-110 font-bold transition-all shadow-md">
                            <Play className="h-5 w-5 mr-2" />
                            Iniciar Generación Masiva
                        </button>
                    </div>
                </div>

                <div className="comercial-card p-6">
                    <h2 className="text-lg font-semibold text-comercial-text mb-6">Estado de Servicios</h2>
                    <div className="space-y-4">
                        <div className="flex items-center justify-between p-3 border border-comercial-border-subtle bg-comercial-bg-inset rounded-lg">
                            <span className="text-sm font-medium text-comercial-text">Acueducto / Alcantarillado</span>
                            <span className="text-xs px-2 py-1 bg-comercial-accent-green/20 text-comercial-accent-green border border-comercial-accent-green/30 rounded-full font-bold">LECTURAS COMPLETAS</span>
                        </div>
                        <div className="flex items-center justify-between p-3 border border-comercial-border-subtle bg-comercial-bg-inset rounded-lg">
                            <span className="text-sm font-medium text-comercial-text">Aseo (TFS)</span>
                            <span className="text-xs px-2 py-1 bg-comercial-accent-green/20 text-comercial-accent-green border border-comercial-accent-green/30 rounded-full font-bold">CONFIGURADO</span>
                        </div>
                    </div>
                </div>
            </div>

            <div className="comercial-panel">
                <div className="comercial-panel-header justify-between">
                    <h2 className="text-lg font-semibold text-comercial-text">Historial de Generaciones</h2>
                    <button className="text-sm text-comercial-accent-cyan hover:text-comercial-accent-teal font-bold transition-colors">Ver todo</button>
                </div>
                <div className="flex-1 overflow-x-auto">
                    <table className="w-full text-left font-bold border-collapse">
                        <thead className="bg-comercial-bg-deep border-b border-comercial-border-subtle">
                            <tr>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Período</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Estado</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Total Facturado</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Suscriptores</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Fecha</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider text-right">Acciones</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-comercial-border-subtle bg-comercial-bg-card text-sm">
                            {historial.map((h, i) => (
                                <tr key={i} className="hover:bg-comercial-bg-inset transition-colors group">
                                    <td className="px-6 py-4 text-comercial-text">{h.periodo}</td>
                                    <td className="px-6 py-4">
                                        <div className="flex items-center text-comercial-accent-green">
                                            <CheckCircle2 className="h-4 w-4 mr-1" />
                                            <span>{h.estado}</span>
                                        </div>
                                    </td>
                                    <td className="px-6 py-4 font-mono text-comercial-text">{h.total}</td>
                                    <td className="px-6 py-4 text-comercial-text-secondary">{h.dnf}</td>
                                    <td className="px-6 py-4 text-comercial-text-muted">{h.fecha}</td>
                                    <td className="px-6 py-4 text-right">
                                        <button className="text-comercial-text-muted hover:text-comercial-accent-cyan font-bold transition-colors">
                                            <Search className="h-5 w-5" />
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
};

export default FacturacionPage;
