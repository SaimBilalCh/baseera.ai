"use client";

import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Lock, ArrowLeft, Shield, Server, Eye, AlertTriangle } from "lucide-react";
import Link from "next/link";

export default function SecurityPage() {
  return (
    <div className="min-h-screen bg-background flex flex-col font-sans">
      <Navbar />

      <main className="flex-1 max-w-3xl mx-auto w-full px-6 py-12 mt-16">
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-(--primary)/50 hover:text-(--primary) text-sm font-bold mb-8 transition-colors"
        >
          <ArrowLeft size={16} />
          Back to Home
        </Link>

        <div className="space-y-2 mb-10">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-(--primary)/10 rounded-xl">
              <Lock size={20} className="text-(--primary)" />
            </div>
            <span className="px-3 py-1 bg-slate-100 text-slate-600 rounded-full text-[10px] font-black uppercase tracking-widest border border-slate-200">
              Legal
            </span>
          </div>
          <h1 className="text-4xl font-black text-(--primary) tracking-tight">
            Security
          </h1>
          <p className="text-sm text-(--primary)/50 font-semibold">
            Last updated: September 3, 2026
          </p>
        </div>

        <div className="space-y-10 text-(--primary)/80 leading-relaxed">
          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">Our Commitment</h2>
            <p className="text-sm">
              Security is fundamental to Baseera AI. We handle sensitive media files and forensic analysis data, and we are committed to protecting your information through rigorous security practices.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">Security Practices</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="bg-white/40 backdrop-blur-md rounded-2xl p-6 border border-white/60 shadow-sm space-y-3">
                <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary) w-fit">
                  <Shield size={20} />
                </div>
                <h3 className="font-bold text-(--primary)">Encryption in Transit</h3>
                <p className="text-sm text-(--primary)/70">All data transmitted between your device and our servers is encrypted using TLS (Transport Layer Security). No data is sent in plain text.</p>
              </div>
              <div className="bg-white/40 backdrop-blur-md rounded-2xl p-6 border border-white/60 shadow-sm space-y-3">
                <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary) w-fit">
                  <Lock size={20} />
                </div>
                <h3 className="font-bold text-(--primary)">Secure Authentication</h3>
                <p className="text-sm text-(--primary)/70">User authentication is handled by FastAPI with hashed passwords and signed email/password or Google OAuth sessions. Password plaintext is never stored.</p>
              </div>
              <div className="bg-white/40 backdrop-blur-md rounded-2xl p-6 border border-white/60 shadow-sm space-y-3">
                <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary) w-fit">
                  <Server size={20} />
                </div>
                <h3 className="font-bold text-(--primary)">Data Minimization</h3>
                <p className="text-sm text-(--primary)/70">Uploaded media files are processed and permanently deleted immediately after analysis. We do not retain raw video or audio data beyond what is necessary.</p>
              </div>
              <div className="bg-white/40 backdrop-blur-md rounded-2xl p-6 border border-white/60 shadow-sm space-y-3">
                <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary) w-fit">
                  <Eye size={20} />
                </div>
                <h3 className="font-bold text-(--primary)">Access Controls</h3>
                <p className="text-sm text-(--primary)/70">Each user can only access their own saved reports. Account isolation is enforced at the database level to prevent unauthorized cross-user access.</p>
              </div>
            </div>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">Incident Response</h2>
            <p className="text-sm">
              In the event of a security incident that may affect your data, we will notify affected users promptly via email and provide details of the incident, steps taken, and recommended actions.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">Responsible Disclosure</h2>
            <p className="text-sm">
              If you discover a security vulnerability in the Baseera AI platform, please report it responsibly by contacting us. We will acknowledge your report and work to address any confirmed issues promptly.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">Compliance</h2>
            <p className="text-sm">
              We design our security practices in alignment with industry standards and regulatory requirements, including data protection principles under applicable privacy regulations.
            </p>
          </section>

          <section className="space-y-4">
            <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 flex items-start gap-3">
              <AlertTriangle size={20} className="text-amber-600 shrink-0 mt-0.5" />
              <div>
                <h3 className="font-bold text-amber-800 text-sm">No System Is Perfect</h3>
                <p className="text-sm text-amber-700 mt-1">
                  While we implement strong security measures, no system is completely immune to attack. We continuously monitor, audit, and improve our security posture to minimize risk.
                </p>
              </div>
            </div>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">Contact</h2>
            <p className="text-sm">
              For security-related inquiries or to report a vulnerability, please reach out via our <Link href="/contact" className="font-bold text-(--primary) underline underline-offset-2 hover:text-(--primary)/70">contact page</Link>.
            </p>
          </section>
        </div>
      </main>

      <Footer />
    </div>
  );
}
