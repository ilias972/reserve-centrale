# Image for the local demo in docker-compose.yml. Not a production image.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt

RUN useradd --system demo

# .dockerignore lists the only files copied here.
COPY . .

USER demo

CMD ["python", "scripts/docker_demo.py"]
