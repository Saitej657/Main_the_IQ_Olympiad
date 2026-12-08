"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Loader2, ShieldPlus, UserPlus } from "lucide-react";

import {
  AuthFieldLabel,
  PasswordInput,
  SuperAdminAuthShell,
  authInputClassLg,
  formatMobileNumber,
} from "../../common";
import { ApiError, registerSuperAdmin } from "@/lib/api";
import { setAccessToken } from "@/lib/auth/token-storage";

export default function SuperAdminSignupPage() {
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);

    try {
      const result = await registerSuperAdmin({
        fullName: fullName.trim(),
        email: email.trim().toLowerCase(),
        phone: phone.trim() || undefined,
        password,
      });

      if (!result.user.roles.includes("SUPER_ADMIN")) {
        setError("Account was created without Super Admin role.");
        return;
      }

      setAccessToken(result.accessToken, "super-admin");
      router.replace("/dashboard/super-admin");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to create Super Admin account."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <SuperAdminAuthShell
      eyebrow="Platform onboarding"
      title="Create your Super Admin account."
      subtitle="Sign up with your work email to access the Super Admin portal. Role checks still apply on login and every protected API."
    >
      <div className="mb-6">
        <span className="mb-3 inline-flex items-center gap-1.5 rounded-full bg-[#3B1EAE]/10 px-3 py-1 text-[11px] font-extrabold uppercase tracking-wider text-[#3B1EAE]">
          <ShieldPlus className="size-3.5" />
          Super Admin Signup
        </span>
        <h2 className="text-2xl font-black tracking-tight text-slate-900">
          Create Super Admin
        </h2>
        <p className="mt-1.5 text-sm font-medium text-slate-500">
          Register a new SUPER_ADMIN account to manage the Olympiad platform.
        </p>
      </div>

      <form onSubmit={onSubmit} className="space-y-4">
        <div>
          <AuthFieldLabel htmlFor="sa-fullname" required>
            Full name
          </AuthFieldLabel>
          <input
            id="sa-fullname"
            type="text"
            required
            maxLength={120}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Platform administrator"
            className={authInputClassLg}
          />
        </div>

        <div>
          <AuthFieldLabel htmlFor="sa-signup-email" required>
            Work email
          </AuthFieldLabel>
          <input
            id="sa-signup-email"
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="admin@yourorg.com"
            className={authInputClassLg}
          />
        </div>

        <div>
          <AuthFieldLabel htmlFor="sa-phone" hint="(optional)">
            Mobile number
          </AuthFieldLabel>
          <input
            id="sa-phone"
            type="tel"
            inputMode="numeric"
            value={phone}
            onChange={(e) => setPhone(formatMobileNumber(e.target.value))}
            placeholder="10-digit mobile"
            className={authInputClassLg}
          />
        </div>

        <div>
          <AuthFieldLabel htmlFor="sa-signup-password" required>
            Password
          </AuthFieldLabel>
          <PasswordInput
            id="sa-signup-password"
            size="lg"
            showLockIcon
            required
            minLength={8}
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="At least 8 characters"
          />
        </div>

        <div>
          <AuthFieldLabel htmlFor="sa-confirm-password" required>
            Confirm password
          </AuthFieldLabel>
          <PasswordInput
            id="sa-confirm-password"
            size="lg"
            showLockIcon
            required
            minLength={8}
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Re-enter password"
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
              Creating account…
            </>
          ) : (
            <>
              <UserPlus className="size-4" />
              Create Super Admin
              <ArrowRight className="size-4" />
            </>
          )}
        </button>
      </form>

      <div className="mt-8 flex flex-col gap-3 border-t border-slate-100 pt-6 text-xs font-bold sm:flex-row sm:items-center sm:justify-between">
        <p className="text-slate-500">
          Already have access?{" "}
          <Link
            href="/login/super-admin"
            className="font-extrabold text-[#3B1EAE] hover:underline"
          >
            Sign in
          </Link>
        </p>
        <Link
          href="/"
          className="text-slate-500 transition hover:text-[#3B1EAE]"
        >
          Back to home
        </Link>
      </div>
    </SuperAdminAuthShell>
  );
}
