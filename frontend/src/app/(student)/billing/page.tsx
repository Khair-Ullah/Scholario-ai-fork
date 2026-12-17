"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Check, CreditCard, Receipt, ShieldCheck, Upload } from "lucide-react";
import { apiFetch } from "@/lib/api";

type Plan = { id: string; name: string; price_monthly: number | null; price_yearly: number | null; currency?: string; features: string[] };
type Billing = { plans: Plan[]; current_plan: string; checkout_enabled: boolean; manual_payments_enabled?: boolean; stripe_checkout_visible?: boolean };
type PaymentRow = { id: number; provider: string; reference: string; amount: number; currency: string; plan: string; status: string; created_at: string | null };
type ManualMethod = { id: string; label: string; account_title: string; account_number: string; instructions: string; enabled: boolean };
type ManualPlan = { id: string; name: string; amount: number; currency: string; interval: string | null; features: string[] };
type ManualConfig = { enabled: boolean; methods: ManualMethod[]; plans: ManualPlan[]; instructions: string; currency: string; reference_required: boolean; max_upload_mb: number; active_pending_request_id: number | null };
type ManualRequest = { id: number; plan_id: string; expected_amount: number; currency: string; payment_method: string; sender_name: string; sender_phone: string; transaction_reference: string | null; status: string; rejection_reason: string | null; submitted_at: string | null; reviewed_at: string | null; proof_filename: string | null };

function formatAmount(amount: number, currency = "USD"): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency, maximumFractionDigits: 2 }).format(amount);
}

