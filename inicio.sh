PROJECT='FOOTBALL'

echo "Creando carpetas"

mkdir -p dags logs data sample 

mkdir -p dags/functions

echo "Creando archivos"
touch .env
touch .gitignore
touch docker-compose.yaml
touch Dockerfile
touch sample/sample.ipynb
touch dags/dag.py
touch readme.md
touch requirements.txt

echo "Añadiendo daos a Dockerfile"
cat > Dockerfile <<EOF
#imagenes de airflow y python3
FROM apache/airflow:3.0.0-python3.9 

#Cambiamos al usuario Root para las instalaciones basicas de sistema
USER root

RUN apt-get update && apt-get install -y \
    unixodbc-dev \
    python3-dev \
    libpq-dev \ 
    build-essential \
    curl \
    gnupg \
    && curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add - \
    && curl https://packages.microsoft.com/config/ubuntu/20.04/prod.list > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql17 \
    && apt-get clean

USER airflow


COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt

COPY ./dags /opt/airflow/dags
EOF

echo "creando Docker-compose.yaml"
#crear docker compose 
cat > docker-compose.yaml <<EOF
version: "3.9"
services:
  postgres:
    image: postgres:13
    environment:
      POSTGRES_USER: airflow
      POSTGRES_PASSWORD: airflow
      POSTGRES_DB: airflow
    volumes:
      - postgres_data:/var/lib/postgresql/data
    logging:
      options:
        max-file: "5"
        max-size: 10m

  webserver:
    build: .
    restart: always
    depends_on:
      - airflow-init
    environment:
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__CORE__LOAD_EXAMPLES: "False"
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://airflow:airflow@postgres/airflow
    volumes:
      - ./dags:/opt/airflow/dags
      - ./logs:/opt/airflow/logs
    ports:
      - "8080:8080"
    command: standalone
    healthcheck:
      test: ["CMD-SHELL", "[ -f /usr/local/airflow/airflow-webserver.pid ]"]
      interval: 30s
      timeout: 30s
      retries: 3

  airflow-init:
    build: .
    depends_on:
      - postgres
    environment:
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://airflow:airflow@postgres/airflow
    command: db migrate

volumes:
  postgres_data:
EOF

echo "Creando .gitignore"
cat  > .gitignore <<EOF
__pycache__/
*.pyc
.env
logs/
data/
EOF

find .

python -m venv venv
source venv/Scripts/activate
