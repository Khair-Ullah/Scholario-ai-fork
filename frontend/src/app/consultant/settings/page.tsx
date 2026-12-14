"use client";

import { FormEvent, useEffect, useState } from "react";
import { ShieldCheck, UserCircle } from "lucide-react";
import { PageHeader } from "@/admin/components/PageHeader";
import { Toast } from "@/admin/components/Toast";
import { MfaPanel } from "@/admin/components/MfaPanel";
import { consultantApi, type ConsultantProfile } from "@/consultant/api";
import { signOut } from "@/lib/api";
import { PASSWORD_STRENGTH_LABELS, passwordScore } from "@/lib/password";

type SettingsTab = "profile" | "security";

const TABS: { value: SettingsTab; label: string }[] = [
  { value: "profile", label: "Profile" },
  { value: "security", label: "Password & 2FA" },
];

export default function ConsultantSettingsPage() {
  const [tab, setTab] = useState<SettingsTab>("profile");
  const [toast, setToast] = useState("");

  const [profile, setProfile] = useState<ConsultantProfile | null>(null);
  const [fullName, setFullName] = useState("");
  const [loadingProfile, setLoadingProfile] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileError, setProfileError] = useState("");

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordBusy, setPasswordBusy] = useState(false);
  const [passwordChanged, setPasswordChanged] = useState(false);
  const [passwordError, setPasswordError] = useState("");

  const score = passwordScore(newPassword);

  useEffect(() => {
    let active = true;
    consultantApi
      .getProfile()
      .then((loaded) => {
        if (!active) return;
        setProfile(loaded);
        setFullName(loaded.full_name);
      })
      .catch((cause) => {
        if (active) setProfileError(cause instanceof Error ? cause.message : "Could not load profile.");
      })
      .finally(() => {
        if (active) setLoadingProfile(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setProfileError("");
    setSavingProfile(true);
    try {
      await consultantApi.updateProfile({ full_name: fullName });
      setProfile((current) => (current ? { ...current, full_name: fullName } : current));
      setToast("Profile updated.");
    } catch (cause) {
      setProfileError(cause instanceof Error ? cause.message : "Could not update profile.");
    } finally {
      setSavingProfile(false);
    }
  }

  async function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPasswordError("");
    if (newPassword !== confirmPassword) {
      setPasswordError("New password and confirmation do not match.");
      return;
    }
    if (newPassword.length < 8) {
      setPasswordError("New password must be at least 8 characters.");
      return;
    }
    setPasswordBusy(true);
    try {
      await consultantApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setPasswordChanged(true);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setToast("Password updated. Please sign in with your new password.");
      window.setTimeout(() => {
        void signOut("/consultant/login");
      }, 1500);
    } catch (cause) {
      setPasswordError(cause instanceof Error ? cause.message : "Could not update your password.");
    } finally {
      setPasswordBusy(false);
    }
  }

  return (
    <div className="admin-page">
      <PageHeader
        eyebrow="ACCOUNT SETTINGS"
        title="Settings"
        description="Manage your consultant profile, password, and sign-in security."
      />
      <Toast text={toast} onHide={() => setToast("")} />

      <div className="admin-tabs" role="tablist" aria-label="Consultant settings">
        {TABS.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            role="tab"
            aria-selected={tab === value}
            className={tab === value ? "active" : ""}
            onClick={() => setTab(value)}
          >
            {label}
          </button>
        ))}
      </div>

      <div hidden={tab !== "profile"}>
        <section className="admin-box">
          <h3>
            <UserCircle size={16} /> Profile
          </h3>
          {profileError && (
            <p className="form-error" role="alert">
              {profileError}
            </p>
          )}
          {loadingProfile ? (
            <p className="admin-thumb">Loading profile…</p>
          ) : (
            <div className="admin-form">
              <label>
                Email
                <input value={profile?.email ?? ""} disabled readOnly />
              </label>
              <form onSubmit={saveProfile}>
                <label>
                  Full name
                  <input
                    required
                    value={fullName}
                    onChange={(event) => setFullName(event.target.value)}
                    disabled={savingProfile}
                  />
                </label>
                <button className="admin-btn primary" disabled={savingProfile || !profile}>
                  {savingProfile ? "Saving..." : "Save changes"}
                </button>
              </form>
              {profile?.last_login_at && (
                <p className="admin-thumb">Last sign-in {new Date(profile.last_login_at).toLocaleString()}</p>
              )}
            </div>
          )}
        </section>
      </div>

      <div hidden={tab !== "security"}>
        <div className="admin-page">
          <section className="admin-box">
            <h3>
              <ShieldCheck size={16} /> Change password
            </h3>
            {passwordError && (
              <p className="form-error" role="alert">
                {passwordError}
              </p>
            )}
            <form className="admin-form" onSubmit={changePassword}>
              <label>
                Current password
                <input
                  type="password"
                  autoComplete="current-password"
                  required
                  value={currentPassword}
                  onChange={(event) => setCurrentPassword(event.target.value)}
                  disabled={passwordBusy || passwordChanged}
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
                  disabled={passwordBusy || passwordChanged}
                />
              </label>
              <p className="admin-thumb">
                {newPassword
                  ? `Strength: ${PASSWORD_STRENGTH_LABELS[score]}`
                  : "Use 8 or more characters."}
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
                  disabled={passwordBusy || passwordChanged}
                />
              </label>
              <button className="admin-btn primary" disabled={passwordBusy || passwordChanged}>
                {passwordBusy ? "Updating..." : passwordChanged ? "Password updated" : "Update password"}
              </button>
            </form>
            <p className="admin-thumb">
              After the change you will be signed out and must sign in again with your new password.
            </p>
          </section>

          <MfaPanel />
        </div>
      </div>
    </div>
  );
}
