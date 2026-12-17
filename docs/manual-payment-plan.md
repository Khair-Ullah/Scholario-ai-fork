# Manual Payment Verification & Pro Account Activation Plan

## Status
- Phase: **Implementation started (Module 1 in progress)**
- Date: 2026-12-16
- Scope: manual payment proof submission (Easypaisa/JazzCash) + admin verification + automatic Pro activation, backward-compatible with existing Stripe/billing/subscription architecture.

## Confirmed decisions
- Receiving channels: **Easypaisa** and **JazzCash** only by default. Methods/accounts/instructions are admin-configurable (not hardcoded in frontend).
- Stripe: hidden from student UI and new checkout creation disabled by backend config/flag; **existing Stripe webhook remains functional** for existing/in-flight transactions. All Stripe code/records preserved.
- Pro activation: reuse existing manual Pro grant effect via one shared backend service; no second entitlement mechanism.
- Notifications: reuse existing in-app notification system; approval notification includes **View Pro Benefits** link.
- Proofs: private file storage under `DATA_DIR`; DB stores metadata/key only.

## 1. Audit summary (grounded)
- DB/runtime: Postgres in prod/compose, SQLite in dev/tests (`backend/app/db/session.py`). Concurrency must be DB-portable.
- Pro source of truth: `users.plan` + `users.plan_expires_at`; check `backend/app/services/entitlements.py:is_pro()`.
- Existing activation paths: Stripe webhook `_record_success()` (`backend/app/routers/billing.py`) and admin `POST /api/admin/payments/grant` (`backend/app/routers/admin.py`) set Pro directly. `POST /api/admin/payments/transfer` only audits (no activation). Referral has summary only.
- Ledger: `payments` table/provider refs used by Stripe and billing history; must remain intact.
- Real Pro-gated features (code-verified): match result cap (`free_result_limit` 30 / `pro_result_limit` 100), saved document cap (`free_document_limit` 5), premium templates require Pro (`PRO_REQUIRED`). Standard workspace tools are signed-in features, not falsely Pro-only.
- Config pattern exists: `settings` table + `services/settings.py` + admin settings API/UI.

## 2. Design

### 2.1 Stripe visibility/behavior
- Flags: `flags.stripe_checkout_visible=false` (rollout default), `flags.manual_payments_enabled=true`.
- `GET /api/billing/plans`: `checkout_enabled = stripe_enabled() and stripe_checkout_visible`.
- `POST /api/billing/checkout`: 403 (`CHECKOUT_DISABLED`/`PAYMENTS_DISABLED`) when hidden/disabled; no new session.
- `POST /api/billing/webhook/stripe`: unchanged processing for valid signed existing/in-flight events.
- Frontend hides Stripe checkout CTA when disabled; keeps code paths/history rendering.

### 2.2 Manual request + payments ledger integration
- `manual_payment_requests` stores workflow/review state. `payments` remains transaction ledger.
- On approval only create `Payment`: `provider="manual"`, `provider_ref="manual_request:{id}"` (unique), `status="succeeded"`, trusted amount/currency/plan, `user_id`, `raw_json` metadata (no sensitive proof path). Link `approved_payment_id` on request.
- Manual approvals appear in existing billing history/admin revenue naturally.

### 2.3 Subscription/business rules
- Trusted plan IDs: `pro_monthly` (31 days), `pro_yearly` (365 days). Manual amounts/currency configured in settings (default PKR) and resolved server-side.
- Renewal: if current Pro expires in future, extend from `plan_expires_at`; else from `now`. Never shorten active access.
- Existing Pro users may renew. New submission blocked when user has pending manual request (`409 PENDING_REQUEST_EXISTS`). Rejected/approved users may submit again.
- Transaction reference normalized; duplicate non-rejected reference blocked (`409 DUPLICATE_REFERENCE`) via app check + DB guard/index where practical. Reference requirement controlled by settings.

### 2.4 Atomicity/concurrency
- One DB transaction per submit/approve/reject.
- Approve: load pending request; Postgres row lock (`FOR UPDATE`) when available, SQLite conditional-update fallback; verify pending -> resolve trusted plan -> shared Pro grant (same session) -> insert manual Payment -> mark approved/reviewer/timestamps/payment link -> audit -> notification -> commit. Failure rolls back.
- Idempotency: conditional `pending` transition; unique provider ref / request-payment link prevents double activation/ledger duplicates.
- Reject: pending-only + required reason + audit + notification in same transaction.

### 2.5 Proof security
- Allowed: JPG/JPEG/PNG/WEBP. Validate real content with Pillow (`open/verify`), size limit, dimensions/pixel guard, safe content type/name.
- Store under `DATA_DIR/payment_proofs/<user_id>/<uuid>.<ext>`; DB stores key/metadata only.
- Authorized download only (owner or super_admin). No public static serving.
- Cleanup stored file on DB failure/orphan path.

### 2.6 Admin UX
- Extend existing Admin Payments page with **Payment Verification** section (filters, table, detail, proof preview, approve/reject confirm; reject reason required).
- Keep summary/grant/history. Relabel transfer action: “Record transfer decision (audit only — does not activate Pro)”.
- Admin config in existing Settings page/API: manual payment enabled/methods/accounts/instructions/currency/prices/reference rule/upload limit + Stripe visibility flag.

