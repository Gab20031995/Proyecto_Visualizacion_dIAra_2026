FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Los datos de ejemplo y los usuarios se crean al ARRANCAR (arranque.sh), con las claves del despliegue.
# Las pruebas de usuario no envían correos reales: sin SMTP_* quedan en modo simulado.
ENV PORT=8080
EXPOSE 8080
CMD ["sh", "arranque.sh"]
