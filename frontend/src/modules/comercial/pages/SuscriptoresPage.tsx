import React, { useState } from 'react';
import {
    Plus,
    Search,
    Filter,
    User as UserIcon,
    Droplets,
    Zap,
    Trash2
} from 'lucide-react';

const SuscriptoresPage: React.FC = () => {
    const [searchTerm, setSearchTerm] = useState('');

    // Datos de ejemplo
    const suscriptores = [
        { id: 1, nuid: '1001', nombre: 'Juan Pérez', estrato: 3, servicios: ['Acueducto', 'Alcantarillado'], micromedicion: true, estado: 'ACTIVO' },
        { id: 2, nuid: '1002', nombre: 'María García', estrato: 1, servicios: ['Aseo'], micromedicion: false, estado: 'ACTIVO' },
        { id: 3, nuid: '1003', nombre: 'Inversiones ABC', estrato: null, servicios: ['Acueducto', 'Alcantarillado', 'Aseo'], micromedicion: true, estado: 'SUSPENDIDO' },
    ];

    return (
        <div className="p-8 space-y-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <h1 className="text-3xl font-bold tracking-tight text-comercial-text">Gestión de Suscriptores</h1>
                    <p className="text-lg text-comercial-text-muted mt-2">Administra los usuarios y servicios públicos contratados.</p>
                </div>
                <button className="inline-flex items-center px-4 py-2 bg-comercial-accent-cyan text-white rounded-lg hover:brightness-110 transition-colors shadow-sm font-bold">
                    <Plus className="h-5 w-5 mr-2" />
                    Nuevo Suscriptor
                </button>
            </div>

            <div className="flex flex-col md:flex-row gap-4">
                <div className="relative flex-grow">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-comercial-text-muted" />
                    <input
                        type="text"
                        placeholder="Buscar por NUID, nombre o identificación..."
                        className="w-full pl-10 pr-4 py-2 border border-comercial-border-subtle bg-comercial-bg-card rounded-lg focus:ring-1 focus:ring-comercial-accent-cyan focus:border-comercial-accent-cyan outline-none transition-all text-comercial-text font-bold"
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                    />
                </div>
                <button className="inline-flex items-center px-4 py-2 border border-comercial-border-subtle bg-comercial-bg-inset rounded-lg hover:brightness-95 transition-colors text-comercial-text font-bold">
                    <Filter className="h-5 w-5 mr-2" />
                    Filtros
                </button>
            </div>

            <div className="comercial-panel">
                <div className="overflow-x-auto flex-1 font-bold">
                    <table className="w-full text-left border-collapse">
                        <thead className="bg-comercial-bg-deep border-b border-comercial-border-subtle">
                            <tr>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">NUID</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Suscriptor</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Estrato</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Servicios</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Medidor</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider">Estado</th>
                                <th className="px-6 py-4 text-xs font-bold text-comercial-text-muted uppercase tracking-wider text-right">Acciones</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-comercial-border-subtle bg-comercial-bg-card text-sm">
                            {suscriptores.map((s) => (
                                <tr key={s.id} className="hover:bg-comercial-bg-inset transition-colors group">
                                    <td className="px-6 py-4 font-mono text-comercial-text-secondary">{s.nuid}</td>
                                    <td className="px-6 py-4">
                                        <div className="flex items-center">
                                            <div className="h-8 w-8 rounded-full bg-comercial-bg-deep border border-comercial-border flex items-center justify-center mr-3">
                                                <UserIcon className="h-4 w-4 text-comercial-text-muted" />
                                            </div>
                                            <span className="font-medium text-comercial-text">{s.nombre}</span>
                                        </div>
                                    </td>
                                    <td className="px-6 py-4 text-comercial-text-secondary">{s.estrato || 'N/A'}</td>
                                    <td className="px-6 py-4">
                                        <div className="flex gap-2">
                                            {s.servicios.includes('Acueducto') && <Droplets className="h-4 w-4 text-blue-500" />}
                                            {s.servicios.includes('Aseo') && <Zap className="h-4 w-4 text-yellow-500" />}
                                        </div>
                                    </td>
                                    <td className="px-6 py-4">
                                        <span className={`px-2 py-1 text-xs font-semibold rounded-full border ${s.micromedicion ? 'bg-comercial-accent-green/20 text-comercial-accent-green border-comercial-accent-green/30' : 'bg-comercial-bg-inset text-comercial-text-muted border-comercial-border-subtle'}`}>
                                            {s.micromedicion ? 'SÍ' : 'NO'}
                                        </span>
                                    </td>
                                    <td className="px-6 py-4">
                                        <span className={`px-2 py-1 text-xs font-semibold rounded-full border ${s.estado === 'ACTIVO' ? 'bg-comercial-accent-green/20 text-comercial-accent-green border-comercial-accent-green/30' :
                                            s.estado === 'SUSPENDIDO' ? 'bg-orange-500/20 text-orange-500 border-orange-500/30' :
                                                'bg-red-500/20 text-red-500 border-red-500/30'
                                            }`}>
                                            {s.estado}
                                        </span>
                                    </td>
                                    <td className="px-6 py-4 text-right">
                                        <button className="text-comercial-text-muted hover:text-comercial-accent-cyan transition-colors mr-3">
                                            <Search className="h-5 w-5" />
                                        </button>
                                        <button className="text-comercial-text-muted hover:text-red-500 transition-colors">
                                            <Trash2 className="h-5 w-5" />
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

export default SuscriptoresPage;