### 2.7 Pro Benefits (real only)
- Endpoint returns actual entitlements: plan, is_pro, expires_at, limits, real feature list.
- Features: more scholarship matches (30/100), more saved documents (Free 5 / Pro not capped by current gate), premium templates (Pro-required), standard workspace tools included for signed-in users. No invented claims.

## 3. Exact modules

### Module 0 - Baseline/safety
- Capture baseline; add settings defaults/flags; save plan.

### Module 1 - Schema/model (STARTED)
- [x] Plan saved.
- [ ] Add `ManualPaymentRequest` model.
- [ ] Export model.
- [ ] Add Pydantic schemas.
- [ ] Add Alembic migration `0019_manual_payment_requests.py`.

### Module 2 - Shared Pro activation service
- Add `services/pro_access.py` (resolve plan, grant/renew, expiry rules).
- Refactor admin grant to use service.

### Module 3 - Proof storage service
- Add `services/payment_proofs.py` (validate/store/read/cleanup).

### Module 4 - Student APIs/UI
- Config/submit/list/proof/pro-benefits endpoints.
- Billing page manual form + status + hide Stripe checkout.

### Module 5 - Admin verification APIs/UI
- Admin list/detail/approve/reject endpoints.
- Extend Admin Payments page.

### Module 6 - Notifications/Pro Benefits
- Approval/rejection notifications.
- Pro Benefits page + AppShell entry.

### Module 7 - Tests/regression
- Unit/API/frontend build/migration smoke.

### Module 8 - Deploy
- Migration, settings config, flag rollout, E2E smoke.

## 4. Exact file map
**New**
- `backend/app/models/manual_payment_request.py`
- `backend/app/schemas/manual_payment.py`
- `backend/app/services/pro_access.py`
- `backend/app/services/payment_proofs.py`
- `backend/app/services/manual_payments.py` (optional orchestration)
- `backend/alembic/versions/0019_manual_payment_requests.py`
- `backend/app/tests/test_manual_payments.py`
- `backend/app/tests/test_pro_access.py`
- `frontend/src/app/(student)/pro-benefits/page.tsx`

**Modified**
- `backend/app/models/__init__.py`
- `backend/app/services/settings.py`
- `backend/app/routers/billing.py`
- `backend/app/routers/admin.py`
- `backend/requirements.txt` (Pillow)
- `frontend/src/app/(student)/billing/page.tsx`
- `frontend/src/app/admin/payments/page.tsx`
- `frontend/src/app/admin/settings/page.tsx`
- `frontend/src/admin/api.ts`
- `frontend/src/components/AppShell.tsx`
- `docs/API.md`
- `docs/DECISIONS.md`

## 5. DB migration (additive)
`manual_payment_requests`:
- `id` PK
- `user_id` FK users CASCADE, indexed
- `plan_id` string (trusted plan)
- `expected_amount` float, `currency` string
- `payment_method` string (`easypaisa|jazzcash|...` config-driven)
- `sender_name`, `sender_phone`, `transaction_reference` nullable
- `proof_file_key`, `proof_original_name`, `proof_content_type`, `proof_size_bytes`
- `status` (`pending|approved|rejected`), indexed
- `rejection_reason`, `review_note`
- `submitted_at`, `reviewed_at`
- `reviewed_by` FK users SET NULL
- `approved_payment_id` FK payments SET NULL nullable
- `created_at`, `updated_at`
- indexes: (`user_id`,`status`), (`status`,`submitted_at`), (`transaction_reference`); app-level duplicate pending/reference guards + portable checks.

No destructive changes to existing tables.

## 6. APIs
**Student**
- `GET /api/billing/manual-payment/config`
- `POST /api/billing/manual-requests` (multipart)
- `GET /api/billing/manual-requests/me`
- `GET /api/billing/manual-requests/{id}/proof`
- `GET /api/billing/pro-benefits`

**Admin**
- `GET /api/admin/payment-requests`
- `GET /api/admin/payment-requests/{id}`
- `POST /api/admin/payment-requests/{id}/approve`
- `POST /api/admin/payment-requests/{id}/reject`

**Existing kept**
- Stripe billing endpoints and existing admin payments endpoints.

## 7. Dependencies
- Backend: `Pillow>=10,<12`.
- Frontend: none.
- Infra: persistent writable `DATA_DIR`.

## 8. Test strategy
- Unit: expiry renewal, plan resolution, image validation, reference normalization.
- API: submit/invalid/oversize/bad image, pending duplicate, reference duplicate, proof auth, approve creates manual Payment+grants Pro+audit+notification, reject reason required/no activation, double-approve conflict, checkout hidden blocks new checkout, webhook still processes valid signed event, existing grant still works.
- Regression/build: `ruff check app scripts alembic`, `pytest -q`, `alembic upgrade head`, frontend `lint`, `tsc --noEmit`, `build`, manual E2E.

## 9. Acceptance criteria
All 13 criteria from the feature spec, plus: no disconnected ledger, webhook still works, config-driven Easypaisa/JazzCash details, real-features-only Pro Benefits, and no regressions.
