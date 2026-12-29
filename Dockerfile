FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY hosted.py release.py ./
COPY static/ ./static/
ENV PORT=7860
EXPOSE 7860
CMD ["sh", "-c", "python -m uvicorn hosted:app --host 0.0.0.0 --port ${PORT} --workers 1 --no-proxy-headers --no-server-header"]
