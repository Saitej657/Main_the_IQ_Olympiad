"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import { Shield, ShieldCheck, Lock, Network, Activity } from "lucide-react";

const HIGHLIGHTS = [
  {
    icon: ShieldCheck,
    title: "Role-based access",
    description: "SUPER_ADMIN privileges with guarded platform controls",
  },
  {
    icon: Network,
    title: "Platform control",
    description: "Schools, olympiads, AI engine, and reporting in one portal",
  },
  {
    icon: Activity,
    title: "Operational oversight",
    description: "Monitor exams, results, and certificates at scale",
  },
] as const;

type SuperAdminAuthShellProps = {
  children: ReactNode;
  eyebrow: string;
  title: string;
  subtitle: string;
};

export default function SuperAdminAuthShell({
  children,
  eyebrow,
  title,
  subtitle,
}: SuperAdminAuthShellProps) {
  const reduceMotion = useReducedMotion();

  return (
    <div className="relative min-h-dvh overflow-hidden bg-[#0B0720] text-white">
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute -left-24 top-0 h-80 w-80 rounded-full bg-[#3B1EAE]/40 blur-3xl" />
        <div className="absolute right-0 top-24 h-96 w-96 rounded-full bg-indigo-600/25 blur-3xl" />
        <div className="absolute bottom-0 left-1/3 h-72 w-72 rounded-full bg-fuchsia-600/10 blur-3xl" />
        <div
          className="absolute inset-0 opacity-[0.07]"
          style={{
            backgroundImage:
              "linear-gradient(rgba(255,255,255,0.35) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.35) 1px, transparent 1px)",
            backgroundSize: "48px 48px",
          }}
        />
      </div>

      <div className="relative z-10 mx-auto grid min-h-dvh w-full max-w-6xl grid-cols-1 lg:grid-cols-2">
        <aside className="hidden flex-col justify-between px-10 py-10 lg:flex xl:px-14 xl:py-12">
          <Link href="/" className="group inline-flex items-center gap-3">
            <div className="flex size-12 items-center justify-center rounded-2xl bg-[#3B1EAE] shadow-lg shadow-[#3B1EAE]/40 transition group-hover:scale-105">
              <Shield className="size-6 text-white" strokeWidth={2.25} />
            </div>
            <div>
              <p className="text-lg font-black tracking-tight text-white">
                THE IQ <span className="text-violet-300">OLYMPIAD</span>
              </p>
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-violet-300/80">
                Super Admin Portal
              </p>
            </div>
          </Link>

          <div className="space-y-8">
            <div>
              <p className="mb-3 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-violet-200">
                <Lock className="size-3.5" />
                {eyebrow}
              </p>
              <h1 className="max-w-md text-4xl font-black leading-tight tracking-tight text-white xl:text-5xl">
                {title}
              </h1>
              <p className="mt-4 max-w-md text-sm font-medium leading-relaxed text-violet-100/70">
                {subtitle}
              </p>
            </div>

            <div className="space-y-3">
              {HIGHLIGHTS.map((item, index) => {
                const Icon = item.icon;
                return (
                  <motion.div
                    key={item.title}
                    initial={false}
                    animate={
                      reduceMotion
                        ? undefined
                        : { opacity: 1, x: 0 }
                    }
                    transition={{ delay: 0.08 * index, duration: 0.4 }}
                    className="flex items-start gap-3 rounded-2xl border border-white/10 bg-white/5 px-4 py-3.5 backdrop-blur-sm"
                  >
                    <div className="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-xl bg-[#3B1EAE]/80 text-white">
                      <Icon className="size-4" />
                    </div>
                    <div>
                      <p className="text-sm font-black text-white">{item.title}</p>
                      <p className="mt-0.5 text-xs font-medium text-violet-100/65">
                        {item.description}
                      </p>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          </div>

          <p className="text-xs font-medium text-violet-200/50">
            Restricted access · Authenticated sessions only
          </p>
        </aside>

        <main className="flex items-center justify-center px-4 py-8 sm:px-8 lg:px-10 lg:py-12">
          <motion.div
            className="w-full max-w-md rounded-[28px] border border-white/15 bg-white p-6 text-slate-900 shadow-[0_30px_80px_rgba(11,7,32,0.45)] sm:p-8"
            initial={false}
            animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
            transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          >
            <div className="mb-6 flex items-center gap-3 lg:hidden">
              <div className="flex size-10 items-center justify-center rounded-xl bg-[#3B1EAE] text-white">
                <Shield className="size-5" />
              </div>
              <div>
                <p className="text-sm font-black text-slate-900">Super Admin Portal</p>
                <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                  The IQ Olympiad
                </p>
              </div>
            </div>
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  );
}
