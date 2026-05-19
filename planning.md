# Oculus planning

## Logica actual
- El sistema consulta fuentes de papers y noticias cada dia.
- Un analizador con GPT prioriza avances en tecnologia, regulatorio y fintech.
- Un formateador construye un mensaje para Slack.
- El cliente usa Slack Incoming Webhook para enviar el informe diario al canal configurado.
- APScheduler dispara el flujo a las 6:30 AM (hora configurable).
- Existen endpoints de health y trigger manual en FastAPI para operacion y respaldo.
- Se agrego guia de despliegue en GCP con Cloud Run, Scheduler y Secret Manager.
- CRUD de cuellos de botella (`/api/bottlenecks`) permite agregar, editar, desactivar y eliminar temas rastreados.
- Cada `Bottleneck` tiene keywords de búsqueda y categorías arXiv que las fuentes usan para filtrar resultados.
- Se pre-carga un set de bottlenecks específicos (Colombia/LatAm/stablecoins/ciberseguridad/operación) para priorizar señales accionables de negocio.
- El `collector` ahora toma bottlenecks activos desde `bottlenecks_store` y ejecuta 6 fuentes con queries dinámicas por bottleneck.
- arXiv, Semantic Scholar, Crossref, OpenAlex, NewsAPI y RSS etiquetan cada resultado con `bottleneck_id` para trazabilidad de origen temático.
- El `analyzer` ahora usa Google GenAI SDK sobre Vertex AI (Gemini) con prompt estratégico específico para Miwa, Billions y dropiPay.
- El JSON esperado del LLM se amplió con `top_insights`, `bottlenecks_table`, watchlists y `final_ceo_brief`.
- El parser mantiene compatibilidad con el formato anterior (`entries`) y, si no viene, deriva `entries` desde `top_insights`.
- El analizador ahora exige `entries` con URLs reales provenientes de los items recolectados; si el LLM no cumple, se aplica fallback con evidencia directa de fuentes.
- `POST /api/reports/trigger` incluye `entries_preview` (título, fuente y URL) para validar trazabilidad sin abrir el payload completo.
- `NewsAPI` ahora usa estrategia de consultas en cascada por bottleneck (estricta, amplia y contextual por categoría) y ventana de 7 días para mejorar recall sin perder relevancia.
- El prompt del analizador ahora incluye `bottleneck_name` y `bottleneck_category` por item (además del `bottleneck_id`) para forzar trazabilidad temática y reducir respuestas genéricas.
- El analizador ahora exige mayor densidad de evidencia (`entries` objetivo 6-10), puede complementar links desde items recolectados y amplía automáticamente el `executive_summary` cuando el LLM responde demasiado corto.
- `POST /api/reports/trigger` ahora devuelve hasta 10 links en `entries_preview` para facilitar validación rápida de fuentes.
- `report_runner` migro de WhatsApp a Slack (`send_slack_message`) y el `.env` ahora usa `SLACK_WEBHOOK_URL`.
- Se aumentó el límite de longitud del mensaje formateado para Slack (`MAX_MESSAGE_LENGTH=30000`) para evitar truncado prematuro por la app.
- Se alineó validación de `SlackMessage.text` a `max_length=30000` para evitar errores 500 por desajuste entre formatter y schema.
- `Semantic Scholar` ahora maneja `429 Too Many Requests` con reintentos, `Retry-After` y backoff exponencial con jitter para reducir fallos transitorios por rate limit.
- Se agregó `OpenAlex` como fuente académica adicional de papers (sin API key), integrada al `collector` junto a arXiv y Semantic Scholar.
- Se agregó `Crossref` como fuente académica adicional (papers con DOI y metadatos de publicación), integrada al `collector`.

## Fuentes y acceso a datos
- arXiv, Semantic Scholar: APIs gratis sin autenticación.
- NewsAPI: API key gratis (100 req/dia), indexa Bloomberg, Reuters, FT, etc.
- Google News RSS: gratis, sin limite, respaldo.
- Bloomberg directo requiere Terminal ($24k/año) — no necesario, sus artículos llegan vía NewsAPI/RSS.
- Para fuentes con paywall: Oculus recopila título+resumen público+link; el usuario abre con su suscripción si la tiene.

## Persistencia (Cloud SQL Postgres)
- Instancia `oculus-db` en GCP (`db-f1-micro`, Postgres 16, ~$7/mes) — proyecto `miwa-process`, región `us-central1`.
- IP pública: `34.133.207.149`.
- Dos tablas: `bottlenecks` (CRUD async con SQLAlchemy) y `daily_reports` (historial JSONB).
- `app/db.py`: engine async con lazy init, `Base` declarativa, `init_db()` crea tablas al arrancar.
- `app/models/tables.py`: `BottleneckTable` y `DailyReportTable` mapeados a SQLAlchemy.
- `bottlenecks_store.py`: migrado de dict in-memory a queries async Postgres. Seed incremental: inserta defaults faltantes sin tocar bottlenecks existentes.
- `report_runner.py`: persiste cada reporte generado en `daily_reports` (summary + payload JSONB completo).
- Endpoints de historial: `GET /api/reports/` (lista últimos 30) y `GET /api/reports/{id}` (detalle con payload).
- `scheduler.py`: crea sesión propia para el job programado.
- `main.py` lifespan: ejecuta `init_db()` + `seed_defaults()` al arrancar.
- Todos los callers (`collector`, `router`, `report_runner`) reciben `AsyncSession` via dependency injection.

## Pendientes
- Configurar credenciales reales en `.env`.
- Configurar `VERTEX_PROJECT_ID` y permisos `roles/aiplatform.user` para runtime.
- Configurar `SLACK_WEBHOOK_URL` real del canal de destino.
- Ejecutar prueba end-to-end con datos reales y ajustar prompts de resumen.
- Ajustar iterativamente el prompt estratégico y scoring de prioridad con feedback del CEO/equipo.
- Definir alertas de fallo (correo o webhook) para envios no entregados.

