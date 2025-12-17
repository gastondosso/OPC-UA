# Usamos una imagen base ligera de Python
FROM python:3.9-slim

# Instalamos dependencias del sistema necesarias para Snap7 (compilación)
RUN apt-get update && apt-get install -y \
    build-essential \
    libsnap7-dev \
    && rm -rf /var/lib/apt/lists/*

# Directorio de trabajo
WORKDIR /app

# Copiamos requerimientos e instalamos
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos el script del gateway
COPY gateway.py .

# Exponemos el puerto OPC-UA por defecto
EXPOSE 4840

# Comando de inicio
CMD ["python", "gateway.py"]
