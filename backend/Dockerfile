FROM python:3.12-slim

# LightGBM requires the OpenMP runtime, absent from the slim base image.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements-models.txt ./
COPY wheels/ /wheels/
# Use locally staged wheels when present (fast/offline builds); otherwise
# fall back to PyPI (CI, fresh clones).
RUN if ls /wheels/*.whl >/dev/null 2>&1; then \
      pip install --no-cache-dir --no-index --find-links=/wheels \
        -r requirements.txt -r requirements-models.txt; \
    else \
      pip install --no-cache-dir -r requirements.txt -r requirements-models.txt; \
    fi

COPY app.py ./

EXPOSE 5000

# HOST/PORT are injected by compose.yaml; the default in app.py stays 127.0.0.1.
CMD ["python", "app.py"]
