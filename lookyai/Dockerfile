# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir psutil openpyxl cryptography
COPY deezai.py ./
COPY deezai ./deezai
COPY lookyai ./lookyai
RUN useradd -m deezai && mkdir /data && chown deezai /data
USER deezai
