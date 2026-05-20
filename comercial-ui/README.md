# comercial-ui

SPA independiente del módulo comercial de **Gesprecon**.  
Stack: React 19 · TypeScript 5.9 · Vite 7 · TanStack Query 5 · Zustand 5 · TailwindCSS 4 · shadcn/ui.

---

## Desarrollo local

### Prerrequisitos

- Node.js ≥ 22 y pnpm ≥ 9
- Backend Gesprecon corriendo en `http://localhost:8000`

### Quick start

```bash
# 1. Copiar variables de entorno
cp .env.example .env.local
# Editar VITE_API_URL si el backend no está en localhost:8000

# 2. Instalar dependencias
pnpm install

# 3. Iniciar servidor de desarrollo (puerto 5174)
pnpm dev
```

La app queda disponible en <http://localhost:5174>.  
El proxy de Vite reenvía `/v1/*` → `localhost:8000/api/*` (sin CORS).

---

## Variables de entorno

| Variable | Valor por defecto | Descripción |
|----------|------------------|-------------|
| `VITE_API_URL` | `http://localhost:8000/api` | Base URL de la API |
| `VITE_APP_NAME` | `GESPRECON` | Nombre de la aplicación |
| `VITE_APP_VERSION` | `0.1.0` | Versión visible en UI |
| `VITE_ENV` | `development` | Entorno (`development` / `production`) |
| `VITE_IAM_URL` | `http://localhost:8000/api` | URL del servicio IAM |

---

## Scripts

```bash
pnpm dev           # Servidor de desarrollo
pnpm build         # Build de producción en dist/
pnpm build:check   # TypeScript check + build
pnpm preview       # Preview del build local
pnpm lint          # ESLint
pnpm lint:fix      # ESLint con auto-fix
pnpm format        # Prettier
pnpm test          # Vitest watch
pnpm test:run      # Vitest una sola vez
pnpm test:coverage # Cobertura
pnpm test:e2e      # Playwright E2E
```

---

## Build Docker

```bash
# Build de imagen
docker build \
  --build-arg VITE_API_URL=/api \
  --build-arg VITE_APP_VERSION=1.2.3 \
  -t ghcr.io/gesprecon/comercial-ui:1.2.3 .

# Tag latest
docker tag ghcr.io/gesprecon/comercial-ui:1.2.3 \
           ghcr.io/gesprecon/comercial-ui:latest

# Push
docker push ghcr.io/gesprecon/comercial-ui:1.2.3
docker push ghcr.io/gesprecon/comercial-ui:latest
```

---

## Despliegue con Traefik

### docker-compose.prod.yml (fragmento)

```yaml
services:
  comercial-ui:
    image: ghcr.io/gesprecon/comercial-ui:${VERSION:-latest}
    restart: unless-stopped
    networks:
      - traefik-public
    labels:
      - "traefik.enable=true"
      # Router HTTPS
      - "traefik.http.routers.comercial-ui.rule=Host(`comercial.gesprecon.co`)"
      - "traefik.http.routers.comercial-ui.entrypoints=websecure"
      - "traefik.http.routers.comercial-ui.tls.certresolver=letsencrypt"
      # Servicio interno
      - "traefik.http.services.comercial-ui.loadbalancer.server.port=80"
      # Headers de seguridad
      - "traefik.http.middlewares.comercial-ui-headers.headers.stsSeconds=31536000"
      - "traefik.http.middlewares.comercial-ui-headers.headers.stsIncludeSubdomains=true"
      - "traefik.http.middlewares.comercial-ui-headers.headers.forceSTSHeader=true"
      - "traefik.http.routers.comercial-ui.middlewares=comercial-ui-headers"

networks:
  traefik-public:
    external: true
```

Desplegar:

```bash
VERSION=1.2.3 docker compose -f docker-compose.prod.yml up -d comercial-ui
```

---

## Rollback

### Opción A — revertir a tag anterior (recomendado)

```bash
# Identificar el tag anterior estable
docker images ghcr.io/gesprecon/comercial-ui --format "{{.Tag}}: {{.CreatedAt}}"

# Volver a la versión anterior (ej: 1.1.0)
VERSION=1.1.0 docker compose -f docker-compose.prod.yml up -d comercial-ui

# Verificar que el contenedor levantó correctamente
docker compose -f docker-compose.prod.yml ps comercial-ui
```

### Opción B — rollback de urgencia con imagen local

```bash
# Re-tag de la imagen anterior como latest
docker tag ghcr.io/gesprecon/comercial-ui:1.1.0 ghcr.io/gesprecon/comercial-ui:latest

# Recrear el servicio
docker compose -f docker-compose.prod.yml up -d --force-recreate comercial-ui
```

### Verificación post-rollback

```bash
# Health check
curl -sf https://comercial.gesprecon.co/health

# Ver logs en tiempo real
docker compose -f docker-compose.prod.yml logs -f --tail=50 comercial-ui
```

---

## Estructura del proyecto

```
src/
├── app/
│   ├── providers/       # QueryProvider, ErrorBoundary, Providers
│   └── routes.tsx       # createBrowserRouter con React.lazy
├── modules/
│   ├── clientes/        # Módulo completo: types, schemas, services, hooks, components, pages
│   ├── dashboard/       # Página de inicio
│   ├── facturas/        # Facturación (en construcción)
│   ├── recaudos/        # Recaudos (en construcción)
│   └── suscriptores/    # Suscriptores (en construcción)
├── shared/
│   ├── api/             # Axios + 6 interceptores
│   ├── components/      # Layout, Sidebar, Header, LoadingFallback
│   ├── hooks/           # usePermiso
│   ├── lib/             # cn, logger, format
│   └── stores/          # Zustand: auth, tenant, filtros, wizard
└── types/               # PaginatedResponse, ProblemDetails, Money, PermisoKey…
```

---

## Convenciones

- Prohibido `any` / `as any` — usar `unknown` + type guards
- Prohibido `enum` — usar union types
- `logger.*` en lugar de `console.*` (silenciado en producción)
- Solo `Decimal` en cálculos monetarios (backend — el frontend solo formatea)
- Sin lógica de negocio en componentes React — usar hooks y servicios
