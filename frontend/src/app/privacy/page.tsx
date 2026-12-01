"use client";

import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Shield, ArrowLeft } from "lucide-react";
import Link from "next/link";

export default function PrivacyPolicyPage() {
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
              <Shield size={20} className="text-(--primary)" />
            </div>
            <span className="px-3 py-1 bg-slate-100 text-slate-600 rounded-full text-[10px] font-black uppercase tracking-widest border border-slate-200">
              Legal
            </span>
          </div>
          <h1 className="text-4xl font-black text-(--primary) tracking-tight">
            Privacy Policy
          </h1>
          <p className="text-sm text-(--primary)/50 font-semibold">
            Last updated: September 3, 2026
          </p>
        </div>

        <div className="space-y-10 text-(--primary)/80 leading-relaxed">
          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">1. Introduction</h2>
            <p className="text-sm">
              Baseera AI (&quot;we,&quot; &quot;our,&quot; or &quot;us&quot;) is committed to protecting your privacy. This Privacy Policy explains how we collect, use, disclose, and safeguard your information when you use our deepfake detection and media forensic analysis platform (the &quot;Service&quot;). By using the Service, you agree to the collection and use of information in accordance with this policy.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">2. Information We Collect</h2>
            <div className="space-y-3 text-sm">
              <div>
                <h3 className="font-bold text-(--primary) mb-1">Account Information</h3>
                <p>When you create an account, we collect your name, email address, password hash or Google profile identifier, and session identity managed by Baseera AI&apos;s FastAPI backend.</p>
              </div>
              <div>
                <h3 className="font-bold text-(--primary) mb-1">Media Files</h3>
                <p>Videos and audio files you submit for analysis are temporarily processed on our servers. These files are used solely for generating forensic analysis reports and are permanently deleted after processing or when you save a report.</p>
              </div>
              <div>
                <h3 className="font-bold text-(--primary) mb-1">Analysis Results</h3>
                <p>Forensic analysis reports, including detection scores, verdicts, and explanatory data, are stored in our database when you choose to save them. These records are associated with your user account.</p>
              </div>
              <div>
                <h3 className="font-bold text-(--primary) mb-1">Usage Data</h3>
                <p>We may collect anonymized usage analytics, including analysis frequency and feature interactions, to improve the Service.</p>
              </div>
            </div>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">3. How We Use Your Information</h2>
            <ul className="list-disc list-inside space-y-2 text-sm">
              <li>To provide and maintain the deepfake detection and forensic analysis Service.</li>
              <li>To process media files and generate analysis reports.</li>
              <li>To store saved reports and maintain your analysis history.</li>
              <li>To authenticate users and prevent unauthorized access.</li>
              <li>To improve our detection models and Service quality.</li>
              <li>To communicate with you about Service updates or support requests.</li>
            </ul>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">4. Third-Party Services</h2>
            <p className="text-sm">
              Our Service integrates with the following third-party providers for specific functionality:
            </p>
            <ul className="list-disc list-inside space-y-2 text-sm">
              <li><strong>Google OAuth 2.0</strong> — Optional sign-in and profile information.</li>
              <li><strong>Deepgram</strong> — Audio transcription for fact-checking pipelines.</li>
              <li><strong>Groq</strong> — Large language model inference for claim extraction and verification.</li>
              <li><strong>SerpApi</strong> — Web search for evidence gathering during fact verification.</li>
            </ul>
            <p className="text-sm">
              Each third-party service operates under its own privacy policy. We encourage you to review their respective policies.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">5. Data Retention & Deletion</h2>
            <p className="text-sm">
              Media files (videos, audio) are temporarily stored during analysis and are permanently purged from our servers after the analysis completes or when you save a report. Saved reports are retained in our database until you choose to delete them. You can delete any saved report at any time from the dashboard. Account deletion removes all associated data.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">6. Data Security</h2>
            <p className="text-sm">
              We implement industry-standard security measures including encrypted data transmission (TLS when deployed with HTTPS), signed sessions, password hashing, and application-level access controls. However, no method of electronic storage or transmission is 100% secure, and we cannot guarantee absolute security.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">7. Your Rights</h2>
            <p className="text-sm">Depending on your jurisdiction, you may have the right to:</p>
            <ul className="list-disc list-inside space-y-2 text-sm">
              <li>Access the personal data we hold about you.</li>
              <li>Request correction of inaccurate data.</li>
              <li>Request deletion of your personal data.</li>
              <li>Export your saved analysis reports.</li>
              <li>Object to or restrict certain processing activities.</li>
            </ul>
            <p className="text-sm">
              To exercise any of these rights, please contact us using the information provided on our <Link href="/contact" className="font-bold text-(--primary) underline underline-offset-2 hover:text-(--primary)/70">contact page</Link>.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">8. Children&apos;s Privacy</h2>
            <p className="text-sm">
              The Service is not intended for use by individuals under the age of 18. We do not knowingly collect personal information from children. If you believe we have inadvertently collected such information, please contact us immediately.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">9. Changes to This Policy</h2>
            <p className="text-sm">
              We may update this Privacy Policy from time to time. Changes will be posted on this page with an updated &quot;Last updated&quot; date. Continued use of the Service after changes constitutes acceptance of the revised policy.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-black text-(--primary)">10. Contact Us</h2>
            <p className="text-sm">
              If you have questions about this Privacy Policy, please reach out via our <Link href="/contact" className="font-bold text-(--primary) underline underline-offset-2 hover:text-(--primary)/70">contact page</Link>.
            </p>
          </section>
        </div>
      </main>

      <Footer />
    </div>
  );
}
