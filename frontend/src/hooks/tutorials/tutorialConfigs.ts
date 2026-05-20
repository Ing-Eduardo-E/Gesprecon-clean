/**
 * Configuraciones de tutoriales predefinidos para GESPRECON
 */

import type { TutorialConfig } from './useTutorial'

/**
 * Tutorial para la página de Login
 */
export const loginTutorial: TutorialConfig = {
  tutorialId: 'login_form',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: '#email',
      popover: {
        title: 'Correo Electrónico',
        description: 'Ingresa tu correo electrónico institucional. Este será tu nombre de usuario para acceder al sistema.',
        side: 'bottom',
        align: 'start'
      }
    },
    {
      element: '#password',
      popover: {
        title: 'Contraseña',
        description: 'Ingresa tu contraseña. Si es tu primer acceso, usa la contraseña temporal que recibiste por correo.',
        side: 'bottom',
        align: 'start'
      }
    },
    {
      element: 'button[type="submit"]',
      popover: {
        title: 'Iniciar Sesión',
        description: 'Haz clic aquí para acceder al sistema. Asegúrate de que tus credenciales sean correctas.',
        side: 'top',
        align: 'center'
      }
    }
  ]
}

/**
 * Tutorial para la página de Aprobaciones Presupuestales
 */
export const aprobacionesPresupuestalesTutorial: TutorialConfig = {
  tutorialId: 'aprobaciones_presupuestales',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: 'h1',
      popover: {
        title: '¡Bienvenido a Aprobaciones Presupuestales!',
        description: 'Aquí puedes aprobar o desaprobar presupuestos de ingresos y gastos para controlar las modificaciones.',
        side: 'bottom'
      }
    },
    {
      element: '.grid',
      popover: {
        title: 'Estado Actual',
        description: 'Estas tarjetas muestran el estado actual de los presupuestos. Verde significa aprobado (bloqueado), amarillo significa borrador (modificable).',
        side: 'bottom'
      }
    }
  ]
}

/**
 * Tutorial para formularios de CDP
 */
export const cdpTutorial: TutorialConfig = {
  tutorialId: 'formulario_cdp',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: '#beneficiario',
      popover: {
        title: 'Beneficiario',
        description: 'Selecciona el beneficiario del CDP. Puedes buscar por nombre, documento o NIT.',
        side: 'bottom'
      }
    },
    {
      element: '#objeto',
      popover: {
        title: 'Objeto del CDP',
        description: 'Describe detalladamente el objeto o concepto del Certificado de Disponibilidad Presupuestal.',
        side: 'bottom'
      }
    },
    {
      element: '#valor',
      popover: {
        title: 'Valor Total',
        description: 'Ingresa el valor total del CDP. El sistema verificará que haya disponibilidad presupuestal.',
        side: 'bottom'
      }
    }
  ]
}

/**
 * Tutorial para el Dashboard principal
 */
export const dashboardTutorial: TutorialConfig = {
  tutorialId: 'dashboard_principal',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: 'nav',
      popover: {
        title: 'Menú de Navegación',
        description: 'Desde aquí puedes acceder a todos los módulos del sistema según tus permisos.',
        side: 'right'
      }
    },
    {
      element: '[data-tutorial="vigencia-selector"]',
      popover: {
        title: 'Selector de Vigencia',
        description: 'Cambia la vigencia fiscal activa. Esto afecta todos los reportes y consultas del sistema.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="user-menu"]',
      popover: {
        title: 'Menú de Usuario',
        description: 'Accede a tu perfil, configuración y opciones para cerrar sesión.',
        side: 'left'
      }
    }
  ]
}

/**
 * Tutorial para la página de Rubros Presupuestales
 */
