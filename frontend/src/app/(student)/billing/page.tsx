"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Image from "next/image";
import { useSearchParams } from "next/navigation";
import { AlertCircle, Check, Copy, CreditCard, Loader2, Receipt, ShieldCheck, Upload, X } from "lucide-react";
import { apiFetch } from "@/lib/api";

type Plan = { id: string; name: string; price_monthly: number | null; price_yearly: number | null; currency?: string; features: string[] };
type Billing = { plans: Plan[]; current_plan: string; checkout_enabled: boolean; manual_payments_enabled?: boolean; stripe_checkout_visible?: boolean };
type PaymentRow = { id: number; provider: string; reference: string; amount: number; currency: string; plan: string; status: string; created_at: string | null };
type ManualMethod = {
  id: string;
  label: string;
  logo_url: string;
  account_title: string;
  account_number: string;
  instructions: string;
  qr_image: string;
  enabled: boolean;
};
type ManualPlan = { id: string; name: string; amount: number; currency: string; days: number; interval: string | null; features: string[] };
type ManualConfig = { enabled: boolean; methods: ManualMethod[]; plans: ManualPlan[]; instructions: string; currency: string; reference_required: boolean; max_upload_mb: number; active_pending_request_id: number | null };
type ManualRequest = {
  id: number;
  plan_id: string;
  expected_amount: number;
  currency: string;
  payment_method: string;
  sender_name: string;
  sender_phone: string;
  transaction_reference: string | null;
  status: string;
  rejection_reason: string | null;
  submitted_at: string | null;
  reviewed_at: string | null;
  proof_filename: string | null;
  proof_url?: string;
};

const PROOF_TYPES = ["image/jpeg", "image/png", "image/webp"];

function formatManualAmount(amount: number, currency = "PKR"): string {
  const value = Number.isInteger(amount) ? amount.toLocaleString("en-US") : amount.toFixed(2);
  return `${currency.toUpperCase()} ${value}`;
}

