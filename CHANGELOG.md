# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Sin publicar]

### Agregado
- Documentación: `docs/ARQUITECTURA.md`, `docs/INSTALACION.md` y página de presentación `docs/index.html`.
- Pruebas del extractor (`backend/tests/`, 16 casos) y CI en GitHub Actions (pruebas del backend, lint y build del frontend).
- `.env.example` con todas las variables de configuración, y licencia MIT.

### Cambiado
- El README queda como resumen; la instalación, el despliegue y la configuración de WhatsApp pasan a `docs/INSTALACION.md`.

## [0.1.0] - 2026-09-16

### Agregado
- Subida de manifiestos en PDF o foto y extracción automática de campos (RNDC), con OCR y corrección de orientación.
- Dashboard con acumulado mensual, edición manual de campos y detección de duplicados.
- Exportación a Excel (detalle y acumulado mensual).
- Login por sesión con cookie httponly y usuario administrador inicial.
- Alertas de vencimiento de SOAT y bot de WhatsApp opcional.
- PWA instalable y despliegue en un solo contenedor Docker (Fly.io).
