FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir uv==0.13.10
COPY pyproject.toml uv.lock ./
COPY engine ./engine
COPY services ./services
RUN uv sync --locked --no-dev
EXPOSE 8000
CMD [".venv/bin/uvicorn", "services.api.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
