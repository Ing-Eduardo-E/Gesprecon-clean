/**
 * Entidad de Dominio - Empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Single Responsibility: Encapsula lógica de negocio de Empresa
 * - Encapsulation: Estado privado, acceso controlado
 * - Immutability: Métodos retornan nuevas instancias
 * - Business Logic: Toda la lógica de negocio está en la entidad
 */

import type {
  Empresa as IEmpresa,
  TipoEmpresa,
  SectorEmpresa,
  DepartamentoColombia,
  ServicioPublico
} from '../../types/empresa.types'
import { formatISODate } from '@/utils/dateUtils'

/**
 * Clase de entidad Empresa
 * Representa una empresa en el dominio del negocio
 * Contiene lógica de negocio pura sin dependencias externas
 */
export class EmpresaEntity implements IEmpresa {
  // Propiedades readonly para inmutabilidad
  readonly id: string
  readonly nit: string
  readonly nombre: string
  readonly razon_social: string
  readonly tipo: TipoEmpresa
  readonly sector: SectorEmpresa
  readonly activa: boolean
  
  // Ubicación
  readonly departamento: DepartamentoColombia
  readonly ciudad: string
  readonly direccion: string
  readonly codigo_dane_municipio?: string
  
  // Contacto
  readonly telefono: string
  readonly email: string
  
  // Representación legal
  readonly representante_legal?: string
  readonly cargo_representante?: string
  
  // Específico EICE
  readonly servicios?: ServicioPublico[]
  readonly nuid?: string
  readonly nups?: string
  
  // Media
  readonly logotipo?: string | null
  readonly logotipo_url?: string | null
  
  // Metadatos
  readonly created_at: string
  readonly updated_at: string
  
  // Licencias
  readonly fecha_activacion_licencia?: string | null
  readonly fecha_vencimiento_licencia?: string | null
  readonly dias_licencia?: number
  readonly licencia_vigente?: boolean
  readonly dias_restantes_licencia?: number
  readonly estado_licencia?: 'VIGENTE' | 'POR_VENCER' | 'VENCIDA'

  // Configuración de días laborales
  readonly tipo_horario?: string
  readonly dias_laborales?: Record<string, boolean>
  readonly dias_laborales_config?: Record<string, boolean>
  readonly ajustar_pagos_primeros_dias?: boolean
  readonly dia_limite_pago_mes?: number

  /**
   * Constructor privado - Usar factory methods para crear instancias
   */
  private constructor(data: IEmpresa) {
    this.id = data.id
    this.nit = data.nit
    this.nombre = data.nombre
    this.razon_social = data.razon_social
    this.tipo = data.tipo
    this.sector = data.sector
    this.activa = data.activa
    
    // Ubicación
    this.departamento = data.departamento
    this.ciudad = data.ciudad
    this.direccion = data.direccion
    this.codigo_dane_municipio = data.codigo_dane_municipio
    
    // Contacto
    this.telefono = data.telefono
    this.email = data.email
    
    // Representación legal
    this.representante_legal = data.representante_legal
    this.cargo_representante = data.cargo_representante
    
    // Específico EICE
    this.servicios = data.servicios
    this.nuid = data.nuid
    this.nups = data.nups
    
    // Media
    this.logotipo = data.logotipo
    this.logotipo_url = data.logotipo_url
    
    // Metadatos
    this.created_at = data.created_at
    this.updated_at = data.updated_at
    
    // Licencias
    this.fecha_activacion_licencia = data.fecha_activacion_licencia
    this.fecha_vencimiento_licencia = data.fecha_vencimiento_licencia
    this.dias_licencia = data.dias_licencia
    this.licencia_vigente = data.licencia_vigente
    this.dias_restantes_licencia = data.dias_restantes_licencia
    this.estado_licencia = data.estado_licencia
    
    // Configuración de días laborales
    this.tipo_horario = data.tipo_horario
    this.dias_laborales = data.dias_laborales
    this.dias_laborales_config = data.dias_laborales_config
    this.ajustar_pagos_primeros_dias = data.ajustar_pagos_primeros_dias
    this.dia_limite_pago_mes = data.dia_limite_pago_mes
  }