export const rubrosPresupuestalesTutorial: TutorialConfig = {
  tutorialId: 'rubros_presupuestales_page',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: 'h1',
      popover: {
        title: '¡Bienvenido a Rubros Presupuestales!',
        description: 'Aquí puedes crear y gestionar los rubros de ingresos y gastos de tu presupuesto según la clasificación CCPET.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="resumen-presupuestal"]',
      popover: {
        title: 'Resumen Presupuestal',
        description: 'Visualiza el resumen general de tu presupuesto: ingresos, gastos y balance fiscal.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="card-ingresos"]',
      popover: {
        title: 'Rubros de Ingresos',
        description: 'Haz clic aquí para gestionar los rubros de ingresos. Puedes crear rubros manualmente o importarlos desde CSV.',
        side: 'right'
      }
    },
    {
      element: '[data-tutorial="card-gastos"]',
      popover: {
        title: 'Rubros de Gastos',
        description: 'Haz clic aquí para gestionar los rubros de gastos. Incluye funcionamiento e inversión.',
        side: 'left'
      }
    },
    {
      element: '[data-tutorial="aprobar-presupuesto"]',
      popover: {
        title: 'Aprobación del Presupuesto',
        description: 'Una vez creados todos los rubros, debes aprobar el presupuesto. Esto bloqueará los rubros y permitirá crear CDPs.',
        side: 'top'
      }
    }
  ]
}

/**
 * Tutorial para el formulario de Importación de Rubros
 */
