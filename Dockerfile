FROM python:3.12-slim

WORKDIR /app

# Standard library only, so there is nothing to pip install.
COPY app/ ./app/
COPY data/products.json ./data/products.json
COPY main.py ./main.py

# Orders database lives here; mount a volume to keep it across restarts.
RUN mkdir -p /app/data && useradd --create-home botuser \
    && chown -R botuser:botuser /app
USER botuser

CMD ["python3", "main.py"]