  // ============================================================================
  // FACTORY METHODS
  // ============================================================================

  /**
   * Crear instancia de entidad desde datos de API
   */
  static fromApiData(data: IEmpresa): EmpresaEntity {
    return new EmpresaEntity(data)
  }

  /**
   * Crear instancia de entidad desde objeto plano
   */
  static fromPlainObject(data: IEmpresa): EmpresaEntity {
    return new EmpresaEntity(data)
  }

  // ============================================================================
  // MÉTODOS DE NEGOCIO - Estado y validación
  // ============================================================================

  /**
   * Verificar si la empresa está activa
   */
  isActive(): boolean {
    return this.activa
  }

  /**
   * Verificar si la empresa está inactiva
   */
  isInactive(): boolean {
    return !this.activa
  }

  /**
   * Verificar si es una entidad pública
   */
  isPublica(): boolean {
    return this.tipo === 'PUBLICA'
  }

  /**
   * Verificar si es una empresa privada (EICE)
   */
  isPrivada(): boolean {
    return this.tipo === 'EICE'
  }

  /**
   * Verificar si tiene logo configurado
   */
  hasLogo(): boolean {
    return Boolean(this.logotipo_url && this.logotipo_url.trim() !== '')
  }
  
  /**
   * Obtener URL del logotipo
   */
  getLogoUrl(): string | null {
    return this.logotipo_url || null
  }
  
  /**
   * Verificar si la licencia está vigente
   */
  isLicenciaVigente(): boolean {
    return this.licencia_vigente === true
  }
  
  /**
   * Verificar si la licencia está por vencer (menos de 30 días)
   */
  isLicenciaPorVencer(): boolean {
    return this.estado_licencia === 'POR_VENCER'
  }
  
  /**
   * Verificar si la licencia está vencida
   */
  isLicenciaVencida(): boolean {
    return this.estado_licencia === 'VENCIDA'
  }
  
  /**
   * Obtener días restantes de licencia
   */
  getDiasRestantesLicencia(): number {
    return this.dias_restantes_licencia || 0
  }
  
  /**
   * Obtener fecha de vencimiento de licencia formateada
   */
  getFechaVencimientoLicencia(): string | null {
    if (!this.fecha_vencimiento_licencia) return null
    return formatISODate(this.fecha_vencimiento_licencia)
  }

  // ============================================================================
  // MÉTODOS DE NEGOCIO - Formateo y presentación
  // ============================================================================

  /**
   * Obtener nombre para visualización
   * Prioriza nombre corto sobre razón social
   */
  getDisplayName(): string {
    return this.nombre || this.razon_social
  }

  /**
   * Obtener nombre completo (razón social)
   */
  getFullName(): string {
    return this.razon_social
  }

  /**
   * Formatear NIT con guión y dígito de verificación
   * Ejemplo: 900123456 -> 900.123.456-1
   */
  getFormattedNIT(): string {
    // Si ya tiene formato, retornar como está
    if (this.nit.includes('-')) {
      return this.nit
    }

    // Formato básico sin puntos
    return this.nit
  }

  /**
   * Obtener tipo de empresa legible
   */
  getTipoLabel(): string {
    return this.tipo === 'PUBLICA' ? 'Entidad Pública' : 'Empresa Privada'
  }

  /**
   * Obtener sector legible
   */
  getSectorLabel(): string {
    const labels: Record<SectorEmpresa, string> = {
      EDUCACION: 'Educación',
      SALUD: 'Salud',
      TRANSPORTE: 'Transporte',
      SERVICIOS_PUBLICOS: 'Servicios Públicos',
      GOBIERNO: 'Gobierno',
      OTRO: 'Otro'
    }
    return labels[this.sector] || this.sector
  }

  /**
   * Obtener estado legible
   */
  getEstadoLabel(): string {
    return this.activa ? 'Activa' : 'Inactiva'
  }

  /**
   * Obtener color según estado (para UI)
   */
  getEstadoColor(): 'success' | 'error' {
    return this.activa ? 'success' : 'error'
  }

