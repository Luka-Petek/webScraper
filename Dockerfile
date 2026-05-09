FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    streamlit \
    pandas \
    psycopg2-binary \
    requests \
    beautifulsoup4 \
    fastapi \
    uvicorn \
    sqlalchemy \
    googlesearch-python \
    python-dotenv
# Kopiramo kodo
COPY . .

EXPOSE 8501
EXPOSE 8000

CMD ["python", "-m", "streamlit", "run", "src/app.py"]