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
      element: 'button[type=\"submit\"]',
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
      element: 'button:has-text(\"Gestionar Aprobación\")',
      popover: {
        title: 'Gestionar Aprobación',
        description: 'Haz clic aquí para aprobar o desaprobar un presupuesto. Solo los usuarios autorizados pueden realizar esta acción.',
        side: 'left'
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
      element: '[data-tutorial=\"vigencia-selector\"]',
      popover: {
        title: 'Selector de Vigencia',
        description: 'Cambia la vigencia fiscal activa. Esto afecta todos los reportes y consultas del sistema.',
        side: 'bottom'
      }
    },
    {
      element: '[data-tutorial=\"user-menu\"]',
      popover: {
        title: 'Menú de Usuario',
        description: 'Accede a tu perfil, configuración y opciones para cerrar sesión.',
        side: 'left'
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
  dashboard: dashboardTutorial
}