export const importacionRubrosTutorial: TutorialConfig = {
  tutorialId: 'importacion_rubros_csv',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: '[data-tutorial="tab-csv"]',
      popover: {
        title: 'Modo de Importación CSV',
        description: 'Estás en el modo de importación masiva. Puedes cargar cientos de rubros desde un archivo Excel o CSV.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="descargar-plantilla"]',
      popover: {
        title: 'Descarga la Plantilla',
        description: 'Primero descarga la plantilla Excel con el formato correcto. Incluye todas las columnas necesarias.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="subir-archivo"]',
      popover: {
        title: 'Sube tu Archivo',
        description: 'Arrastra tu archivo Excel/CSV aquí o haz clic para seleccionarlo. El sistema validará el formato automáticamente.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="validar-datos"]',
      popover: {
        title: 'Validación de Datos',
        description: 'El sistema verificará la estructura jerárquica, códigos duplicados y cuentas contables. Revisa los errores antes de importar.',
        side: 'top'
      }
    },
    {
      element: '[data-tutorial="importar-btn"]',
      popover: {
        title: 'Importar Rubros',
        description: 'Si no hay errores, haz clic aquí para importar todos los rubros al sistema.',
        side: 'top'
      }
    }
  ]
}

/**
 * Tutorial para la Tabla de Rubros
 */
export const tablaRubrosTutorial: TutorialConfig = {
  tutorialId: 'tabla_rubros_gestion',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: '[data-tutorial="btn-crear-rubro"]',
      popover: {
        title: 'Crear Rubro Individual',
        description: 'Haz clic aquí para crear un rubro manualmente. Puedes crear rubros agregadores (A) o cuentas finales (C).',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-importar-csv"]',
      popover: {
        title: 'Importar desde CSV',
        description: 'Importa múltiples rubros desde un archivo Excel o CSV. Ideal para presupuestos complejos.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="tabla-rubros"]',
      popover: {
        title: 'Tabla de Rubros',
        description: 'Visualiza todos los rubros creados. Los rubros tipo A (agregadores) agrupan rubros tipo C (cuentas finales).',
        side: 'top'
      }
    },
    {
      element: '[data-tutorial="buscar-rubros"]',
      popover: {
        title: 'Buscar y Filtrar',
        description: 'Usa el buscador para encontrar rubros por código o nombre. Puedes filtrar por tipo (A/C) y estado.',
        side: 'bottom'
      }
    }
  ]
}

/**
 * Tutorial para el formulario de Gestión de Rubros
 */
export const gestionRubrosFormTutorial: TutorialConfig = {
  tutorialId: 'gestion_rubros_form',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: '[data-tutorial="header-gestion"]',
      popover: {
        title: 'Gestión de Rubros',
        description: 'Aquí puedes crear, editar y administrar los rubros presupuestales. Los rubros son las partidas que componen tu presupuesto.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-nuevo-rubro"]',
      popover: {
        title: 'Crear Nuevo Rubro',
        description: 'Haz clic aquí para crear un rubro individual. Deberás especificar código, nombre, tipo (A o C) y valor inicial.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="tabla-rubros"]',
      popover: {
        title: 'Listado de Rubros',
        description: 'Esta tabla muestra todos los rubros creados con su estructura jerárquica. Los rubros tipo A son agregadores y los tipo C son cuentas finales.',
        side: 'top'
      }
    }
  ]
}

/**
 * Tutorial para la página de Gestión de Deudores
 */
export const deudoresTutorial: TutorialConfig = {
  tutorialId: 'deudores_page',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: '[data-tutorial="header-deudores"]',
      popover: {
        title: 'Gestión de Deudores',
        description: 'Esta página te permite administrar todos los terceros y suscriptores que tienen obligaciones con la entidad. Puedes registrarlos, importarlos masivamente y llevar control de su estado.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-exportar"]',
      popover: {
        title: 'Exportar a Excel',
        description: 'Descarga todos los deudores filtrados en un archivo Excel. Útil para análisis externos o respaldos.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-importar"]',
      popover: {
        title: 'Importar desde Excel',
        description: 'Carga masiva de deudores desde un archivo Excel. Descarga primero la plantilla para conocer el formato requerido.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-nuevo-deudor"]',
      popover: {
        title: 'Nuevo Deudor',
        description: 'Registra un deudor individual con todos sus datos: identificación, nombre, tipo, contacto y ubicación.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="busqueda"]',
      popover: {
        title: 'Búsqueda Rápida',
        description: 'Busca deudores por nombre, número de documento o código de cliente. La búsqueda es instantánea.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="filtro-tipo"]',
      popover: {
        title: 'Filtrar por Tipo',
        description: 'Filtra deudores según su categoría: Natural, Jurídica, Entidad Pública, Suscriptor, etc.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="filtro-estado"]',
      popover: {
        title: 'Filtrar por Estado',
        description: 'Filtra por estado: Activo, Inactivo, Suspendido o En Cobro Coactivo.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-filtrar"]',
      popover: {
        title: 'Aplicar Filtros',
        description: 'Haz clic aquí para aplicar los filtros seleccionados y actualizar la tabla de resultados.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-refrescar"]',
      popover: {
        title: 'Refrescar Datos',
        description: 'Recarga la información desde el servidor para obtener los datos más recientes.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="tabla-deudores"]',
      popover: {
        title: 'Lista de Deudores',
        description: 'Aquí se muestran todos los deudores con su información principal: identificación, nombre, tipo, contacto y estado.',
        side: 'top'
      }
    },
    {
      element: '[data-tutorial="acciones-deudor"]',
      popover: {
        title: 'Acciones',
        description: 'Menú de opciones para cada deudor: Ver detalles completos, Editar información o Eliminar registro.',
        side: 'left'
      }
    },
    {
      element: '[data-tutorial="paginacion"]',
      popover: {
        title: 'Navegación por Páginas',
        description: 'Si tienes muchos registros, usa estos botones para navegar entre páginas. Se muestran 25 deudores por página.',
        side: 'top'
      }
    }
  ]
}

/**
 * Tutorial para la página de Ingresos Presupuestales
 */
export const ingresosTutorial: TutorialConfig = {
  tutorialId: 'ingresos_page',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: '[data-tutorial="header-ingresos"]',
      popover: {
        title: 'Ingresos Presupuestales',
        description: 'Módulo completo para gestionar el ciclo de ingresos: Proyección → Reconocimiento → Recaudo. Controla todo el proceso desde la planificación hasta el efectivo ingreso de recursos.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="tabs-ingresos"]',
      popover: {
        title: 'Navegación por Secciones',
        description: 'Usa estas pestañas para acceder a cada etapa: Resumen general, Proyecciones presupuestales, Reconocimientos de causación, Recaudos efectivos y estado de Cartera.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="estadisticas"]',
      popover: {
        title: 'Indicadores Clave',
        description: 'Visualiza en tiempo real: presupuesto proyectado, total reconocido con porcentaje de ejecución, recaudos efectivos y cartera pendiente con documentos vencidos.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-reconocer"]',
      popover: {
        title: 'Reconocer Ingreso',
        description: 'Registra la causación de un ingreso (documento REC). Asocia el ingreso a un deudor, rubro presupuestal y genera el documento contable correspondiente.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-recaudar"]',
      popover: {
        title: 'Registrar Recaudo',
        description: 'Registra el ingreso efectivo de dinero (documento RCA). Puede ser total o parcial, y se asocia a reconocimientos previos o ser independiente.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-ver-cartera"]',
      popover: {
        title: 'Ver Cartera',
        description: 'Accede al análisis detallado de cartera: documentos pendientes, vencidos, aging y gestión de cobro.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-sincronizar"]',
      popover: {
        title: 'Sincronizar Rubros',
        description: 'Importa automáticamente los rubros de ingresos aprobados del presupuesto hacia las proyecciones. Mantiene actualizado el PAC de ingresos.',
        side: 'left'
      }
    },
    {
      element: '[data-tutorial="tabla-reconocimientos"]',
      popover: {
        title: 'Reconocimientos Recientes',
        description: 'Lista los últimos reconocimientos registrados. Desde aquí puedes ver detalles, registrar recaudos, modificar o anular documentos.',
        side: 'top'
      }
    },
    {
      element: '[data-tutorial="tab-proyecciones"]',
      popover: {
        title: 'Proyecciones',
        description: 'Pestaña de proyecciones: visualiza el presupuesto de ingresos por rubro con valores proyectados, reconocidos y recaudados. Permite ajustes al PAC.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="tab-reconocimientos"]',
      popover: {
        title: 'Reconocimientos',
        description: 'Pestaña de reconocimientos: todos los documentos REC generados. Gestiona causaciones, modificaciones y anulaciones.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="tab-recaudos"]',
      popover: {
        title: 'Recaudos',
        description: 'Pestaña de recaudos: todos los ingresos efectivos registrados (RCA). Incluye conciliación bancaria y generación de reportes.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="tab-cartera"]',
      popover: {
        title: 'Cartera',
        description: 'Pestaña de cartera: análisis aging, indicadores de gestión, documentos vencidos y herramientas de seguimiento de cobro.',
        side: 'bottom'
      }
    }
  ]
}

/**
 * Tutorial para la página de Lista de CDPs
 */
export const listaCDPTutorial: TutorialConfig = {
  tutorialId: 'lista_cdp_page',
  showProgress: true,
  allowClose: true,
  steps: [
    {
      element: '[data-tutorial="header-cdp"]',
      popover: {
        title: 'Lista de CDPs',
        description: 'Visualiza y gestiona todos los Certificados de Disponibilidad Presupuestal de tu empresa. Los CDPs autorizan compromisos presupuestales antes de contratar.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-nuevo-cdp"]',
      popover: {
        title: 'Crear Nuevo CDP',
        description: 'Registra un nuevo Certificado de Disponibilidad Presupuestal. Selecciona rubros, asigna valores y genera el documento oficial.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-importar-cdp"]',
      popover: {
        title: 'Importar CDPs',
        description: 'Carga músltiples CDPs desde un archivo CSV. Ideal para migraciones o carga masiva de datos históricos.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="btn-cerrar-cdp"]',
      popover: {
        title: 'Cerrar Vista',
        description: 'Cierra esta vista y regresa al dashboard principal.',
        side: 'left'
      }
    },
    {
      element: '[data-tutorial="busqueda-cdp"]',
      popover: {
        title: 'Búsqueda Rápida',
        description: 'Busca CDPs por número, objeto del gasto, elaborado por o código de rubro. La búsqueda es instantánea y busca en todos los campos.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="filtro-estado-cdp"]',
      popover: {
        title: 'Filtrar por Estado',
        description: 'Filtra los CDPs por su estado: Activo, Anulado, Parcialmente Ejecutado, Totalmente Ejecutado, etc.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="page-size-cdp"]',
      popover: {
        title: 'Registros por Página',
        description: 'Selecciona cuántos CDPs ver por página: 10, 20, 50 o 100. Útil para listas grandes.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="estadisticas-cdp"]',
      popover: {
        title: 'Estadísticas Rápidas',
        description: 'Visualiza indicadores clave: total de CDPs, valor total certificado, ejecutado y disponible. Actualizados en tiempo real.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial="tabla-cdp"]',
      popover: {
        title: 'Tabla de CDPs',
        description: 'Lista completa de CDPs con número, fecha, objeto, valor y estado. Usa las acciones para ver detalles, editar o anular.',
        side: 'top'
      }
    }
  ]
}

/**
 * Exportar todos los tutoriales
 */
export const tutorialConfigs = {
  login: loginTutorial,
  aprobacionesPresupuestales: aprobacionesPresupuestalesTutorial,
  cdp: cdpTutorial,
  dashboard: dashboardTutorial,
  rubrosPresupuestales: rubrosPresupuestalesTutorial,
  importacionRubros: importacionRubrosTutorial,
  tablaRubros: tablaRubrosTutorial,
  gestionRubrosForm: gestionRubrosFormTutorial,
  deudores: deudoresTutorial,
  ingresos: ingresosTutorial,
  listaCDP: listaCDPTutorial
}
