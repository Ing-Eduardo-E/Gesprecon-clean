# 🏛️ GESPRECON

**Sistema de Gestión Presupuestal y Contable para Entidades Públicas Colombianas**

[![Django](https://img.shields.io/badge/Django-5.2.5-green.svg)](https://www.djangoproject.com/)
[![React](https://img.shields.io/badge/React-19.2.0-blue.svg)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9.3-blue.svg)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

---

## 📋 Descripción

GESPRECON es un sistema integral de gestión presupuestal y contable diseñado específicamente para entidades públicas colombianas. Implementa la normativa del Ministerio de Hacienda y Crédito Público de Colombia para la gestión de presupuestos, ejecución presupuestal y contabilidad pública.

### Características Principales

- ✅ **Multi-tenant**: Gestión de múltiples empresas/entidades desde una sola instalación
- ✅ **Ciclo Presupuestal Completo**: CDP → RP → OP → PP
- ✅ **Gestión de Ingresos**: Proyectados → Reconocidos → Recaudados
- ✅ **Autenticación JWT**: Sistema seguro de autenticación con recuperación de contraseña
- ✅ **15 Roles Jerárquicos**: Sistema completo de permisos y roles
- ✅ **Catálogos Presupuestales**: CCPET e EICE (Gastos e Ingresos)
- ✅ **Arquitectura Limpia**: DDD + Clean Architecture
- ✅ **Diseño Moderno**: UI con Glassmorphism y componentes shadcn/ui

---

## 🏗️ Arquitectura

### Stack Tecnológico

#### Backend

- **Framework**: Django 5.2.5 + Django REST Framework 3.16.1
- **Base de Datos**: PostgreSQL (producción) / SQLite (desarrollo)
- **Autenticación**: JWT (djangorestframework-simplejwt 5.3.0)
- **Documentación API**: drf-spectacular 0.28.0 + drf-yasg 1.21.11
- **Arquitectura**: Domain Driven Design (DDD) + Clean Architecture

#### Frontend

- **Framework**: React 19.2.0 + TypeScript 5.9.3
- **Build Tool**: Vite 7.2.2
- **UI Framework**: TailwindCSS 4.1.17 + shadcn/ui (Radix UI)
- **Routing**: React Router 7.9.6
- **Estado**: TanStack Query 5.90.10
- **HTTP Client**: Axios 1.13.2
- **Forms**: React Hook Form 7.66.1 + Zod 4.1.12

---

## 🎯 Módulos Implementados

### Completados (100%)
1. 🔐 **Autenticación** - JWT + Recuperación de contraseña por email
2. 👥 **Gestión de Usuarios y Roles** - 15 roles jerárquicos
3. 🏢 **Empresas y Vigencias Fiscales** - Sistema multi-tenant
4. 📊 **Catálogos Presupuestales** - CCPET/EICE (4 tablas)
5. 🌳 **Rubros Presupuestales** - Estructura jerárquica
6. 📄 **CDP** - Certificados de Disponibilidad Presupuestal
7. 📝 **RP** - Registros Presupuestales con cronogramas
8. 💰 **OP** - Obligaciones Presupuestales
9. 💳 **Beneficiarios** - Gestión de terceros

### En Desarrollo (70-90%)
10. 💸 **PP** - Pagos Presupuestales (80%)
11. 💵 **Ingresos Presupuestales** - Proyectados/Reconocidos/Recaudados (90%)

### Planificados
12. 📗 **Contabilidad** - Módulo contable (diseño completo)
13. 💼 **Nómina** - Gestión de nómina
14. 📋 **Contratación** - Gestión de contratos

---

## 🚀 Inicio Rápido

### Prerrequisitos

- Python 3.11+
- Node.js 18+
- PostgreSQL 14+ (producción) o SQLite (desarrollo)
- Git

### Instalación

#### 1. Clonar el repositorio
```bash
git clone https://github.com/Ing-Eduardo-E/Gesprecon.git
cd Gesprecon
```

#### 2. Configurar Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
python manage.py migrate
python manage.py crear_roles_sistema
python manage.py crear_superadmin
python manage.py runserver
```

#### 3. Configurar Frontend
```bash
cd frontend
pnpm install
pnpm dev
```

#### 4. Acceder a la aplicación
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000/api/
- **Swagger Docs**: http://localhost:8000/api/schema/swagger-ui/
- **Admin Django**: http://localhost:8000/admin/

---

## 📚 Documentación

Para más información, consulta la documentación completa en:

- 📖 [Guía de Instalación](docs/INSTALLATION.md)
- 🔧 [Guía de Desarrollo](docs/DEVELOPER_GUIDE.md)
- 📘 [Documentación de API](docs/API_DOCS.md)
- 🎨 [Guía de Diseño](docs/DESIGN_GUIDE.md)

---

## 🔐 Configuración de Variables de Entorno

### Backend (.env)
```env
SECRET_KEY=tu-secret-key-aqui
DEBUG=True
DATABASE_URL=postgresql://user:password@localhost:5432/gesprecon
CORS_ALLOWED_ORIGINS=http://localhost:5173
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=tu-email@gmail.com
EMAIL_HOST_PASSWORD=tu-password
```

### Frontend (.env)
```env
VITE_API_URL=http://localhost:8000
```

---

## 🧪 Testing

### Backend
```bash
cd backend
python manage.py test
```

### Frontend
```bash
cd frontend
pnpm test
pnpm test:e2e
```

---

## 🤝 Contribuir

Las contribuciones son bienvenidas. Por favor lee [CONTRIBUTING.md](CONTRIBUTING.md) para más detalles.

1. Fork el proyecto
2. Crea tu rama de feature (\git checkout -b feature/AmazingFeature\)
3. Commit tus cambios (\git commit -m 'Add some AmazingFeature'\)
4. Push a la rama (\git push origin feature/AmazingFeature\)
5. Abre un Pull Request

---

## 📝 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para más detalles.

---

## 👥 Autores

- **Eduardo E.** - *Desarrollo Inicial* - [Ing-Eduardo-E](https://github.com/Ing-Eduardo-E)

---

## 🙏 Agradecimientos

- Ministerio de Hacienda y Crédito Público de Colombia por la normativa
- Comunidad de Django y React
- Todos los contribuidores del proyecto

---

## 📞 Contacto

- **Proyecto**: [https://github.com/Ing-Eduardo-E/Gesprecon](https://github.com/Ing-Eduardo-E/Gesprecon)
- **Issues**: [https://github.com/Ing-Eduardo-E/Gesprecon/issues](https://github.com/Ing-Eduardo-E/Gesprecon/issues)

---

**Hecho con ❤️ para las entidades públicas colombianas**
