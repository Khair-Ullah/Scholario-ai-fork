"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { Save, Upload, X } from "lucide-react";
import { PageHeader } from "@/admin/components/PageHeader";
import { Toast } from "@/admin/components/Toast";
import { adminApi } from "@/admin/api";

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

type ManualSettings = {
  currency?: string;
  instructions?: string;
  reference_required?: boolean;
  max_upload_mb?: number;
  methods?: ManualMethod[];
  plans?: Record<string, { amount: number; currency: string; days?: number }>;
};

export default function AdminSettingsPage() {
  const [flags, setFlags] = useState<Record<string, boolean>>({});
  const [limits, setLimits] = useState<Record<string, number>>({});
  const [manual, setManual] = useState<ManualSettings>({});
  const [aiProvider, setAiProvider] = useState("mock");
  const [toast, setToast] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    adminApi
      .getSettings()
      .then((settings) => {
        if (!active) return;
        setFlags(settings.flags ?? {});
        setLimits(settings.limits ?? {});
        setManual((settings as any).manual_payments ?? {});
        setAiProvider(settings.ai_provider);
      })
      .catch((cause) => { if (active) setError(cause instanceof Error ? cause.message : "Could not load settings."); });
    return () => { active = false; };
  }, []);

  async function save() {
    setError("");
    try {
      await adminApi.updateSettings({ flags, limits, ai_provider: aiProvider, manual_payments: manual } as any);
      setToast("Settings saved.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not save settings.");
    }
  }

  function setMethod(index: number, patch: Partial<ManualMethod>) {
    setManual((current) => {
      const methods = [...(current.methods ?? [])];
      methods[index] = { ...methods[index], ...patch };
      return { ...current, methods };
    });
  }

  function uploadQr(index: number, file: File | undefined) {
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setError("QR code must be an image file.");
      return;
    }
    if (file.size > 1024 * 1024) {
      setError("QR code must be 1 MB or smaller.");
      return;
    }
    setError("");
    const reader = new FileReader();
    reader.onload = () => setMethod(index, { qr_image: String(reader.result || "") });
    reader.readAsDataURL(file);
  }

  const methods = manual.methods ?? [];
  const monthly = manual.plans?.pro_monthly;
  const yearly = manual.plans?.pro_yearly;

  return (
    <div className="admin-page">
      <PageHeader
        eyebrow="PLATFORM"
        title="Settings"
        description="Feature flags, plan limits, and manual payment configuration. Changes take effect immediately."
        actions={<button className="admin-btn primary" onClick={() => void save()}><Save size={15} /> Save settings</button>}
      />
      {error && <p className="form-error" role="alert">{error}</p>}
      <Toast text={toast} onHide={() => setToast("")} />

      <section className="admin-box">
        <h3>AI provider</h3>
        <label className="admin-label">
          Active provider
          <select className="admin-select" value={aiProvider} onChange={(e) => setAiProvider(e.target.value)}>
            <option value="mock">Mock (no API key)</option>
            <option value="openai">OpenAI</option>
            <option value="gemini">Gemini</option>
          </select>
        </label>
      </section>

      <section className="admin-box">
        <h3>Feature flags</h3>
        <div className="admin-flag-list">
          <FlagRow label="New registrations" hint="Allow students to create accounts." checked={!!flags.registration_enabled} onChange={(v) => setFlags((cur) => ({ ...cur, registration_enabled: v }))} />
          <FlagRow label="AI advisor" hint="Enable AI chat, review and matching tools." checked={!!flags.ai_enabled} onChange={(v) => setFlags((cur) => ({ ...cur, ai_enabled: v }))} />
          <FlagRow label="Announcements" hint="Allow sending in-app announcements." checked={!!flags.announcements_enabled} onChange={(v) => setFlags((cur) => ({ ...cur, announcements_enabled: v }))} />
          <FlagRow label="Stripe checkout visible" hint="Show online card checkout to students. Keep off while using manual verification only." checked={!!flags.stripe_checkout_visible} onChange={(v) => setFlags((cur) => ({ ...cur, stripe_checkout_visible: v }))} />
          <FlagRow label="Manual payments enabled" hint="Let students submit Easypaisa, JazzCash, and NayaPay payment proofs." checked={!!flags.manual_payments_enabled} onChange={(v) => setFlags((cur) => ({ ...cur, manual_payments_enabled: v }))} />
        </div>
      </section>

      <section className="admin-box">
        <h3>Plan limits</h3>
        <div className="admin-limit-grid">
          <label className="admin-label">Free match results<input type="number" className="admin-input" value={limits.free_results ?? ""} onChange={(e) => setLimits((cur) => ({ ...cur, free_results: Number(e.target.value) }))} /></label>
          <label className="admin-label">Pro match results<input type="number" className="admin-input" value={limits.pro_results ?? ""} onChange={(e) => setLimits((cur) => ({ ...cur, pro_results: Number(e.target.value) }))} /></label>
          <label className="admin-label">Free saved documents<input type="number" className="admin-input" value={limits.free_documents ?? ""} onChange={(e) => setLimits((cur) => ({ ...cur, free_documents: Number(e.target.value) }))} /></label>
        </div>
      </section>

      <section className="admin-box">
        <h3>Manual payment methods</h3>
        <p>Configure the receiving details shown to students for each transfer method. Prices are fixed by the trusted backend plan configuration.</p>
        <div className="admin-limit-grid">
          <label className="admin-label">Currency<input className="admin-input" value={manual.currency ?? "PKR"} onChange={(e) => setManual({ ...manual, currency: e.target.value.toUpperCase() })} /></label>
          <label className="admin-label">Max upload MB<input type="number" className="admin-input" value={manual.max_upload_mb ?? 5} onChange={(e) => setManual({ ...manual, max_upload_mb: Number(e.target.value) })} /></label>
        </div>
        <label className="admin-label" style={{ marginTop: 12 }}>Student instructions<textarea className="admin-input" value={manual.instructions ?? ""} onChange={(e) => setManual({ ...manual, instructions: e.target.value })} /></label>
        <div className="admin-limit-grid" style={{ marginTop: 12 }}>
          <label className="admin-label">Pro Monthly — PKR 500 / 31 days<input className="admin-input" value={monthly?.amount ?? 500} readOnly /></label>
          <label className="admin-label">Pro Yearly — PKR 1,000 / 365 days<input className="admin-input" value={yearly?.amount ?? 1000} readOnly /></label>
        </div>
        <div style={{ marginTop: 16, display: "grid", gap: 12 }}>
          {methods.map((method, index) => (
            <div key={method.id || index} className="admin-box" style={{ margin: 0 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <Image src={method.logo_url || `/images/payment-methods/${method.id}.png`} alt={`${method.label || method.id} logo`} width={78} height={30} unoptimized style={{ objectFit: "contain" }} />
                  <strong>{method.label || method.id}</strong>
                </div>
                <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" checked={!!method.enabled} onChange={(e) => setMethod(index, { enabled: e.target.checked })} /> Enabled</label>
              </div>
              <div className="admin-limit-grid" style={{ marginTop: 10 }}>
                <label className="admin-label">Label<input className="admin-input" value={method.label ?? ""} onChange={(e) => setMethod(index, { label: e.target.value })} /></label>
                <label className="admin-label">Account title<input className="admin-input" value={method.account_title ?? ""} onChange={(e) => setMethod(index, { account_title: e.target.value })} /></label>
                <label className="admin-label">Account number<input className="admin-input" value={method.account_number ?? ""} onChange={(e) => setMethod(index, { account_number: e.target.value })} /></label>
              </div>
              <label className="admin-label" style={{ marginTop: 10 }}>Instructions<input className="admin-input" value={method.instructions ?? ""} onChange={(e) => setMethod(index, { instructions: e.target.value })} /></label>
              <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 10, flexWrap: "wrap" }}>
                <label className="admin-btn" style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
                  <Upload size={14} /> Upload QR
                  <input type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={(e) => uploadQr(index, e.target.files?.[0])} />
                </label>
                {method.qr_image && <button type="button" className="admin-btn" onClick={() => setMethod(index, { qr_image: "" })}><X size={14} /> Remove QR</button>}
                {method.qr_image && (
                  <Image src={method.qr_image} alt={`${method.label || method.id} QR code`} width={54} height={54} unoptimized style={{ objectFit: "contain", border: "1px solid #dfe8e2", borderRadius: 6 }} />
                )}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function FlagRow({ label, hint, checked, onChange }: { label: string; hint: string; checked: boolean; onChange: (value: boolean) => void }) {
  return (
    <label className="admin-flag-row">
      <div>
        <strong>{label}</strong>
        <p>{hint}</p>
      </div>
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
    </label>
  );
}
