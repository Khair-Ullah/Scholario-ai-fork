# Railway Deploy & Load Notes (Scholario-ai)

Saved: 2026-12-12. Goal: deploy on Railway, measure real capacity, then scale.

## Measured baseline (this laptop, Docker Desktop, 4 vCPU / 12 GB, low disk)

| Test | Throughput | Errors | p95 | Notes |
|---|---:|---:|---:|---|
| Smoke 60 VU burst (3m, 3 endpoints) | 14.5–17.4 req/s | 0.00% | 7.27–8.62s | errors fixed; latency host-limited |
| Steady 30 VU (2m) | 21.4 req/s | 0.00% | 5.56s | stable, error-free |
| Chat 5 VU (60s, mock AI) | 2.6 req/s | 0.00% | 1.48s | PASS (<2s) |

Rough user mapping (read-only browsing, ~3 API calls/page, 10–20s think time): **~50–100 concurrent browsing users** on this machine before latency becomes 5s+.

Why laptop is slow: trivial FastAPI app also shows p95 ~1.9s at 40 keep-alive connections on this host (CPU contention). App/DB were not the main bottleneck.

## Expected on Railway (ESTIMATE — verify with k6)

Railway gives dedicated/containerized CPU/RAM (no Docker Desktop/VS Code overhead), so error-free load should be higher and more consistent. Real numbers depend on vCPU/RAM and config.

| Railway resources (per replica) | Expected error-free throughput (cached reads) | Notes |
|---|---:|---|
| 1 vCPU / 1 GB | ~10–15 req/s | may be similar/lower than laptop raw count but more consistent |
| 2 vCPU / 2 GB | ~20–35 req/s | good starting point |
| 4 vCPU / 4 GB | ~40–70 req/s | DB/rate-limit become next bottleneck |
| 8 vCPU / 8 GB (Hobby per-replica max) | 80+ req/s (rough) | needs Redis + replica-aware setup |

Railway plan limits (checked 2026-12): Hobby $5/mo min (includes $5 usage), per-service up to 48 vCPU/48 GB, per replica max 8 vCPU/8 GB, 6 replicas, 5 GB volume. Pro $20/mo min, per replica 24 vCPU/24 GB, 42 replicas. Usage pricing (approx): CPU $20/vCPU-month, RAM $10/GB-month, volume $0.15/GB-month, egress $0.05/GB.

## Deploy checklist (do before load testing)

1. **Start command (backend service)**
   - Use Railway `PORT`: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers ${WEB_CONCURRENCY:-2} --timeout-worker-healthcheck 120 --timeout-keep-alive 30`
   - Set `WEB_CONCURRENCY` to match vCPU (2 vCPU -> 2, 4 vCPU -> 4). Do not over-provision workers.

2. **Migrations (IMPORTANT)**
   - Do NOT run migrations in the replica start command when scaling replicas (race condition).
   - Run as Railway pre-deploy command (single run): `python -m alembic upgrade head && python -m scripts.seed_templates`
   - Start command should only start uvicorn.

3. **Volumes / replicas constraint**
   - App uses `DATA_DIR=/data` for uploads/documents. Railway volumes cannot be used with replicas.
   - Start with **1 replica + vertical scaling** (more vCPU/RAM).
   - For horizontal scale-out later: move file storage to S3/Railway Bucket and make app stateless.

4. **Redis (needed for >1 replica / real scale)**
   - SlowAPI rate limits are in-memory per process (N replicas = effective limit x N).
   - Public/browse caches are in-memory per process (lower hit rate across replicas).
   - Add Redis and move limiter/caches to shared backend before multi-replica.

5. **Healthcheck / startup**
   - Health endpoint: `/health`.
   - Backend import is slow on some images (~10-15s pydantic entry-point scan observed); keep startup timeout generous.

6. **DB / pool**
   - Current pool: `pool_size=5`, `max_overflow=10` per worker/process. With replicas/workers, total connections multiply.
   - Keep total DB connections under Postgres limit; consider PgBouncer or smaller pool for many replicas.

7. **Env vars to set explicitly**
   - `DATABASE_URL` (Railway Postgres)
   - `SECRET_KEY` (strong)
   - `FRONTEND_ORIGINS` (real frontend domain)
   - `TRUST_PROXY_HEADERS=true` (behind Railway proxy)
   - `AI_CHAT_RATE_LIMIT=20/minute` (or chosen value)
   - `WEB_CONCURRENCY` (match vCPU)
   - AI provider keys as needed (`AI_PROVIDER`, `GEMINI_API_KEY` etc.)

8. **Security/rate-limit notes**
   - Login/register: 3-5/min per IP. Chat: 20/min per IP (per worker currently).
   - Global default: 600/min per IP.
   - No sticky sessions on Railway; auth is cookie/JWT (DB-backed) so OK, but verify.

## How to measure on Railway (next step)

1. Deploy backend + Railway Postgres (start with 2 vCPU / 2 GB, 1 replica).
2. Run existing k6 scripts against Railway URL:
   - Smoke: `docker run --rm -i -v ${PWD}:/scripts -e BASE_URL=https://<your-backend> grafana/k6 run /scripts/smoke-public.js`
   - Steady: `docker run --rm -i -v ${PWD}:/scripts -e BASE_URL=https://<your-backend> -e VUS=30 -e DURATION=2m grafana/k6 run /scripts/steady.js`
   - Chat: set `EMAIL/PASSWORD/VUS/DURATION` and run `chat-load.js` (raise `AI_CHAT_RATE_LIMIT` only for test).
3. Record p95/error/req-s, then scale vCPU up (vertical) first; only add replicas after Redis + stateless storage.

## Cost rough (estimate)
- Low traffic (small always-on): ~$10-25/mo (app + Postgres).
- Sustained ~2 vCPU backend load: ~$60-120/mo (backend + DB), depends on actual CPU minutes/RAM/egress.
- AI provider cost is separate (not Railway).

## Reality check
- Do not promise p95 < 1.2s until measured on Railway with real CPU allocation.
- Real AI chat latency depends on provider/model, not just our backend.
- Re-run k6 after every scaling/config change and save results under `docs/loadtest/results/`.
