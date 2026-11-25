FROM python:3.11-slim-bookworm
RUN python -m pip install --no-cache-dir pip==26.3 setuptools==84.1.0

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/services/inference YOLO_CONFIG_DIR=/tmp/ultralytics
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0     && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY services/inference/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.13.0 torchvision==0.28.0     && pip install --no-cache-dir -r /app/requirements.txt
COPY services/inference/vigilon_inference /app/services/inference/vigilon_inference
COPY ml/registry/pretrained.json /app/ml/registry/pretrained.json
ARG FETCH_PRETRAINED=0
RUN if [ "$FETCH_PRETRAINED" = "1" ]; then python -m vigilon_inference.registry; fi
RUN useradd --no-create-home --uid 10002 vigilon-inference
USER vigilon-inference
EXPOSE 8010
CMD ["python", "-m", "uvicorn", "vigilon_inference.api:app", "--host", "0.0.0.0", "--port", "8010", "--ws-max-size", "2097152", "--no-proxy-headers"]
