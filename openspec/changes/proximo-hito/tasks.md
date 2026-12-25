# Próximo hito (aprobado por Cristo 2026-12-10)

**Hito:** Cerrar el ciclo básico de la app: extracción confiable y probada, corrección manual probada, exportación a Excel por mes, PWA verificada y despliegue en la nube
**Avance estimado del proyecto:** 40 %

> Estado real del código (revisado 2026-12-11): ya existen `PUT /api/manifiestos/{id}` y `GET /api/manifiestos/export/excel` (filtros `desde/hasta/placa/conductor`) en `backend/main.py`, y la PWA se configura en `frontend/vite.config.ts`. Las pruebas viven en `backend/tests/` y se corren desde `backend/` con `python -m pytest tests`. Lo que falta son pruebas y verificación, no reimplementar.

## Tareas
- [x] Suite de fixtures de extracción sobre texto (sin PDFs ni Tesseract): crear `backend/tests/fixtures/` con 3 textos anonimizados `nativo.txt` (texto limpio de PDF), `ocr_ruidoso.txt` (espacios/saltos irregulares típicos de OCR) y `tildes_corruptas.txt` (etiquetas como `EXPEDICI?N`, `AUTORIZACI?N`), cada uno con su `<nombre>.expected.json` (campos esperados de `extract_fields`), y `backend/tests/test_extraccion_fixtures.py` parametrizado sobre los 3. Solo datos inventados (NIT, placas, nombres ficticios). (auto 2026-12-11, qwen)
      Criterio: desde `backend/`, `python -m pytest tests/test_extraccion_fixtures.py -q` termina con 3 casos recogidos y 0 fallos; si un caso destapa una limitación real del extractor, se marca `pytest.mark.xfail(reason=...)` explicando el campo, nunca se borra.
- [x] Pruebas del endpoint de corrección manual existente (`PUT /api/manifiestos/{id}`) en `backend/tests/test_api.py` con `fastapi.testclient.TestClient`, base SQLite temporal y login de prueba: actualizar `valor_total`, comprobar 404 con id inexistente y 401/403 sin sesión. (auto 2026-12-12, sonnet)
      Criterio: desde `backend/`, `python -m pytest tests/test_api.py -q` pasa con ≥ 3 pruebas y el GET posterior devuelve el valor actualizado.
- [ ] Pantalla de edición en el frontend: al abrir un manifiesto en la lista, habilitar los campos vacíos o mal leídos, guardar con el PUT y mostrar toast de éxito/error.
      Criterio: `npm run build` en `frontend/` termina sin errores y existe en `frontend/src/` un componente que llama a `PUT /api/manifiestos/` (`grep -r "method: 'PUT'\|method: \"PUT\"" frontend/src`).
- [ ] Exportación por mes: aceptar `mes=YYYY-MM` en `GET /api/manifiestos/export/excel` (equivale a `desde`/`hasta` del mes) y verificar que el libro tiene hoja de detalle y hoja "Acumulado Mensual"; añadir prueba en `backend/tests/test_api.py`.
      Criterio: prueba `test_export_excel_mes` pasa: abre el xlsx con openpyxl, encuentra ambas hojas y la suma de `valor_total` del detalle coincide con la del acumulado del mes.
- [ ] Verificar la PWA instalable (manifest con nombre, iconos 192/512 y `theme_color`; service worker precacheando el shell) servida desde FastAPI.
      Criterio: tras `npm run build`, existen `frontend/dist/manifest.webmanifest` (o `manifest.json`) con iconos 192 y 512 y `frontend/dist/sw.js`; prueba manual de Cristo: Chrome Android ofrece 'Instalar app'.
