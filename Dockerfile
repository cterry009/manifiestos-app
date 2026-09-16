# --- Etapa 1: build del frontend ---
FROM node:20-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- Etapa 2: backend + estáticos ---
FROM python:3.12-slim
WORKDIR /app

# tesseract-ocr-spa incluye el binario y el modelo de idioma español para el
# respaldo de OCR en PDFs escaneados; no necesita TESSDATA_PREFIX porque el
# paquete lo instala en la ruta estándar del sistema.
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-spa \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./
COPY --from=frontend-build /app/frontend/dist ./static

ENV MANIFIESTOS_DB_PATH=/app/data/manifiestos.db
VOLUME ["/app/data"]

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
