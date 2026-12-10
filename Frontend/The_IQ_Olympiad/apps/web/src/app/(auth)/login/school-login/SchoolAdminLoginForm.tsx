"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ApiError, loginWithPassword } from "@/lib/api";
import { setAccessToken } from "@/lib/auth/token-storage";
import {
  AuthBrandHeader,
  AuthFieldLabel,
  AuthRoleSwitcher,
  AuthSubmitButton,
  ArrowIcon,
  LoginMarketingLayout,
  OtpLoginForm,
  PasswordInput,
  authInputClassLg,
  type AuthRole,
} from "../../common";

type SchoolAdminLoginFormProps = {
  onRoleChange: (role: AuthRole) => void;
};

export default function SchoolAdminLoginForm({
  onRoleChange,
}: SchoolAdminLoginFormProps) {
  const router = useRouter();
  const [loginMethod, setLoginMethod] = useState<"password" | "otp">("password");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (loginMethod === "otp") {
    return (
      <div className="relative">
        <div className="fixed top-4 right-4 z-50">
          <button
            type="button"
            onClick={() => setLoginMethod("password")}
            className="rounded-xl border border-indigo-200 bg-white/95 px-4 py-2 text-xs font-bold text-[#3B1EAE] shadow-sm hover:bg-indigo-50 cursor-pointer"
          >
            Login with Email & Password
          </button>
        </div>
        <OtpLoginForm
          role="school"
          onRoleChange={onRoleChange}
          subtitle="Continue your Olympiad journey and unlock your potential."
          pillText="For IQ Coordinators"
          submitLabel="Continue"
          footerPrompt="New to The IQ Olympiad?"
          footerHref="/signup?role=school"
          footerLinkLabel="Sign up"
          successMessage="School Admin Login Successful!"
          heroImage="/admin_login_img.png"
          heroAlt="School administrator managing The IQ Olympiad"
        />
      </div>
    );
  }

  const handlePasswordSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password) {
      setError("Please enter both email and password.");
      return;
    }

    setIsSubmitting(true);
    setError(null);
    try {
      const result = await loginWithPassword({
        email: email.trim().toLowerCase(),
        password,
      });
      if (!result.user.roles.includes("SCHOOL_ADMIN")) {
        throw new ApiError(
          "This account is not registered as a school admin.",
          403
        );
      }
      setAccessToken(result.accessToken, "school-admin");
      router.push("/dashboard/school-admin");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Login failed. Please check your credentials and try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <LoginMarketingLayout
      heroImage="/admin_login_img.png"
      heroAlt="School administrator managing The IQ Olympiad"
    >
      <div className="w-full max-w-[440px] mx-auto">
        <AuthBrandHeader icon="trophy" compactTitle className="mb-6" />

        <div className="mb-5">
          <span className="mb-1.5 block text-[11px] font-black uppercase tracking-[0.18em] text-violet-600">
            WELCOME BACK
          </span>
          <h2 className="text-[1.7rem] font-black tracking-tight text-slate-900 sm:text-3xl">
            Log in to your account
          </h2>
          <p className="mt-1.5 text-sm font-medium text-slate-500">
            Continue your Olympiad journey and unlock your potential.
          </p>
        </div>

        <AuthRoleSwitcher
          activeRole="school"
          onChange={onRoleChange}
          pill
          className="mb-3"
        />

        <div className="mb-4">
          <span className="inline-block rounded-full bg-violet-50 px-3 py-1 text-[11px] font-bold text-violet-700">
            For IQ Coordinators
          </span>
        </div>

        {/* Login Method Toggle */}
        <div className="mt-5 grid grid-cols-2 gap-1.5 rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => setLoginMethod("password")}
            className="rounded-lg bg-white py-2 text-xs font-bold text-[#3B1EAE] shadow-xs cursor-pointer"
          >
            Email & Password
          </button>
          <button
            type="button"
            onClick={() => setLoginMethod("otp")}
            className="rounded-lg py-2 text-xs font-bold text-slate-600 hover:text-slate-900 cursor-pointer"
          >
            Phone OTP
          </button>
        </div>

        <form onSubmit={handlePasswordSubmit} className="mt-5 space-y-4">
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-semibold text-red-700">
              {error}
            </div>
          )}

          <div>
            <AuthFieldLabel htmlFor="school-email">Email Address</AuthFieldLabel>
            <input
              id="school-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="admin@school.edu"
              autoComplete="email"
              className={authInputClassLg}
            />
          </div>

          <div>
            <AuthFieldLabel htmlFor="school-password">Password</AuthFieldLabel>
            <PasswordInput
              id="school-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              autoComplete="current-password"
            />
          </div>

          <div className="pt-1">
            <AuthSubmitButton disabled={isSubmitting} icon={<ArrowIcon />}>
              {isSubmitting ? "Signing in..." : "Login with Password"}
            </AuthSubmitButton>
          </div>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          New to The IQ Olympiad?{" "}
          <Link
            href="/signup?role=school"
            className="font-bold text-[#3B1EAE] hover:underline"
          >
            Sign up
          </Link>
        </p>
      </div>
    </LoginMarketingLayout>
  );
}
