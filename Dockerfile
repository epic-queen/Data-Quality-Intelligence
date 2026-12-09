FROM python:3.12-slim
WORKDIR /app
COPY . /app
RUN mkdir -p /app/instance/uploads && useradd -r -u 10001 dqi && chown -R dqi:dqi /app/instance
USER dqi
EXPOSE 5000
CMD ["python", "app.py", "--host", "0.0.0.0", "--port", "5000"]
