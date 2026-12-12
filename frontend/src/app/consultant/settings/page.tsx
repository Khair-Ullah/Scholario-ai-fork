"use client";

import { FormEvent, useState } from "react";
import { PageHeader } from "@/admin/components/PageHeader";
import { Toast } from "@/admin/components/Toast";
import { consultantApi } from "@/consultant/api";
import { signOut } from "@/lib/api";
import { PASSWORD_STRENGTH_LABELS, passwordScore } from "@/lib/password";

export default function ConsultantSettingsPage() {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [changed, setChanged] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  const score = passwordScore(newPassword);

  async function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (newPassword !== confirmPassword) {
      setError("New password and confirmation do not match.");
      return;
    }
    if (newPassword.length < 8) {
      setError("New password must be at least 8 characters.");
      return;
    }
    setBusy(true);
    try {
      await consultantApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setChanged(true);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setToast("Password updated. Please sign in with your new password.");
      window.setTimeout(() => {
        void signOut("/consultant/login");
      }, 1500);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not update your password.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="admin-page">
      <PageHeader
        eyebrow="ACCOUNT SECURITY"
        title="Settings"
        description="Change the password for your consultant account. You can update it whenever you need to."
      />
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      <Toast text={toast} onHide={() => setToast("")} />

      <section className="admin-box">
        <h3>Change password</h3>
        <form className="admin-form" onSubmit={changePassword}>
          <label>
            Current password
            <input
              type="password"
              autoComplete="current-password"
              required
              value={currentPassword}
              onChange={(event) => setCurrentPassword(event.target.value)}
              disabled={busy || changed}
            />
          </label>
          <label>
            New password
            <input
              type="password"
              autoComplete="new-password"
              minLength={8}
              maxLength={128}
              required
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              disabled={busy || changed}
            />
          </label>
          <p className="admin-thumb">
            {newPassword ? `Strength: ${PASSWORD_STRENGTH_LABELS[score]}` : "Use 8 or more characters."}
          </p>
          <label>
            Confirm new password
            <input
              type="password"
              autoComplete="new-password"
              minLength={8}
              maxLength={128}
              required
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              disabled={busy || changed}
            />
          </label>
          <button className="admin-btn primary" disabled={busy || changed}>
            {busy ? "Updating..." : changed ? "Password updated" : "Update password"}
          </button>
        </form>
        <p className="admin-thumb">
          After the change you will be signed out and must sign in again with your new password.
        </p>
      </section>
    </div>
  );
}
