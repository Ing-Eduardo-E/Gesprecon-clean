import React, { useState } from 'react';
import {
    DollarSign,
    Search,
    Download,
    ArrowUpRight,
    CreditCard,
    Banknote
} from 'lucide-react';

const RecaudosPage: React.FC = () => {
    const [searchTerm, setSearchTerm] = useState('');

    const recaudos = [
        { id: 1, factura: 'FAC-1001-2025-11', suscriptor: 'Juan Pérez', valor: '$154,200', fecha: '2025-12-26', medio: 'PSE' },
        { id: 2, factura: 'FAC-1004-2025-11', suscriptor: 'Ana Beltrán', valor: '$89,500', fecha: '2025-12-24', medio: 'Efectivo' },
    ];

    return (
        <div className="p-8 space-y-8">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <h1 className="text-3xl font-bold tracking-tight text-comercial-text">Recaudos y Cartera</h1>
                    <p className="text-lg text-comercial-text-muted mt-2">Gestión de ingresos y control de pagos recibidos.</p>
                </div>
                <div className="flex gap-3">
                    <button className="inline-flex items-center px-4 py-2 border border-comercial-border-subtle rounded-lg hover:bg-comercial-bg-inset transition-colors font-bold text-comercial-text">
                        <Download className="h-5 w-5 mr-2" />
                        Exportar
                    </button>
                    <button className="inline-flex items-center px-4 py-2 bg-comercial-accent-cyan text-white rounded-lg hover:brightness-110 transition-colors shadow-sm font-bold">
                        <DollarSign className="h-5 w-5 mr-2" />
                        Registrar Pago
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="comercial-card p-6">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-sm font-medium text-comercial-text-muted">Recaudado Mes</span>
                        <Banknote className="h-5 w-5 text-comercial-accent-green" />
                    </div>
                    <div className="text-2xl font-bold text-comercial-text">$84,300,000</div>
                    <div className="text-xs text-comercial-accent-green mt-1 flex items-center">
                        <ArrowUpRight className="h-3 w-3 mr-1" />
                        +12% vs mes anterior
                    </div>
                </div>
                <div className="comercial-card p-6">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-sm font-medium text-comercial-text-muted">Cartera Corriente</span>
                        <Clock className="h-5 w-5 text-comercial-text-secondary" />
                    </div>
                    <div className="text-2xl font-bold text-comercial-text">$12,450,000</div>
                </div>
                <div className="comercial-card p-6">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-sm font-medium text-comercial-text-muted">Cartera Vencida</span>
                        <AlertCircle className="h-5 w-5 text-red-500" />
                    </div>
                    <div className="text-2xl font-bold text-comercial-text">$3,200,000</div>
                </div>
            </div>

            <div className="comercial-panel">
                <div className="comercial-panel-header justify-between flex-col md:flex-row gap-4">
                    <h2 className="text-lg font-semibold text-comercial-text">Últimos Pagos</h2>
                    <div className="relative w-full md:w-64">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-comercial-text-muted" />
                        <input
                            type="text"
                            placeholder="Buscar pago..."
                            className="w-full pl-9 pr-4 py-2 text-sm bg-comercial-bg-card border border-comercial-border-subtle rounded-lg outline-none focus:ring-1 focus:ring-comercial-accent-cyan text-comercial-text focus:border-comercial-accent-cyan font-bold transition-all"
                            value={searchTerm}
                            onChange={(e) => setSearchTerm(e.target.value)}
                        />
                    </div>
                </div>
                <div className="overflow-x-auto font-bold flex-1">
                    <table className="w-full text-left border-collapse">
                        <thead className="bg-comercial-bg-deep border-b border-comercial-border-subtle">
                            <tr>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Factura</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Suscriptor</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Valor</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Fecha</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Medio de Pago</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider text-right">Detalle</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-comercial-border-subtle bg-comercial-bg-card text-sm">
                            {recaudos.map((r) => (
                                <tr key={r.id} className="hover:bg-comercial-bg-inset transition-colors group">
                                    <td className="px-6 py-4 font-mono text-comercial-text-secondary">{r.factura}</td>
                                    <td className="px-6 py-4 font-medium text-comercial-text">{r.suscriptor}</td>
                                    <td className="px-6 py-4 font-mono text-comercial-accent-green">{r.valor}</td>
                                    <td className="px-6 py-4 text-comercial-text-muted">{r.fecha}</td>
                                    <td className="px-6 py-4">
                                        <div className="flex items-center text-comercial-text-secondary text-sm">
                                            <CreditCard className="h-4 w-4 mr-2" />
                                            {r.medio}
                                        </div>
                                    </td>
                                    <td className="px-6 py-4 text-right">
                                        <button className="text-comercial-accent-cyan hover:brightness-90 font-bold transition-all text-sm">
                                            Ver Recibo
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

// Necesario importar Clock y AlertCircle para los cards
import { Clock, AlertCircle } from 'lucide-react';

export default RecaudosPage;
