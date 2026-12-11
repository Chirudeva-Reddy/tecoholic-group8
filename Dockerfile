FROM node:22-alpine AS web
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
# ponytail: editable install keeps src/, data/ and web/dist/ at the paths REPOSITORY_ROOT expects
COPY pyproject.toml ./
COPY src/ src/
RUN pip install --no-cache-dir -e .
COPY data/ data/
COPY --from=web /app/web/dist web/dist
RUN useradd --uid 10001 app && install -d -o app .masar
USER app
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "supplychain_copilot.api.web:app", "--host", "0.0.0.0", "--port", "8000"]
