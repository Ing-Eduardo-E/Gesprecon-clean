// Detector de Edge para aplicar estilos específicos
// GESPRECON Edge Browser Detection and Style Fixes

(function() {
  // Detectar Edge
  const isEdge = /Edg\//.test(navigator.userAgent);
  
  if (isEdge) {
    console.log('🔧 GESPRECON: Aplicando correcciones para Microsoft Edge');
    
    // Añadir clase específica para Edge
    document.documentElement.classList.add('browser-edge');
    
    // Función para mejorar backdrop-filter
    function improveBackdrops() {
      const elements = document.querySelectorAll('.backdrop-blur-sm, .backdrop-blur-md, .backdrop-blur-lg');
      elements.forEach(element => {
        const computedStyle = getComputedStyle(element);
        if (!computedStyle.backdropFilter || computedStyle.backdropFilter === 'none') {
          element.style.backgroundColor = 'rgba(255, 255, 255, 0.95)';
          element.style.border = '1px solid rgba(255, 255, 255, 0.2)';
        }
      });
    }
    
    // Función para mejorar gradientes
    function improveGradients() {
      const elements = document.querySelectorAll('[class*="gradient"]');
      elements.forEach(element => {
        element.style.webkitBackgroundClip = 'border-box';
        element.style.backgroundClip = 'border-box';
      });
    }
    
    // Función para aplicar fallbacks de color
    function applyColorFallbacks() {
      const root = document.documentElement;
      
      // Fallbacks para variables CSS personalizadas
      const colorMappings = {
        '--gesprecon-primary-50': '#eff6ff',
        '--gesprecon-primary-100': '#dbeafe',
        '--gesprecon-primary-500': '#3b82f6',
        '--gesprecon-primary-600': '#2563eb',
        '--gesprecon-primary-700': '#1d4ed8',
        '--gesprecon-neutral-50': '#f8fafc',
        '--gesprecon-neutral-100': '#f1f5f9',
        '--gesprecon-neutral-200': '#e2e8f0',
        '--gesprecon-neutral-500': '#64748b',
        '--gesprecon-neutral-900': '#0f172a'
      };
      
      Object.entries(colorMappings).forEach(([property, value]) => {
        root.style.setProperty(property, value);
      });
    }
    
    // Aplicar mejoras cuando el DOM esté listo
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', function() {
        applyColorFallbacks();
        improveBackdrops();
        improveGradients();
      });
    } else {
      applyColorFallbacks();
      improveBackdrops();
      improveGradients();
    }
    
    // Observer para aplicar mejoras a elementos dinámicos
    function startObserver() {
      if (document.body) {
        const observer = new MutationObserver(function(mutations) {
          let shouldUpdate = false;
          mutations.forEach(function(mutation) {
            if (mutation.type === 'childList' && mutation.addedNodes.length > 0) {
              shouldUpdate = true;
            }
          });
          
          if (shouldUpdate) {
            setTimeout(() => {
              improveBackdrops();
              improveGradients();
            }, 100);
          }
        });
        
        observer.observe(document.body, {
          childList: true,
          subtree: true
        });
      } else {
        // Si document.body no existe aún, intentar de nuevo después
        setTimeout(startObserver, 50);
      }
    }
    
    // Iniciar el observer
    startObserver();
    
    console.log('✅ GESPRECON: Correcciones para Edge aplicadas exitosamente');
  }
})();