// ── Tipos del módulo Clientes (§3.2 F-Frontend) ───────────────────────────

export type TipoIdentificacion = 'CC' | 'TI' | 'PAS' | 'CE' | 'DNI' | 'RUT' | 'NIT' | 'OTRO'

export type Cliente = {
  id:                    string
  tipo_identificacion:   TipoIdentificacion
  numero_identificacion: string
  nombre:                string
  apellido?:             string
  email?:                string
  telefono?:             string
  direccion?:            string
  municipio_codigo?:     string
  activo:                boolean
  created_at:            string
  updated_at:            string
}

// ── Parámetros de listado ──────────────────────────────────────────────────

export type ListarClientesParams = {
  search?:             string
  tipo_identificacion?: TipoIdentificacion
  activo?:             boolean
  page?:               number
  page_size?:          number
}

// ── DTOs de escritura ──────────────────────────────────────────────────────

export type CrearClienteDto = {
  tipo_identificacion:   TipoIdentificacion
  numero_identificacion: string
  nombre:                string
  apellido?:             string
  email?:                string
  telefono?:             string
  direccion?:            string
  municipio_codigo?:     string
}

export type ActualizarClienteDto = Partial<CrearClienteDto>
