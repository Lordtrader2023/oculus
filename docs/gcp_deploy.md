# GCP deploy guide

## 1) Build y publicar imagen
```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud artifacts repositories create oculus-repo --repository-format=docker --location=us-central1
gcloud builds submit --tag us-central1-docker.pkg.dev/YOUR_PROJECT_ID/oculus-repo/oculus-api:latest
```

## 1.5) Crear instancia Cloud SQL Postgres (minima)
```bash
# Instancia db-f1-micro: ~$7.67/mes (la mas barata en Cloud SQL)
gcloud sql instances create oculus-db \
  --database-version=POSTGRES_16 \
  --tier=db-f1-micro \
  --storage-size=10 \
  --storage-type=HDD \
  --region=us-central1 \
  --root-password=TU_PASSWORD_SEGURA

gcloud sql databases create oculus --instance=oculus-db
```

### Conectar Cloud Run a Cloud SQL
Opcion A — Cloud SQL Auth Proxy (recomendada para Cloud Run):
```bash
# Agregar conexion Cloud SQL al deploy de Cloud Run (paso 3)
# Agregar flag: --add-cloudsql-instances=YOUR_PROJECT_ID:us-central1:oculus-db
# Y variable: DATABASE_URL=postgresql+asyncpg://postgres:TU_PASSWORD@/oculus?host=/cloudsql/YOUR_PROJECT_ID:us-central1:oculus-db
```

Permisos necesarios para el service account:
```bash
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:oculus-runtime@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"
```

## 2) Crear secretos
```bash
echo -n "NEWSAPI_KEY_VALUE" | gcloud secrets create newsapi-key --data-file=-
echo -n "https://hooks.slack.com/services/XXX/YYY/ZZZ" | gcloud secrets create slack-webhook-url --data-file=-
```

## 2.1) Service account para Vertex AI
```bash
gcloud iam service-accounts create oculus-runtime
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:oculus-runtime@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"
```

## 3) Desplegar Cloud Run
```bash
gcloud run deploy oculus-api \
  --image us-central1-docker.pkg.dev/YOUR_PROJECT_ID/oculus-repo/oculus-api:latest \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --service-account "oculus-runtime@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --add-cloudsql-instances=YOUR_PROJECT_ID:us-central1:oculus-db \
  --set-env-vars "VERTEX_PROJECT_ID=YOUR_PROJECT_ID,VERTEX_LOCATION=us-central1,VERTEX_MODEL=gemini-2.5-flash,TIMEZONE=America/Bogota,REPORT_HOUR=6,REPORT_MINUTE=30,DATABASE_URL=postgresql+asyncpg://postgres:TU_PASSWORD@/oculus?host=/cloudsql/YOUR_PROJECT_ID:us-central1:oculus-db" \
  --set-secrets "NEWSAPI_KEY=newsapi-key:latest,SLACK_WEBHOOK_URL=slack-webhook-url:latest"
```

## 4) Programar Cloud Scheduler (respaldo)
```bash
gcloud scheduler jobs create http oculus-daily-report \
  --location us-central1 \
  --schedule "30 6 * * *" \
  --time-zone "America/Bogota" \
  --uri "https://YOUR_CLOUD_RUN_URL/api/reports/trigger" \
  --http-method POST
```

## 5) Validacion
- Revisar `https://YOUR_CLOUD_RUN_URL/health`.
- Ejecutar trigger manual en `POST /api/reports/trigger`.
- Confirmar llegada del mensaje a Slack.

