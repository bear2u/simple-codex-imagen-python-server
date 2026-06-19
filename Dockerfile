FROM python:3.13-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev

COPY app.py ./

EXPOSE 8010
CMD ["uv", "run", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8010"]
