"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2, Shield } from "lucide-react";

import { ApiError, getAuthMe } from "@/lib/api";
import { clearAccessToken, getAccessToken } from "@/lib/auth/token-storage";

type GuardStatus = "loading" | "authorized" | "unauthorized";

export default function SuperAdminAuthGuard({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const [status, setStatus] = useState<GuardStatus>("loading");

  useEffect(() => {
    const controller = new AbortController();

    async function verifyAccess() {
      await Promise.resolve();
      if (controller.signal.aborted) return;

      const token = getAccessToken("super-admin");
      if (!token) {
        setStatus("unauthorized");
        router.replace("/login/super-admin");
        return;
      }

      try {
        const me = await getAuthMe(token, controller.signal);
        if (controller.signal.aborted) return;

        if (!me.user?.roles?.includes("SUPER_ADMIN") || !me.user.isActive) {
          clearAccessToken("super-admin");
          setStatus("unauthorized");
          router.replace("/login/super-admin");
          return;
        }

        setStatus("authorized");
      } catch (error) {
        if (controller.signal.aborted) return;

        if (error instanceof ApiError && error.statusCode === 401) {
          clearAccessToken("super-admin");
        }

        setStatus("unauthorized");
        router.replace("/login/super-admin");
      }
    }

    void verifyAccess();
    return () => controller.abort();
  }, [router]);

  if (status !== "authorized") {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#F8FAFC] text-slate-600">
        <div className="flex size-12 items-center justify-center rounded-2xl bg-[#3B1EAE] text-white shadow-lg shadow-[#3B1EAE]/25">
          <Shield className="size-6" />
        </div>
        <div className="flex items-center gap-2 text-sm font-bold">
          <Loader2 className="size-4 animate-spin text-[#3B1EAE]" />
          Verifying Super Admin access…
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