function BillingContent() {
  const checkoutState = useSearchParams().get("checkout");
  const notice = checkoutState === "success"
    ? "Payment received. Your plan updates as soon as the provider confirms it. Refresh in a moment."
    : checkoutState === "cancelled"
      ? "Checkout was cancelled. You have not been charged."
      : "";
  const [billing, setBilling] = useState<Billing | null>(null);
  const [history, setHistory] = useState<PaymentRow[]>([]);
  const [manualConfig, setManualConfig] = useState<ManualConfig | null>(null);
  const [manualRequests, setManualRequests] = useState<ManualRequest[]>([]);
  const [pending, setPending] = useState("");
  const [manualBusy, setManualBusy] = useState(false);
  const [error, setError] = useState("");
  const [manualMessage, setManualMessage] = useState("");
  const [planId, setPlanId] = useState("pro_monthly");
  const [senderName, setSenderName] = useState("");
  const [paymentPhone, setPaymentPhone] = useState("");
  const [paymentMethod, setPaymentMethod] = useState("easypaisa");
  const [reference, setReference] = useState("");
  const [screenshot, setScreenshot] = useState<File | null>(null);

  async function load() {
    const [billingRes, historyRes, configRes, requestsRes] = await Promise.allSettled([
      apiFetch<Billing>("/api/billing/plans"),
      apiFetch<PaymentRow[]>("/api/billing/history"),
      apiFetch<ManualConfig>("/api/billing/manual-payment/config"),
      apiFetch<ManualRequest[]>("/api/billing/manual-requests/me"),
    ]);
    if (billingRes.status === "fulfilled") setBilling(billingRes.value); else setError(billingRes.reason instanceof Error ? billingRes.reason.message : "Could not load plan details.");
    if (historyRes.status === "fulfilled") setHistory(historyRes.value);
    if (configRes.status === "fulfilled") {
      setManualConfig(configRes.value);
      const firstEnabled = configRes.value.methods.find((m) => m.enabled);
      if (firstEnabled) setPaymentMethod(firstEnabled.id);
      if (configRes.value.plans[0]) setPlanId(configRes.value.plans[0].id);
    }
    if (requestsRes.status === "fulfilled") setManualRequests(requestsRes.value);
  }

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  async function checkout(plan: Plan) {
    setPending(plan.id);
    setError("");
    try {
      const result = await apiFetch<{ url?: string }>("/api/billing/checkout", { method: "POST", body: JSON.stringify({ plan: plan.id }) });
      if (!result.url) throw new Error("The payment provider did not return a checkout link.");
      window.location.assign(result.url);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not start checkout.");
      setPending("");
    }
  }

  async function submitManual(e: React.FormEvent) {
    e.preventDefault();
    if (!screenshot) { setError("Please attach a payment screenshot."); return; }
    setManualBusy(true);
    setError("");
    setManualMessage("");
    try {
      const form = new FormData();
      form.append("plan_id", planId);
      form.append("sender_name", senderName);
      form.append("payment_phone", paymentPhone);
      form.append("payment_method", paymentMethod);
      if (reference.trim()) form.append("transaction_reference", reference.trim());
      form.append("screenshot", screenshot);
      const result = await apiFetch<{ message: string }>("/api/billing/manual-requests", { method: "POST", body: form });
      setManualMessage(result.message || "Payment request submitted for verification.");
      setSenderName(""); setPaymentPhone(""); setReference(""); setScreenshot(null);
      const input = document.getElementById("manual-proof") as HTMLInputElement | null;
      if (input) input.value = "";
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not submit payment request.");
    } finally {
      setManualBusy(false);
    }
  }

  const selectedManualPlan = manualConfig?.plans.find((p) => p.id === planId);
  const hasPending = manualRequests.some((r) => r.status === "pending");

  return (
    <div className="page-stack">
      <section className="page-heading">
        <div>
          <p className="eyebrow">A PLAN THAT FITS YOUR PACE</p>
          <h1>Plan &amp; billing.</h1>
          <p className="page-subtitle">
            {billing?.checkout_enabled
              ? "Upgrade securely through Stripe, or use manual verification when available."
              : "Submit your Easypaisa or JazzCash payment for admin verification. Your Pro access activates after approval."}
          </p>
        </div>
        <span className="plan-chip">Current: {billing?.current_plan || "..."}</span>
      </section>

      {notice && <p className="billing-notice" role="status">{notice}</p>}
      {manualMessage && <p className="billing-notice" role="status">{manualMessage}</p>}
      {error && <p className="form-error" role="alert">{error}</p>}

      {billing?.checkout_enabled && (
        <div className="billing-grid">
          {billing.plans.map((plan) => {
            const isCurrent = plan.id === billing.current_plan || (billing.current_plan === "pro" && plan.id.startsWith("pro"));
            const isFree = plan.id === "free";
            const price = plan.price_yearly ?? plan.price_monthly;
            const suffix = plan.price_yearly ? " / year" : plan.price_monthly ? " / month" : "";
            return (
              <article className="billing-plan" key={plan.id}>
                <p className="eyebrow">{plan.id.includes("yearly") ? "ANNUAL" : plan.id.includes("monthly") ? "MONTHLY" : "START HERE"}</p>
                <h2>{plan.name}</h2>
                <strong className="billing-price">{price ? formatAmount(price, plan.currency) : "$0"}<small>{suffix}</small></strong>
                <ul>{plan.features.map((feature) => <li key={feature}><Check size={14} />{feature}</li>)}</ul>
                <button className="outline-button" disabled={isFree || isCurrent || !billing.checkout_enabled || pending === plan.id} onClick={() => checkout(plan)}>
                  <CreditCard size={14} />
                  {isFree ? "Included" : isCurrent ? "Current plan" : pending === plan.id ? "Redirecting..." : "Choose plan"}
                </button>
              </article>
            );
          })}
        </div>
      )}

      {manualConfig?.enabled && (
        <section className="billing-history">
          <p className="eyebrow">MANUAL PAYMENT VERIFICATION</p>
          <h2><ShieldCheck size={18} /> Pay via Easypaisa or JazzCash</h2>
          <p className="page-subtitle" style={{ marginTop: 8 }}>{manualConfig.instructions}</p>

          <div className="billing-grid" style={{ marginTop: 16 }}>
            {manualConfig.methods.filter((m) => m.enabled).map((method) => (
              <article className="billing-plan" key={method.id}>
                <p className="eyebrow">PAYMENT METHOD</p>
                <h2>{method.label}</h2>
                <p><strong>Account title:</strong> {method.account_title || "Configured by admin"}</p>
                <p><strong>Account number:</strong> {method.account_number || "Configured by admin"}</p>
                {method.instructions && <p className="page-subtitle" style={{ marginTop: 8 }}>{method.instructions}</p>}
              </article>
            ))}
          </div>

          <form className="profile-form" style={{ marginTop: 20 }} onSubmit={submitManual}>
            <div className="profile-grid">
              <label><span>Requested plan</span>
                <select value={planId} onChange={(e) => setPlanId(e.target.value)}>
                  {manualConfig.plans.map((plan) => <option key={plan.id} value={plan.id}>{plan.name} — {formatAmount(plan.amount, plan.currency)}</option>)}
                </select>
              </label>
              <label><span>Payment method</span>
                <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                  {manualConfig.methods.filter((m) => m.enabled).map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
                </select>
              </label>
              <label><span>Sender name</span><input value={senderName} onChange={(e) => setSenderName(e.target.value)} required maxLength={200} /></label>
              <label><span>Payment phone number</span><input value={paymentPhone} onChange={(e) => setPaymentPhone(e.target.value)} required maxLength={40} /></label>
              <label><span>Transaction reference {manualConfig.reference_required ? "" : "(optional)"}</span><input value={reference} onChange={(e) => setReference(e.target.value)} maxLength={120} /></label>
              <label><span>Expected amount</span><input value={selectedManualPlan ? `${selectedManualPlan.amount} ${selectedManualPlan.currency}` : ""} readOnly /></label>
            </div>
            <label style={{ marginTop: 12, display: "block" }}><span>Payment screenshot (JPG, PNG, WEBP)</span>
              <input id="manual-proof" type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setScreenshot(e.target.files?.[0] ?? null)} required />
            </label>
            <p className="page-subtitle" style={{ marginTop: 8 }}>Your Pro account activates only after an admin verifies the payment. Max file size: {manualConfig.max_upload_mb} MB.</p>
            <button className="primary-button" disabled={manualBusy || hasPending} style={{ marginTop: 14 }}>
              <Upload size={14} /> {manualBusy ? "Submitting..." : hasPending ? "Pending request already submitted" : "Submit for verification"}
            </button>
          </form>

          {manualRequests.length > 0 && (
            <div style={{ marginTop: 20 }}>
              <h3>My payment requests</h3>
              <div className="billing-history-list">
                {manualRequests.map((row) => (
                  <div className="billing-history-row" key={row.id}>
                    <div>
                      <strong>{formatAmount(row.expected_amount, row.currency)}</strong>
                      <span>{row.payment_method} • {row.plan_id.replaceAll("_", " ")}{row.transaction_reference ? ` • Ref: ${row.transaction_reference}` : ""}</span>
                    </div>
                    <div>
                      <span className="billing-status" data-status={row.status === "approved" ? "succeeded" : row.status === "rejected" ? "failed" : "pending"}>{row.status}</span>
                      <span>{row.submitted_at ? new Date(row.submitted_at).toLocaleDateString() : ""}</span>
                    </div>
                    {row.rejection_reason && <p className="form-error" style={{ width: "100%" }}>Reason: {row.rejection_reason}</p>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      )}

      {history.length > 0 && (
        <section className="billing-history">
          <p className="eyebrow">PAYMENT HISTORY</p>
          <h2><Receipt size={18} /> Recent receipts</h2>
          <div className="billing-history-list">
            {history.map((row) => (
              <div className="billing-history-row" key={row.id}>
                <div>
                  <strong>{formatAmount(row.amount, row.currency)}</strong>
                  <span>{(row.plan || "plan").replaceAll("_", " ")}</span>
                </div>
                <div>
                  <span className="billing-status" data-status={row.status}>{row.status}</span>
                  <span>{row.created_at ? new Date(row.created_at).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : ""}</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

export default function BillingPage() {
  return (
    <Suspense fallback={<div className="page-stack"><section className="page-heading"><div><p className="eyebrow">A PLAN THAT FITS YOUR PACE</p><h1>Plan &amp; billing.</h1><p className="page-subtitle">Loading plan details...</p></div></section></div>}>
      <BillingContent />
    </Suspense>
  );
}
