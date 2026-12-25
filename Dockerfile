FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
      chromium ffmpeg fonts-noto-cjk curl ca-certificates nodejs npm \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir edge-tts pillow

WORKDIR /app
COPY . /app
RUN npm i playwright-core --silent || true

ENV TK_CHROMIUM=/usr/bin/chromium
ENV PYTHONPATH=/app
VOLUME ["/w"]
WORKDIR /w
ENTRYPOINT ["python3", "/app/tk.py"]
CMD ["doctor"]
