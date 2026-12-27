# Used by the local demo (docker-compose.yml) and by the lasting installation (deploy/).
FROM python:3.13-slim

LABEL org.opencontainers.image.source="https://github.com/ilias972/reserve-centrale" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt

# Volumes mounted on these folders keep this owner.
RUN useradd --system --uid 10001 app \
 && install -d -o app -m 700 /data/photos \
 && install -d -o app /app/.local/static

# .dockerignore lists the only files copied here. They stay readable whatever the server's umask.
COPY . .
RUN chmod -R a+rX .

USER app

# deploy/docker-compose.yml replaces this command.
CMD ["python", "scripts/docker_demo.py"]