function formatMoney(amount: number, currency = "USD"): string {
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
  const [previewUrl, setPreviewUrl] = useState("");
  const previewUrlRef = useRef<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [copiedMethod, setCopiedMethod] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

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
      const config = configRes.value;
      setManualConfig(config);
      const firstEnabled = config.methods.find((method) => method.enabled);
      if (firstEnabled) setPaymentMethod(firstEnabled.id);
      if (config.plans[0]) setPlanId(config.plans[0].id);
    }
    if (requestsRes.status === "fulfilled") setManualRequests(requestsRes.value);
  }

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  useEffect(() => () => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
  }, []);

  useEffect(() => {
    if (!copiedMethod) return;
    const timer = window.setTimeout(() => setCopiedMethod(""), 1800);
    return () => window.clearTimeout(timer);
  }, [copiedMethod]);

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

  function clearPreview() {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
    previewUrlRef.current = null;
    setPreviewUrl("");
  }

  function chooseFile(file: File | null) {
    const errors = { ...fieldErrors };
    delete errors.screenshot;
    clearPreview();
    if (!file) {
      setScreenshot(null);
      return;
    }
    if (!PROOF_TYPES.includes(file.type)) {
      errors.screenshot = "Upload a JPG, PNG, or WEBP screenshot.";
      setFieldErrors(errors);
      setScreenshot(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }
    const maxBytes = (manualConfig?.max_upload_mb ?? 5) * 1024 * 1024;
    if (file.size > maxBytes) {
      errors.screenshot = `Screenshot must be ${manualConfig?.max_upload_mb ?? 5} MB or smaller.`;
      setFieldErrors(errors);
      setScreenshot(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }
    const url = URL.createObjectURL(file);
    previewUrlRef.current = url;
    setPreviewUrl(url);
    setFieldErrors(errors);
    setScreenshot(file);
  }

  function validateManual(): boolean {
    const errors: Record<string, string> = {};
    if (senderName.trim().length < 2) errors.sender = "Enter the name used for the transfer.";
    if (!/^[0-9+\-\s()]{7,}$/.test(paymentPhone.trim())) errors.phone = "Enter a valid payment phone number.";
    if (manualConfig?.reference_required && !reference.trim()) errors.reference = "Transaction reference is required.";
    if (!selectedMethod?.account_title.trim() || !selectedMethod.account_number.trim()) errors.account = "Payment details are not configured yet.";
    if (!screenshot) errors.screenshot = "Attach the payment screenshot.";
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function submitManual(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    setManualMessage("");
    if (!validateManual()) return;
    setManualBusy(true);
    try {
      const form = new FormData();
      form.append("plan_id", planId);
      form.append("sender_name", senderName.trim());
      form.append("payment_phone", paymentPhone.trim());
      form.append("payment_method", paymentMethod);
      if (reference.trim()) form.append("transaction_reference", reference.trim());
      if (screenshot) form.append("screenshot", screenshot);
      const result = await apiFetch<{ message: string }>("/api/billing/manual-requests", { method: "POST", body: form });
      setManualMessage(result.message || "Payment request submitted for verification.");
      setSenderName("");
      setPaymentPhone("");
      setReference("");
      clearPreview();
      setScreenshot(null);
      setFieldErrors({});
      if (fileInputRef.current) fileInputRef.current.value = "";
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not submit payment request.");
    } finally {
      setManualBusy(false);
    }
  }

  async function copyAccountNumber(method: ManualMethod) {
    try {
      await navigator.clipboard.writeText(method.account_number);
      setCopiedMethod(method.id);
    } catch {
      setFieldErrors((current) => ({ ...current, account: "Clipboard is unavailable. Select and copy the number manually." }));
    }
  }

  const selectedManualPlan = manualConfig?.plans.find((item) => item.id === planId);
  const selectedMethod = manualConfig?.methods.find((item) => item.id === paymentMethod);
  const hasPending = manualRequests.some((item) => item.status === "pending");
  const accountConfigured = Boolean(selectedMethod?.account_title.trim() && selectedMethod?.account_number.trim());

  return (
    <div className="page-stack">
      <section className="page-heading">
        <div>
          <p className="eyebrow">A PLAN THAT FITS YOUR PACE</p>
          <h1>Plan &amp; billing.</h1>
          <p className="page-subtitle">
            {billing?.checkout_enabled
              ? "Upgrade securely through Stripe, or use manual verification when available."
              : "Pay through Easypaisa, JazzCash, or NayaPay and submit your proof. Pro access activates after admin verification."}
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
                <strong className="billing-price">{price ? formatMoney(price, plan.currency) : "$0"}<small>{suffix}</small></strong>
                <ul>{plan.features.map((feature) => <li key={feature}><Check size={14} />{feature}</li>)}</ul>
                <button className="outline-button" disabled={isFree || isCurrent || pending === plan.id} onClick={() => checkout(plan)}>
                  <CreditCard size={14} />
                  {isFree ? "Included" : isCurrent ? "Current plan" : pending === plan.id ? "Redirecting..." : "Choose plan"}
                </button>
              </article>
            );
          })}
        </div>
      )}

      {manualConfig?.enabled && (
        <section className="manual-payment-panel">
          <div className="manual-payment-head">
            <div>
              <p className="eyebrow">MANUAL PAYMENT VERIFICATION</p>
              <h2><ShieldCheck size={19} /> Pay by transfer</h2>
              <p className="page-subtitle">{manualConfig.instructions}</p>
            </div>
            {hasPending && <span className="manual-status-badge">Request under review</span>}
          </div>

          {manualConfig.methods.length === 0 ? (
            <div className="manual-config-missing"><AlertCircle size={17} /> No payment methods are configured. Please contact support.</div>
          ) : (
            <>
              <div className="manual-step-label"><span>1</span> Choose a payment method</div>
              <div className="manual-method-grid">
                {manualConfig.methods.map((method) => {
                  const selected = paymentMethod === method.id;
                  return (
                    <button
                      type="button"
                      className={`manual-method-card${selected ? " selected" : ""}`}
                      key={method.id}
                      onClick={() => { setPaymentMethod(method.id); setFieldErrors((current) => ({ ...current, account: "" })); }}
                      aria-pressed={selected}
                    >
                      <span className="manual-method-logo">
                        <Image
                          src={method.logo_url || `/images/payment-methods/${method.id}.png`}
                          alt={`${method.label} logo`}
                          width={118}
                          height={42}
                          unoptimized
                        />
                      </span>
                      <span className="manual-method-name">{method.label}</span>
                      <span className="manual-method-check">{selected && <Check size={13} />}</span>
                    </button>
                  );
                })}
              </div>

              <div className="manual-details-grid">
                <div className="manual-card">
                  <div className="manual-step-label"><span>2</span> Transfer details</div>
                  <h3>{selectedMethod?.label || "Payment method"} account</h3>
                  {accountConfigured ? (
                    <div className="account-box">
                      <div className="account-row"><span>Account holder</span><strong>{selectedMethod?.account_title}</strong></div>
                      <div className="account-row">
                        <span>Account number</span>
                        <div className="account-copy">
                          <strong>{selectedMethod?.account_number}</strong>
                          <button
                            type="button"
                            className="copy-button"
                            onClick={() => selectedMethod && void copyAccountNumber(selectedMethod)}
                          >
                            {copiedMethod === selectedMethod?.id ? <Check size={13} /> : <Copy size={13} />}
                            {copiedMethod === selectedMethod?.id ? "Copied" : "Copy"}
                          </button>
                        </div>
                      </div>
                      {selectedMethod?.qr_image && (
                        <div className="qr-preview">
                          <Image src={selectedMethod.qr_image} alt={`${selectedMethod.label} QR code`} width={104} height={104} unoptimized />
                          <span>Scan to pay</span>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="manual-config-missing"><AlertCircle size={17} /> {fieldErrors.account || "Receiving details are not configured for this method yet."}</div>
                  )}
                  {selectedMethod?.instructions && <p className="manual-instructions">{selectedMethod.instructions}</p>}
                </div>

                <div className="manual-card plan-summary">
                  <div className="manual-step-label"><span>3</span> Subscription summary</div>
                  <h3>Choose your Pro plan</h3>
                  <div className="plan-option-list">
                    {manualConfig.plans.map((plan) => {
                      const selected = plan.id === planId;
                      return (
                        <button
                          type="button"
                          className={`plan-option${selected ? " selected" : ""}`}
                          key={plan.id}
                          onClick={() => setPlanId(plan.id)}
                          aria-pressed={selected}
                        >
                          <span className="plan-option-radio">{selected && <Check size={12} />}</span>
                          <span className="plan-option-copy"><strong>{plan.name}</strong><small>{plan.days} days of Pro access</small></span>
                          <strong className="plan-option-price">{formatManualAmount(plan.amount, plan.currency)}</strong>
                        </button>
                      );
                    })}
                  </div>
                  {selectedManualPlan && (
                    <div className="plan-total">
                      <span>Expected payment</span>
                      <strong>{formatManualAmount(selectedManualPlan.amount, selectedManualPlan.currency)}</strong>
                      <small>Transfer this exact amount, then upload the screenshot below.</small>
                    </div>
                  )}
                </div>
              </div>

              <form className="manual-form" onSubmit={submitManual} noValidate>
                <div className="manual-step-label"><span>4</span> Submit payment proof</div>
                <h3>Transfer details</h3>
                <div className="manual-field-grid">
                  <label className="manual-field">
                    <span>Sender Name</span>
                    <input
                      className="manual-input"
                      value={senderName}
                      onChange={(event) => setSenderName(event.target.value)}
                      placeholder="Name shown on the transfer"
                      maxLength={200}
                      aria-invalid={Boolean(fieldErrors.sender)}
                    />
                    {fieldErrors.sender && <small className="manual-error">{fieldErrors.sender}</small>}
                  </label>
                  <label className="manual-field">
                    <span>Payment Phone Number</span>
                    <input
                      className="manual-input"
                      value={paymentPhone}
                      onChange={(event) => setPaymentPhone(event.target.value)}
                      placeholder="03XXXXXXXXX"
                      maxLength={40}
                      aria-invalid={Boolean(fieldErrors.phone)}
                    />
                    {fieldErrors.phone && <small className="manual-error">{fieldErrors.phone}</small>}
                  </label>
                  <label className="manual-field">
                    <span>Transaction Reference {manualConfig.reference_required ? "" : "(optional)"}</span>
                    <input
                      className="manual-input"
                      value={reference}
                      onChange={(event) => setReference(event.target.value)}
                      placeholder="e.g. TXN123456789"
                      maxLength={120}
                      aria-invalid={Boolean(fieldErrors.reference)}
                    />
                    {fieldErrors.reference && <small className="manual-error">{fieldErrors.reference}</small>}
                  </label>
                  <div className="manual-field">
                    <span>Selected plan</span>
                    <div className="manual-readonly">{selectedManualPlan ? `${selectedManualPlan.name} • ${formatManualAmount(selectedManualPlan.amount, selectedManualPlan.currency)}` : "Choose a plan above"}</div>
                  </div>
                </div>

                <div className="manual-field">
                  <span>Payment Screenshot</span>
                  <div
                    className={`proof-dropzone${dragging ? " dragging" : ""}`}
                    onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
                    onDragLeave={() => setDragging(false)}
                    onDrop={(event) => {
                      event.preventDefault();
                      setDragging(false);
                      chooseFile(event.dataTransfer.files?.[0] ?? null);
                    }}
                  >
                    <input
                      ref={fileInputRef}
                      id="manual-proof"
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      hidden
                      onChange={(event) => chooseFile(event.target.files?.[0] ?? null)}
                    />
                    <span className="proof-icon"><Upload size={19} /></span>
                    <strong>Drag and drop your payment screenshot here</strong>
                    <small>JPG, PNG or WEBP • Maximum {manualConfig.max_upload_mb} MB</small>
                    <button type="button" className="outline-button" onClick={() => fileInputRef.current?.click()}>Choose screenshot</button>
                  </div>
                  {fieldErrors.screenshot && <small className="manual-error">{fieldErrors.screenshot}</small>}
                  {screenshot && (
                    <div className="proof-file">
                      {previewUrl && (
                        <Image src={previewUrl} alt="Selected payment proof preview" width={64} height={64} unoptimized />
                      )}
                      <div className="proof-file-copy"><strong>{screenshot.name}</strong><small>{(screenshot.size / 1024 / 1024).toFixed(2)} MB • Ready to upload</small></div>
                      <button type="button" className="proof-remove" onClick={() => { clearPreview(); setScreenshot(null); if (fileInputRef.current) fileInputRef.current.value = ""; }} aria-label="Remove screenshot"><X size={15} /></button>
                    </div>
                  )}
                </div>

                <div className="manual-form-footer">
                  <p>Pro activation happens only after an administrator verifies your payment. You can track the status below.</p>
                  <button
                    className="primary-button manual-submit"
                    type="submit"
                    disabled={manualBusy || hasPending || !accountConfigured}
                  >
                    {manualBusy ? <Loader2 size={15} className="wizard-spin" /> : <ShieldCheck size={15} />}
                    {manualBusy ? "Submitting..." : hasPending ? "Pending request already submitted" : "Submit Payment for Verification"}
                  </button>
                </div>
              </form>
            </>
          )}

          {manualRequests.length > 0 && (
            <div className="manual-requests">
              <h3>My payment requests</h3>
              <div className="billing-history-list">
                {manualRequests.map((row) => (
                  <div className="billing-history-row" key={row.id}>
                    <div>
                      <strong>{formatManualAmount(row.expected_amount, row.currency)}</strong>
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
                  <strong>{formatMoney(row.amount, row.currency)}</strong>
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
