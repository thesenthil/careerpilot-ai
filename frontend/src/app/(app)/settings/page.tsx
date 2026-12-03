"use client";

import { useTheme } from "@/components/providers/theme-provider";
import { useEffect, useState, type FormEvent } from "react";
import { useAuth } from "@/components/providers/auth-provider";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { authApi } from "@/lib/api/auth";
import { ApiError } from "@/lib/api/client";
import { interviewsApi } from "@/lib/api/interviews";
import type { ConsentRecord, ConsentType, PersonaType, ThemeType } from "@/lib/api/types";

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const { setTheme } = useTheme();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [persona, setPersona] = useState<PersonaType>(user?.persona || "developer");
  const [language, setLanguage] = useState(user?.preferred_language || "en");
  const [themePref, setThemePref] = useState<ThemeType>(user?.theme_preference || "dark");
  const [consents, setConsents] = useState<ConsentRecord[]>([]);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<{ variant: "success" | "error"; message: string } | null>(
    null
  );

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setPersona(user.persona);
      setLanguage(user.preferred_language);
      setThemePref(user.theme_preference);
    }
    void authApi
      .listConsents()
      .then(setConsents)
      .catch(() => setConsents([]));
  }, [user]);

  async function handleSavePreferences(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setNotice(null);
    try {
      await authApi.updateMe({
        full_name: fullName,
        persona,
        preferred_language: language,
        theme_preference: themePref,
      });
      setTheme(themePref);
      await refreshUser();
      setNotice({ variant: "success", message: "Account preferences updated." });
    } catch (err) {
      setNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to save preferences.",
      });
    } finally {
      setSaving(false);
    }
  }

  async function toggleConsent(consentType: ConsentType, granted: boolean) {
    setNotice(null);
    try {
      const updated = await authApi.updateConsent({ consent_type: consentType, granted });
      setConsents((prev) =>
        prev.map((c) => (c.consent_type === updated.consent_type ? updated : c))
      );
      setNotice({
        variant: "success",
        message: `Privacy consent '${consentType}' ${granted ? "enabled" : "disabled"}.`,
      });
    } catch (err) {
      setNotice({
        variant: "error",
        message: err instanceof ApiError ? err.message : "Failed to update consent.",
      });
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings &amp; Privacy</h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400">
          Manage your account preferences, theme, and explicit data/voice consents.
        </p>
      </div>

      {notice && <Alert variant={notice.variant} message={notice.message} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <div>
              <CardTitle>Account &amp; Workspace Preferences</CardTitle>
              <CardDescription>Persisted in PostgreSQL across sessions.</CardDescription>
            </div>
          </CardHeader>
          <form onSubmit={handleSavePreferences} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium">Full Name</label>
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label className="text-xs font-medium">Persona</label>
                <select
                  value={persona}
                  onChange={(e) => setPersona(e.target.value as PersonaType)}
                  className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
                >
                  <option value="student">Student</option>
                  <option value="intern">Intern</option>
                  <option value="fresher">Fresher</option>
                  <option value="developer">Developer</option>
                  <option value="experienced">Experienced</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium">Theme</label>
                <select
                  value={themePref}
                  onChange={(e) => setThemePref(e.target.value as ThemeType)}
                  className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
                >
                  <option value="dark">Dark (Default)</option>
                  <option value="light">Light</option>
                </select>
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium">Preferred Language</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
              >
                <option value="en">English (en)</option>
                <option value="hi">Hindi (hi)</option>
                <option value="ta">Tamil (ta)</option>
                <option value="es">Spanish (es)</option>
                <option value="fr">French (fr)</option>
                <option value="de">German (de)</option>
              </select>
            </div>

            <Button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Save Preferences"}
            </Button>
          </form>
        </Card>

        <Card>
          <CardHeader>
            <div>
              <CardTitle>Explicit Privacy Consents</CardTitle>
              <CardDescription>
                Voice audio recording is disabled by default until you opt in.
              </CardDescription>
            </div>
            <Badge tone="emerald">User Controlled</Badge>
          </CardHeader>
          <div className="space-y-3">
            {consents.map((c) => (
              <div
                key={c.consent_type}
                className="flex items-center justify-between rounded-lg border border-zinc-200/80 p-3.5 dark:border-white/10"
              >
                <div>
                  <p className="font-mono text-xs font-semibold">{c.consent_type}</p>
                  <p className="text-xs text-zinc-500 dark:text-zinc-400">
                    {c.granted ? "Currently enabled" : "Currently disabled"}
                  </p>
                </div>
                <Button
                  size="sm"
                  variant={c.granted ? "outline" : "primary"}
                  onClick={() => void toggleConsent(c.consent_type as ConsentType, !c.granted)}
                >
                  {c.granted ? "Revoke" : "Enable"}
                </Button>
              </div>
            ))}
          </div>
          <div className="pt-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() =>
                void interviewsApi.purgeAllAudio().then((res) =>
                  setNotice({
                    variant: "success",
                    message: `Deleted ${res.deleted_count} saved opt-in interview audio clip(s).`,
                  })
                )
              }
            >
              Delete All Saved Interview Audio
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
}
