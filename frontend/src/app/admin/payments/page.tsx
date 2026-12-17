"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { Check, Download, Eye, Loader2, Sparkles, X } from "lucide-react";
import { PageHeader } from "@/admin/components/PageHeader";
import { Toast } from "@/admin/components/Toast";
import { adminApi, type ManualPaymentRequest, type PaymentsSummary } from "@/admin/api";
import { API_URL } from "@/lib/api";

function formatMoney(amount: number | null, currency: string | null) {
  if (amount == null) return "-";
  return new Intl.NumberFormat("en-US", { style: "currency", currency: (currency || "USD").toUpperCase(), maximumFractionDigits: 2 }).format(amount);
}

type ProofPreview = {
  downloadUrl: string;
  previewUrl: string;
  name: string;
  user: string;
  detail: string;
};


export default function AdminPaymentsPage() {
  const [data, setData] = useState<PaymentsSummary | null>(null);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [busy, setBusy] = useState("");
  const [grant, setGrant] = useState({ user_id: "", plan: "pro", expires_at: "" });
  const [transfer, setTransfer] = useState({ reference: "", user_id: "", note: "" });
  const [reviewNotes, setReviewNotes] = useState<Record<number, string>>({});
  const [proof, setProof] = useState<ProofPreview | null>(null);
  const [proofBusy, setProofBusy] = useState(false);
  const [proofFailed, setProofFailed] = useState(false);

  async function load() {
    setError("");
    try { setData(await adminApi.payments()); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not load payment overview."); }
  }

  useEffect(() => {
    let active = true;
    adminApi.payments()
      .then((loaded) => { if (active) setData(loaded); })
      .catch((cause) => { if (active) setError(cause instanceof Error ? cause.message : "Could not load payment overview."); });
    return () => { active = false; };
  }, []);

  async function grantPlan() {
    setBusy("grant"); setError("");
    try {
      await adminApi.grantPlan({ user_id: Number(grant.user_id), plan: grant.plan as "free" | "pro", expires_at: grant.expires_at || null });
      setToast(`Granted ${grant.plan} to user ${grant.user_id}.`);
      setGrant({ user_id: "", plan: "pro", expires_at: "" });
      await load();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not grant plan."); }
    finally { setBusy(""); }
  }

  async function decide(reference: string, approve: boolean) {
    setBusy(reference); setError("");
    try {
      await adminApi.approveTransfer({ reference, approve, user_id: transfer.user_id ? Number(transfer.user_id) : undefined, note: transfer.note || undefined });
      setToast(approve ? `Recorded transfer approval note for ${reference}.` : `Recorded transfer rejection note for ${reference}.`);
      setTransfer({ reference: "", user_id: "", note: "" });
      await load();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not process transfer."); }
    finally { setBusy(""); }
  }

  async function reviewManual(row: ManualPaymentRequest, approve: boolean) {
    const note = (reviewNotes[row.id] || "").trim();
    if (!approve && !note) { setError("Please add a rejection reason before rejecting."); return; }
    setBusy(`manual-${row.id}`); setError("");
    try {
      if (approve) await adminApi.approveManualPayment(row.id, { note: note || undefined });
      else await adminApi.rejectManualPayment(row.id, { rejection_reason: note, note });
      setToast(approve ? `Approved payment request #${row.id}.` : `Rejected payment request #${row.id}.`);
      await load();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not review payment request."); }
    finally { setBusy(""); }
  }

  function openProof(row: ManualPaymentRequest) {
    if (!row.proof_url) return;
    const separator = row.proof_url.includes("?") ? "&" : "?";
    setProofFailed(false);
    setProof({
      downloadUrl: row.proof_url,
      previewUrl: `${row.proof_url}${separator}inline=1`,
      name: row.proof_filename || `payment-proof-${row.id}`,
      user: row.user_name || row.user_email || `User ${row.user_id}`,
      detail: `${row.payment_method} • ${formatMoney(row.expected_amount, row.currency)} • ${row.transaction_reference || "No reference"}`,
    });
  }

  async function downloadProof() {
    if (!proof) return;
    setProofBusy(true); setError("");
    try {
      const response = await fetch(`${API_URL}${proof.downloadUrl}`, { credentials: "include", cache: "no-store" });
      if (!response.ok) throw new Error("Could not download the proof.");
      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = objectUrl;
      link.download = proof.name;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 0);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not download the proof.");
    } finally {
      setProofBusy(false);
    }
  }

  useEffect(() => {
    if (!proof) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setProof(null);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [proof]);

  const history = data?.history ?? [];
  const payments = data?.payments ?? [];
  const revenue = data?.revenue ?? [];
  const manualRequests = data?.manual_requests ?? [];
  const pendingManual = manualRequests.filter((r) => r.status === "pending");

  return (
    <div className="admin-page admin-payments-page">
      <PageHeader eyebrow="REVENUE & ACCESS" title="Payments" description="Verify manual Easypaisa, JazzCash, and NayaPay payments and manage Pro access." />
      {error && <p className="form-error" role="alert">{error}</p>}
      <Toast text={toast} onHide={() => setToast("")} />

      <div className="admin-stat-grid">
        <div className="admin-stat"><span><Sparkles size={17} /></span><small>Pending verifications</small><strong>{pendingManual.length.toLocaleString()}</strong></div>
        <div className="admin-stat"><span><Sparkles size={17} /></span><small>Pro accounts</small><strong>{data?.plan_counts?.pro?.toLocaleString() ?? "-"}</strong></div>
        <div className="admin-stat"><span><Sparkles size={17} /></span><small>Disabled accounts</small><strong>{data?.disabled?.toLocaleString() ?? "-"}</strong></div>
      </div>

      <section className="admin-box">
        <h3>Payment verification</h3>
        <p>Review submitted Easypaisa, JazzCash, and NayaPay proofs. Approving activates Pro and creates a manual payment ledger row. Rejecting requires a reason.</p>
        <div className="admin-table-wrap" role="region" aria-label="Scrollable payment table" tabIndex={0}>
          <table className="admin-table">
            <thead><tr><th>User</th><th>Plan</th><th>Expected amount</th><th>Method</th><th>Reference</th><th>Proof</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              {manualRequests.map((row) => (
                <tr key={row.id}>
                  <td><strong>{row.user_name || row.user_email || `User ${row.user_id}`}</strong><div className="admin-thumb">{row.user_email}</div></td>
                  <td>{row.plan_id.replaceAll("_", " ")}</td>
                  <td>{formatMoney(row.expected_amount, row.currency)}</td>
                  <td>{row.payment_method.charAt(0).toUpperCase() + row.payment_method.slice(1)}<div className="admin-thumb">{row.sender_name} / {row.sender_phone}</div></td>
                  <td><span className="admin-thumb">{row.transaction_reference || "-"}</span></td>
                  <td><button type="button" className="admin-btn admin-proof-button" onClick={() => openProof(row)} aria-label={`View proof for request ${row.id}`}><Eye size={14} />View proof</button></td>
                  <td><span className={`admin-payment-status ${row.status}`}>{row.status}</span>{row.rejection_reason && <div className="admin-thumb">{row.rejection_reason}</div>}</td>
                  <td>
                    {row.status === "pending" ? (
                      <div className="admin-review-actions">
                        <input placeholder="Note / rejection reason" value={reviewNotes[row.id] || ""} onChange={(e) => setReviewNotes({ ...reviewNotes, [row.id]: e.target.value })} />
                        <div>
                          <button className="admin-btn primary" disabled={busy === `manual-${row.id}`} onClick={() => void reviewManual(row, true)}><Check size={14} />Approve</button>
                          <button className="admin-btn danger" disabled={busy === `manual-${row.id}`} onClick={() => void reviewManual(row, false)}><X size={14} />Reject</button>
                        </div>
                      </div>
                    ) : <span className="admin-thumb">{row.reviewed_by_email || "Reviewed"}</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {manualRequests.length === 0 && <div className="admin-empty">No manual payment requests yet.</div>}
        </div>
      </section>

      <section className="admin-box">
        <h3>Grant a plan manually</h3>
        <div className="admin-announce-form admin-announce-row">
          <input type="number" placeholder="User ID" value={grant.user_id} onChange={(e) => setGrant({ ...grant, user_id: e.target.value })} />
          <select value={grant.plan} onChange={(e) => setGrant({ ...grant, plan: e.target.value })}><option value="pro">Pro</option><option value="free">Free</option></select>
          <input type="date" value={grant.expires_at} onChange={(e) => setGrant({ ...grant, expires_at: e.target.value })} />
          <button className="admin-btn primary" disabled={busy === "grant" || !grant.user_id} onClick={() => void grantPlan()}>{busy === "grant" ? "Granting..." : "Grant plan"}</button>
        </div>
      </section>

      <section className="admin-box">
        <h3>Transfer audit record (does not activate Pro)</h3>
        <p>{data?.note}</p>
        <div className="admin-announce-form admin-announce-row">
          <input placeholder="Reference" value={transfer.reference} onChange={(e) => setTransfer({ ...transfer, reference: e.target.value })} />
          <input type="number" placeholder="User ID (optional)" value={transfer.user_id} onChange={(e) => setTransfer({ ...transfer, user_id: e.target.value })} />
          <input placeholder="Note" value={transfer.note} onChange={(e) => setTransfer({ ...transfer, note: e.target.value })} />
          <button className="admin-btn primary" disabled={busy !== "" || !transfer.reference} onClick={() => void decide(transfer.reference, true)}>Record approval</button>
          <button className="admin-btn danger" disabled={busy !== "" || !transfer.reference} onClick={() => void decide(transfer.reference, false)}>Record rejection</button>
        </div>
      </section>

      <section className="admin-box">
        <h3>Payment ledger</h3>
        <p>{revenue.length > 0 ? revenue.map((item) => `${item.count} paid ${item.currency.toUpperCase()} ${item.amount.toFixed(2)}`).join(" • ") : "No completed payments recorded yet."}</p>
        <div className="admin-table-wrap" role="region" aria-label="Scrollable payment table" tabIndex={0}>
          <table className="admin-table">
            <thead><tr><th>User</th><th>Provider</th><th>Plan</th><th>Amount</th><th>Status</th><th>Reference</th><th>When</th></tr></thead>
            <tbody>
              {payments.map((payment) => (
                <tr key={payment.id}>
                  <td>{payment.user_id ?? "guest"}</td>
                  <td>{payment.provider}</td>
                  <td>{payment.plan ?? "-"}</td>
                  <td>{formatMoney(payment.amount, payment.currency)}</td>
                  <td><strong>{payment.status}</strong></td>
                  <td><span className="admin-thumb">{payment.reference}</span></td>
                  <td>{payment.created_at ? new Date(payment.created_at).toLocaleString() : "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {payments.length === 0 && <div className="admin-empty">No payments yet.</div>}
        </div>
      </section>

      <section className="admin-box">
        <h3>Recent payment activity</h3>
        <div className="admin-table-wrap" role="region" aria-label="Scrollable payment table" tabIndex={0}>
          <table className="admin-table">
            <thead><tr><th>Action</th><th>By</th><th>When</th><th>Details</th></tr></thead>
            <tbody>
              {history.map((entry) => (
                <tr key={entry.id}>
                  <td><strong>{entry.action}</strong></td>
                  <td>{entry.actor_email ?? "system"}</td>
                  <td>{entry.created_at ? new Date(entry.created_at).toLocaleString() : "-"}</td>
                  <td><span className="admin-thumb">{entry.diff ? JSON.stringify(entry.diff).slice(0, 80) : "-"}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
          {history.length === 0 && <div className="admin-empty">No payment actions recorded yet.</div>}
        </div>
      </section>

      {proof && (
        <div className="admin-proof-layer" role="dialog" aria-modal="true" aria-label="Payment proof" onClick={() => setProof(null)}>
          <div className="admin-proof-modal" onClick={(event) => event.stopPropagation()}>
            <div className="admin-proof-modal-head">
              <div>
                <p className="admin-eyebrow">PAYMENT PROOF</p>
                <h3>{proof.name}</h3>
                <p>{proof.user} · {proof.detail}</p>
              </div>
              <button type="button" className="admin-icon-btn" onClick={() => setProof(null)} aria-label="Close proof preview"><X size={17} /></button>
            </div>
            <div className="admin-proof-modal-body">
              {!proofFailed && (
                <Image
                  src={proof.previewUrl}
                  alt={`Payment proof submitted by ${proof.user}`}
                  width={1200}
                  height={900}
                  unoptimized
                  onError={() => setProofFailed(true)}
                />
              )}
              {proofFailed && <p className="admin-proof-error">Preview unavailable. Use the download button to open the original file.</p>}
            </div>
            <div className="admin-proof-modal-foot">
              <button type="button" className="admin-btn" disabled={proofBusy} onClick={() => void downloadProof()}>
                {proofBusy ? <Loader2 size={14} className="wizard-spin" /> : <Download size={14} />}
                {proofBusy ? "Downloading..." : "Download proof"}
              </button>
              <button type="button" className="admin-btn primary" onClick={() => setProof(null)}>Done</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