  /**
   * Obtener iniciales de la empresa para avatar
   * Ejemplo: "Secretaría de Educación" -> "SE"
   */
  getInitials(): string {
    const words = this.nombre.split(' ').filter((w) => w.length > 0)
    if (words.length === 0) return '?'
    if (words.length === 1) return words[0].substring(0, 2).toUpperCase()
    return (words[0][0] + words[1][0]).toUpperCase()
  }

  // ============================================================================
  // MÉTODOS DE NEGOCIO - Validaciones de negocio
  // ============================================================================

  /**
   * Verificar si la empresa puede ser editada
   * Regla de negocio: Solo empresas activas pueden ser editadas
   */
  canBeEdited(): boolean {
    return this.isActive()
  }

  /**
   * Verificar si se pueden gestionar usuarios
   * Regla de negocio: Solo en empresas activas
   */
  canManageUsers(): boolean {
    return this.isActive()
  }

  /**
   * Verificar si se puede subir logo
   * Regla de negocio: Solo en empresas activas
   */
  canUploadLogo(): boolean {
    return this.isActive()
  }

  /**
   * Verificar si es una empresa nueva (creada hace menos de 30 días)
   */
  isNew(): boolean {
    const createdDate = new Date(this.created_at)
    const now = new Date()
    const diffTime = Math.abs(now.getTime() - createdDate.getTime())
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
    return diffDays <= 30
  }

  /**
   * Obtener antigüedad en días
   */
  getAgeInDays(): number {
    const createdDate = new Date(this.created_at)
    const now = new Date()
    const diffTime = Math.abs(now.getTime() - createdDate.getTime())
    return Math.ceil(diffTime / (1000 * 60 * 60 * 24))
  }

  // ============================================================================
  // MÉTODOS DE NEGOCIO - Comparación
  // ============================================================================

  /**
   * Verificar si dos empresas son iguales (por ID)
   */
  equals(other: EmpresaEntity | null | undefined): boolean {
    if (!other) return false
    return this.id === other.id
  }

  /**
   * Verificar si el NIT coincide
   */
  hasNIT(nit: string): boolean {
    return this.nit === nit
  }

  // ============================================================================
  // MÉTODOS DE TRANSFORMACIÓN - Inmutabilidad
  // ============================================================================

  /**
   * Crear una nueva instancia con datos actualizados
   * Mantiene inmutabilidad
   */
  update(updates: Partial<IEmpresa>): EmpresaEntity {
    return new EmpresaEntity({
      ...this,
      ...updates,
      updated_at: new Date().toISOString()
    })
  }

  /**
   * Clonar la entidad
   */
  clone(): EmpresaEntity {
    return new EmpresaEntity({ ...this })
  }

  // ============================================================================
  // SERIALIZACIÓN
  // ============================================================================

  /**
   * Convertir a objeto plano para API
   */
  toPlainObject(): IEmpresa {
    return {
      id: this.id,
      nit: this.nit,
      nombre: this.nombre,
      razon_social: this.razon_social,
      tipo: this.tipo,
      sector: this.sector,
      activa: this.activa,
      departamento: this.departamento,
      ciudad: this.ciudad,
      direccion: this.direccion,
      codigo_dane_municipio: this.codigo_dane_municipio,
      telefono: this.telefono,
      email: this.email,
      representante_legal: this.representante_legal,
      cargo_representante: this.cargo_representante,
      servicios: this.servicios,
      nuid: this.nuid,
      nups: this.nups,
      logotipo: this.logotipo,
      logotipo_url: this.logotipo_url,
      created_at: this.created_at,
      updated_at: this.updated_at,
      fecha_activacion_licencia: this.fecha_activacion_licencia,
      fecha_vencimiento_licencia: this.fecha_vencimiento_licencia,
      dias_licencia: this.dias_licencia,
      licencia_vigente: this.licencia_vigente,
      dias_restantes_licencia: this.dias_restantes_licencia,
      estado_licencia: this.estado_licencia
    }
  }

  /**
   * Convertir a JSON
   */
  toJSON(): IEmpresa {
    return this.toPlainObject()
  }

  /**
   * Representación en string para debugging
   */
  toString(): string {
    return `Empresa(${this.id}): ${this.nombre} [${this.nit}] - ${this.getEstadoLabel()}`
  }
}
