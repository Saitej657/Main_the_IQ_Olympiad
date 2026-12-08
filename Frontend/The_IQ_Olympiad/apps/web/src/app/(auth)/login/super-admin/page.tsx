"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Loader2, Shield } from "lucide-react";

import {
  AuthFieldLabel,
  PasswordInput,
  SuperAdminAuthShell,
  authInputClassLg,
} from "../../common";
import { ApiError, loginSuperAdmin } from "@/lib/api";
import { setAccessToken } from "@/lib/auth/token-storage";


export default function SuperAdminLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const result = await loginSuperAdmin({
        email: email.trim().toLowerCase(),
        password,
      });

      if (!result.user.roles.includes("SUPER_ADMIN")) {
        setError("This account does not have Super Admin access.");
        return;
      }

      setAccessToken(result.accessToken, "super-admin");
      router.replace("/dashboard/super-admin");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to sign in. Check your credentials and try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <SuperAdminAuthShell
      eyebrow="Secure sign-in"
      title="Command the Olympiad platform."
      subtitle="Sign in with your Super Admin credentials to manage schools, exams, AI generation, and platform settings."
    >
      <div className="mb-6">
        <span className="mb-3 inline-flex items-center gap-1.5 rounded-full bg-[#3B1EAE]/10 px-3 py-1 text-[11px] font-extrabold uppercase tracking-wider text-[#3B1EAE]">
          <Shield className="size-3.5" />
          Super Admin Login
        </span>
        <h2 className="text-2xl font-black tracking-tight text-slate-900">
          Welcome back
        </h2>
        <p className="mt-1.5 text-sm font-medium text-slate-500">
          Use your authorised email and password to access the control portal.
        </p>
      </div>

      <form onSubmit={onSubmit} className="space-y-4">
        <div>
          <AuthFieldLabel htmlFor="sa-email" required>
            Work email
          </AuthFieldLabel>
          <input
            id="sa-email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="admin@yourorg.com"
            className={authInputClassLg}
          />
        </div>

        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <AuthFieldLabel htmlFor="sa-password" required>
              Password
            </AuthFieldLabel>
          </div>
          <PasswordInput
            id="sa-password"
            size="lg"
            showLockIcon
            required
            minLength={8}
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
          />
        </div>

        {error ? (
          <div
            role="alert"
            className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-semibold text-red-700"
          >
            {error}
          </div>
        ) : null}

        <button
          type="submit"
          disabled={submitting}
          className="flex w-full items-center justify-center gap-2 rounded-2xl bg-[#3B1EAE] px-6 py-4 text-sm font-extrabold text-white shadow-xl shadow-[#3B1EAE]/30 transition hover:bg-[#321994] disabled:cursor-not-allowed disabled:opacity-60 sm:text-base"
        >
          {submitting ? (
            <>
              <Loader2 className="size-4 animate-spin" />
              Signing in…
            </>
          ) : (
            <>
              Enter Super Admin Portal
              <ArrowRight className="size-4" />
            </>
          )}
        </button>
      </form>

      <div className="mt-8 flex flex-col gap-3 border-t border-slate-100 pt-6 text-xs font-bold sm:flex-row sm:items-center sm:justify-between">
        <p className="text-slate-500">
          Need to create the first admin?{" "}
          <Link
            href="/signup/super-admin"
            className="font-extrabold text-[#3B1EAE] hover:underline"
          >
            Sign up
          </Link>
        </p>
        <Link
          href="/login"
          className="text-slate-500 transition hover:text-[#3B1EAE]"
        >
          Student / School login
        </Link>
      </div>
    </SuperAdminAuthShell>
  );
}
