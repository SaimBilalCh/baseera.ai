"use client";

import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Cookie, ArrowLeft } from "lucide-react";
import Link from "next/link";

export default function CookiePolicyPage() {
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
              <Cookie size={20} className="text-(--primary)" />
            </div>
            <span className="px-3 py-1 bg-slate-100 text-slate-600 rounded-full text-[10px] font-black uppercase tracking-widest border border-slate-200">
              Legal
            </span>
          </div>
          <h1 className="text-4xl font-black text-(--primary) tracking-tight">
            Cookie Policy
          </h1>
          <p className="text-sm text-(--primary)/50 font-semibold">
            Last updated: September 3, 2026
          </p>
        </div>

        <div className="space-y-10 text-(--primary)/80 leading-relaxed">
          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">1. What Are Cookies</h2>
            <p className="text-sm">
              Cookies are small text files stored on your device when you visit a website. They help the site remember your preferences, maintain your session, and improve your experience.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">2. How We Use Cookies</h2>
            <p className="text-sm">
              Baseera AI uses a minimal set of cookies, primarily managed through Firebase Authentication. We do not use advertising or tracking cookies.
            </p>
            <div className="space-y-3 text-sm">
              <div className="bg-white/40 backdrop-blur-md rounded-lg p-5 border border-white/60">
                <h3 className="font-bold text-(--primary) mb-1">Authentication Cookies</h3>
                <p>Firebase Authentication sets session cookies to keep you signed in across page loads. These cookies are essential for the Service to function and are strictly necessary.</p>
              </div>
              <div className="bg-white/40 backdrop-blur-md rounded-lg p-5 border border-white/60">
                <h3 className="font-bold text-(--primary) mb-1">Local Storage</h3>
                <p>We use browser local storage to temporarily hold analysis results between pages (e.g., passing data from the analysis page to the results page). This data is stored locally on your device and is not transmitted to third parties.</p>
              </div>
            </div>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">3. Third-Party Cookies</h2>
            <p className="text-sm">
              Firebase Authentication may set cookies governed by Google&apos;s privacy policy. These are limited to authentication session management. No other third-party cookies are used by the Service.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">4. Managing Cookies</h2>
            <p className="text-sm">
              You can control and manage cookies through your browser settings. Most browsers allow you to block or delete cookies. However, disabling essential cookies may prevent you from signing in and using the Service.
            </p>
            <ul className="list-disc list-inside space-y-2 text-sm">
              <li><strong>Chrome:</strong> Settings &gt; Privacy and security &gt; Cookies</li>
              <li><strong>Firefox:</strong> Settings &gt; Privacy &amp; Security &gt; Cookies and Site Data</li>
              <li><strong>Safari:</strong> Preferences &gt; Privacy &gt; Manage Website Data</li>
              <li><strong>Edge:</strong> Settings &gt; Privacy, search, and services &gt; Cookies</li>
            </ul>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">5. Changes to This Policy</h2>
            <p className="text-sm">
              We may update this Cookie Policy from time to time. Changes will be posted on this page with an updated &quot;Last updated&quot; date.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">6. Contact</h2>
            <p className="text-sm">
              If you have questions about our use of cookies, please contact us via our <Link href="/contact" className="font-bold text-(--primary) underline underline-offset-2 hover:text-(--primary)/70">contact page</Link>.
            </p>
          </section>
        </div>
      </main>

      <Footer />
    </div>
  );
}
