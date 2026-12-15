# The backend image, for the Docker package (docs/guides/docker.md) and for Heroku (heroku.yml).
# It sits at the root because Heroku builds from the Dockerfile's own folder.
FROM python:3.12-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv PATH=/opt/venv/bin:$PATH
WORKDIR /app

# Dependencies first, so a code change does not install them again.
RUN pip install --no-cache-dir uv==0.11.32
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --extra local-ai --no-install-project

RUN useradd --system --uid 10001 --home-dir /app app \
    && mkdir -p /data/media /app/.models && chown app:app /data /data/media /app/.models

# The local search model (docs/search.md) is part of the image: nothing is downloaded at run time.
ARG EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
USER app
RUN HOME=/tmp python -c "import sys; from fastembed import TextEmbedding; TextEmbedding(model_name=sys.argv[1], cache_dir='/app/.models')" "$EMBEDDING_MODEL" \
    && chmod -R a+rX /app/.models  # readable by whatever user the host runs
USER root

COPY . .
RUN sed -i 's/\r$//' docker/backend/*.sh && chmod +x docker/backend/*.sh

EXPOSE 8000
ENTRYPOINT ["/app/docker/backend/entrypoint.sh"]
CMD ["/app/docker/backend/serve.sh"]
