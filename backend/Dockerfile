FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt requirements-models.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-models.txt

COPY app.py ./

EXPOSE 5000

# HOST/PORT are injected by compose.yaml; the default in app.py stays 127.0.0.1.
CMD ["python", "app.py"]
