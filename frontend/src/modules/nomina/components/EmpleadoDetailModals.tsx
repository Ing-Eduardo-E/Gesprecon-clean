import React from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import type { Empleado, Novedad } from '../types'

export function EditarEmpleadoModal({ open, onClose, empleado, editForm, setEditForm, tiposContrato, onSave }: {
  open: boolean; onClose: () => void; empleado: Empleado;
  editForm: Partial<Empleado>; setEditForm: React.Dispatch<React.SetStateAction<Partial<Empleado>>>;
  tiposContrato: { value: string; label: string }[]; onSave: () => void;
}) {
  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Editar Información del Empleado</DialogTitle>
        </DialogHeader>
        <div className="grid grid-cols-2 gap-4 py-4">
          <div>
            <Label htmlFor="nombre">Nombre</Label>
            <Input
              id="nombre"
              value={editForm.nombre || ''}
              onChange={(e) => setEditForm(prev => ({ ...prev, nombre: e.target.value }))}
            />
          </div>
          <div>
            <Label htmlFor="apellido">Apellido</Label>
            <Input
              id="apellido"
              value={editForm.apellido || ''}
              onChange={(e) => setEditForm(prev => ({ ...prev, apellido: e.target.value }))}
            />
          </div>
          <div>
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              value={editForm.email || ''}
              onChange={(e) => setEditForm(prev => ({ ...prev, email: e.target.value }))}
            />
          </div>
          <div>
            <Label htmlFor="telefono">Teléfono</Label>
            <Input
              id="telefono"
              value={editForm.telefono || ''}
              onChange={(e) => setEditForm(prev => ({ ...prev, telefono: e.target.value }))}
            />
          </div>
          <div>
            <Label htmlFor="cargo">Cargo</Label>
            <Input
              id="cargo"
              value={editForm.cargo || ''}
              onChange={(e) => setEditForm(prev => ({ ...prev, cargo: e.target.value }))}
            />
          </div>
          <div>
            <Label htmlFor="salario">Salario</Label>
            <Input
              id="salario"
              type="number"
              value={editForm.salario || ''}
              onChange={(e) => setEditForm(prev => ({ ...prev, salario: Number(e.target.value) }))}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancelar
          </Button>
          <Button onClick={onSave}>
            Guardar Cambios
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export function AgregarNovedadModal({ open, onClose, empleadoNombre, tiposNovedad, novedadForm, setNovedadForm, onSave }: {
  open: boolean; onClose: () => void; empleadoNombre: string;
  tiposNovedad: { value: string; label: string }[];
  novedadForm: Partial<Novedad>; setNovedadForm: React.Dispatch<React.SetStateAction<Partial<Novedad>>>;
  onSave: () => void;
}) {
  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Agregar Novedad</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 py-4">
          <div>
            <Label htmlFor="tipo_novedad">Tipo de Novedad</Label>
            <Select
              value={novedadForm.tipo || ''}
              onValueChange={(value) => setNovedadForm(prev => ({ ...prev, tipo: value as Novedad['tipo'] }))}
            >
              <SelectTrigger>
                <SelectValue placeholder="Seleccione tipo" />
              </SelectTrigger>
              <SelectContent>
                {tiposNovedad.map(tipo => (
                  <SelectItem key={tipo.value} value={tipo.value}>
                    {tipo.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <Label htmlFor="descripcion">Descripción</Label>
            <Input
              id="descripcion"
              value={novedadForm.descripcion || ''}
              onChange={(e) => setNovedadForm(prev => ({ ...prev, descripcion: e.target.value }))}
            />
          </div>
          <div>
            <Label htmlFor="fecha_inicio">Fecha Inicio</Label>
            <Input
              id="fecha_inicio"
              type="date"
              value={novedadForm.fecha_inicio || ''}
              onChange={(e) => setNovedadForm(prev => ({ ...prev, fecha_inicio: e.target.value }))}
            />
          </div>
          <div>
            <Label htmlFor="fecha_fin">Fecha Fin (opcional)</Label>
            <Input
              id="fecha_fin"
              type="date"
              value={novedadForm.fecha_fin || ''}
              onChange={(e) => setNovedadForm(prev => ({ ...prev, fecha_fin: e.target.value }))}
            />
          </div>
          <div>
            <Label htmlFor="valor">Valor (opcional)</Label>
            <Input
              id="valor"
              type="number"
              value={novedadForm.valor || ''}
              onChange={(e) => setNovedadForm(prev => ({ ...prev, valor: Number(e.target.value) }))}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancelar
          </Button>
          <Button onClick={onSave}>
            Agregar Novedad
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
