"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useAuth } from "@/components/providers/auth-provider";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ApiError } from "@/lib/api/client";
import type { PersonaType } from "@/lib/api/types";

const PERSONAS: { value: PersonaType; label: string }[] = [
  { value: "student", label: "College Student / Placement Prep" },
  { value: "intern", label: "Internship Seeker" },
  { value: "fresher", label: "Fresher / Recent Graduate" },
  { value: "developer", label: "Software Developer" },
  { value: "experienced", label: "Experienced Professional" },
];

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [persona, setPersona] = useState<PersonaType>("developer");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<{ message: string; traceId?: string } | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register({ full_name: fullName, email, password, persona });
      router.push("/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        setError({ message: err.message, traceId: err.traceId });
      } else {
        setError({ message: "Unable to reach the CareerPilot API server." });
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col justify-between bg-[var(--bg-canvas)] p-4 sm:p-6">
      <div className="mx-auto flex w-full max-w-md items-center justify-between">
        <Link href="/" className="flex items-center gap-2 text-sm font-bold">
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-violet-600 to-blue-600 text-white">
            <Sparkles className="h-3.5 w-3.5" />
          </span>
          CareerPilot AI
        </Link>
        <ThemeToggle />
      </div>

      <Card className="mx-auto my-8 w-full max-w-md p-6 sm:p-8">
        <div className="mb-6 space-y-1">
          <h1 className="text-xl font-bold tracking-tight">Create your account</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400">
            Initialize your Master Profile and career readiness workspace.
          </p>
        </div>

        {error && (
          <Alert
            className="mb-4"
            title="Registration failed"
            message={error.message}
            traceId={error.traceId}
          />
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="reg-name" className="text-xs font-medium">
              Full name
            </label>
            <Input
              id="reg-name"
              required
              placeholder="Ada Lovelace"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="reg-email" className="text-xs font-medium">
              Email address
            </label>
            <Input
              id="reg-email"
              type="email"
              required
              autoComplete="email"
              placeholder="ada@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="reg-password" className="text-xs font-medium">
              Password (minimum 8 characters)
            </label>
            <Input
              id="reg-password"
              type="password"
              required
              minLength={8}
              autoComplete="new-password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="reg-persona" className="text-xs font-medium">
              Career track
            </label>
            <select
              id="reg-persona"
              value={persona}
              onChange={(e) => setPersona(e.target.value as PersonaType)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-violet-500 focus:outline-none dark:border-white/10 dark:bg-[#18181f] dark:text-zinc-100"
            >
              {PERSONAS.map((p) => (
                <option key={p.value} value={p.value}>
                  {p.label}
                </option>
              ))}
            </select>
          </div>

          <Button type="submit" className="w-full" disabled={submitting}>
            {submitting ? "Creating workspace..." : "Create Account"}
          </Button>
        </form>

        <p className="mt-5 text-center text-xs text-zinc-500 dark:text-zinc-400">
          Already have an account?{" "}
          <Link href="/login" className="font-medium text-violet-600 hover:underline dark:text-violet-400">
            Sign in
          </Link>
        </p>
      </Card>

      <div />
    </div>
  );
}
