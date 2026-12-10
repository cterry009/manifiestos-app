# Próximo hito (aprobado por Cristo 2026-12-10)

**Hito:** Cerrar el ciclo básico de la app: extracción confiable y probada, corrección manual, exportación a Excel, PWA instalable y despliegue en la nube
**Avance estimado del proyecto:** 40 %

## Tareas
- [ ] Crear suite de pruebas de la extracción: carpeta tests/fixtures con 3 PDFs reales anonimizados (1 texto nativo, 1 escaneado, 1 con tildes corruptas) y tests/test_extraccion.py que valide los 10 campos RNDC + SOAT contra un JSON esperado por fixture
      Criterio: `pytest tests/test_extraccion.py -q` pasa con 3/3 casos en verde y el job de pytest en .github/workflows/ci.yml queda en verde
- [ ] Endpoint de corrección manual: PUT /api/manifiestos/{id} que reciba los campos editables, revalide tipos/fechas y devuelva el manifiesto actualizado, más su prueba en tests/test_api.py
      Criterio: `pytest tests/test_api.py -q` en verde y `curl -X PUT localhost:8000/api/manifiestos/1 -d '{"valor_total":1500000}'` devuelve 200 con el campo actualizado al recargar GET
- [ ] Pantalla de edición en el frontend: al abrir un manifiesto en la lista, habilitar los campos vacíos o mal leídos, guardar con el nuevo PUT y mostrar toast de éxito/error
      Criterio: `npm run build` en frontend/ termina sin errores y en el navegador se puede corregir un campo vacío de un manifiesto y persiste tras F5
- [ ] Exportación a Excel: GET /api/manifiestos/export.xlsx?mes=YYYY-MM con openpyxl, una hoja de detalle y una hoja de acumulado mensual, más botón 'Exportar' en el Dashboard
      Criterio: `curl -o out.xlsx 'localhost:8000/api/manifiestos/export.xlsx?mes=2026-12'` descarga un .xlsx que abre con las columnas esperadas y el total del mes cuadra con el dashboard
- [ ] Dejar la PWA instalable: manifest.json (nombre, iconos 192/512, theme_color), service worker con precache del shell y meta tags en index.html, servidos desde FastAPI
      Criterio: En Chrome Android aparece 'Instalar app' y la app abre en standalone desde el ícono; `npx lighthouse <url> --only-categories=pwa` no marca el ítem de manifest como fallante
