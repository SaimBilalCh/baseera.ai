"use client";

import Link from "next/link";
import Image from "next/image";
import { Twitter, Linkedin, Github, Shield } from "lucide-react";

export function Footer() {
  const footerSections = [
    {
      title: "Product",
      links: [
        { label: "Features", href: "/#features" },
        { label: "Analyze", href: "/analyze" },
        { label: "How it works?", href: "#" },
        { label: "Pricing", href: "#" },
      ],
    },
    {
      title: "Company",
      links: [
        { label: "About Us", href: "#" },
        { label: "Careers", href: "#" },
        { label: "Contact", href: "/contact" },
        { label: "Blog", href: "#" },
      ],
    },
    {
      title: "Legal",
      links: [
        { label: "Privacy Policy", href: "/privacy" },
        { label: "Terms of Service", href: "/terms" },
        { label: "Cookie Policy", href: "/cookies" },
        { label: "Security", href: "/security" },
      ],
    },
  ];

  return (
    <footer className="w-full pt-20 pb-10 px-4 md:px-8 border-t border-(--primary)/10 bg-white/5 backdrop-blur-xl relative overflow-hidden">
      {/* Decorative background glow */}
      <div className="absolute bottom-0 left-1/2 -translate-x-1/2 w-200 h-75 bg-primary/5 blur-[120px] -z-10 rounded-full" />

      <div className="max-w-7xl mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-12 pb-16">
          {/* Brand Column */}
          <div className="lg:col-span-2 space-y-6">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-primary/10 rounded-xl">
                <Image src="/logo.png" alt="Logo" width={32} height={32} />
              </div>
              <span className="text-2xl font-bold text-primary tracking-tight">
                Baseera
              </span>
            </div>
            <p className="text-primary/70 font-medium max-w-sm leading-relaxed">
              Empowering users to navigate the digital world with confidence by
              providing state-of-the-art deepfake detection and explainability
              tools.
            </p>
            <div className="flex gap-4">
              <Link
                href="#"
                className="p-3 bg-white/40 hover:bg-white/60 text-primary transition-all rounded-xl shadow-sm border border-white/20"
              >
                <Twitter size={20} />
              </Link>
              <Link
                href="#"
                className="p-3 bg-white/40 hover:bg-white/60 text-primary transition-all rounded-xl shadow-sm border border-white/20"
              >
                <Linkedin size={20} />
              </Link>
              <Link
                href="#"
                className="p-3 bg-white/40 hover:bg-white/60 text-primary transition-all rounded-xl shadow-sm border border-white/20"
              >
                <Github size={20} />
              </Link>
            </div>
          </div>

          {/* Link Columns */}
          {footerSections.map((section) => (
            <div key={section.title} className="space-y-6">
              <h4 className="text-primary font-bold tracking-tight uppercase text-sm">
                {section.title}
              </h4>
              <ul className="space-y-4">
                {section.links.map((link) => (
                  <li key={link.label}>
                    <Link
                      href={link.href}
                      className="text-primary/60 hover:text-primary font-medium transition-colors"
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Bottom Bar */}
        <div className="pt-8 border-t border-primary/5 flex flex-col md:flex-row items-center justify-between gap-6">
          <p className="text-primary/40 text-sm font-semibold">
            © {new Date().getFullYear()} Baseera AI. All rights reserved.
          </p>
          <div className="flex items-center gap-6 text-sm font-bold text-primary/50">
            <div className="flex items-center gap-2">
              <Shield size={14} className="text-primary/60" />
              <span>SOC2 Compliant</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]" />
              <span>Systems Operational</span>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
