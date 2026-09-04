"use client";

import { Mail, Smartphone, MapPin, Send } from "lucide-react";
import { Navbar } from "@/components/Navbar";

export default function ContactPage() {
  return (
    <div className="mt-10 min-h-screen font-sans flex flex-col justify-between">
      <Navbar />
      <main className="flex-1 flex flex-col items-center justify-center p-4 sm:p-8 md:p-12 relative overflow-hidden">
        {/* Background Decorative Elements */}
        <div className="absolute inset-0 -z-10 pointer-events-none">
          <div className="absolute top-0 left-0 w-96 h-96 bg-(--primary)/10 blur-[100px] rounded-full" />
          <div className="absolute bottom-0 right-0 w-96 h-96 bg-(--primary)/10 blur-[100px] rounded-full" />
        </div>

        <div className="w-full max-w-5xl grid grid-cols-1 md:grid-cols-2 gap-8 lg:gap-12 items-stretch glass-panel p-6 sm:p-10 rounded-3xl shadow-2xl border border-white/80">
          {/* Contact Info Section */}
          <div className="flex flex-col justify-between space-y-8">
            <div className="space-y-4">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-(--primary)/10 text-(--primary) text-xs font-bold uppercase tracking-wider">
                <span>Support & Inquiries</span>
              </div>
              <h1 className="text-3xl sm:text-5xl font-extrabold text-(--primary) tracking-tight">
                Get in Touch
              </h1>
              <p className="text-base text-(--primary)/75 font-medium leading-relaxed">
                Have questions about our deepfake detection algorithms or institutional API access? Reach out to our engineering team.
              </p>
            </div>

            <div className="space-y-4">
              <div className="flex items-center gap-4 p-4 bg-white/60 backdrop-blur-md rounded-2xl border border-white/80 shadow-xs hover:bg-white/80 transition-all">
                <div className="p-3 bg-(--primary)/10 rounded-xl text-(--primary) shrink-0">
                  <Mail size={22} />
                </div>
                <div>
                  <h3 className="text-base font-bold text-(--primary)">Email Us</h3>
                  <p className="text-xs font-semibold text-(--primary)/70">support@baseera.ai</p>
                </div>
              </div>

              <div className="flex items-center gap-4 p-4 bg-white/60 backdrop-blur-md rounded-2xl border border-white/80 shadow-xs hover:bg-white/80 transition-all">
                <div className="p-3 bg-(--primary)/10 rounded-xl text-(--primary) shrink-0">
                  <Smartphone size={22} />
                </div>
                <div>
                  <h3 className="text-base font-bold text-(--primary)">Call Us</h3>
                  <p className="text-xs font-semibold text-(--primary)/70">+1 (555) 123-4567</p>
                </div>
              </div>

              <div className="flex items-center gap-4 p-4 bg-white/60 backdrop-blur-md rounded-2xl border border-white/80 shadow-xs hover:bg-white/80 transition-all">
                <div className="p-3 bg-(--primary)/10 rounded-xl text-(--primary) shrink-0">
                  <MapPin size={22} />
                </div>
                <div>
                  <h3 className="text-base font-bold text-(--primary)">Location</h3>
                  <p className="text-xs font-semibold text-(--primary)/70">Tech Valley, CA 94043</p>
                </div>
              </div>
            </div>
          </div>

          {/* Contact Form Section */}
          <div className="bg-white/80 backdrop-blur-xl p-6 sm:p-8 rounded-2xl border border-white/90 shadow-lg flex flex-col justify-center">
            <form className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs font-bold uppercase tracking-wider text-(--primary)/80 ml-1">Your Name</label>
                <input
                  type="text"
                  placeholder="John Doe"
                  className="w-full px-4 py-3 rounded-xl bg-white/70 border border-(--primary)/10 focus:border-(--primary) focus:bg-white outline-none transition-all text-(--primary) placeholder:text-(--primary)/40 text-sm font-semibold shadow-xs"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-bold uppercase tracking-wider text-(--primary)/80 ml-1">Email Address</label>
                <input
                  type="email"
                  placeholder="john@example.com"
                  className="w-full px-4 py-3 rounded-xl bg-white/70 border border-(--primary)/10 focus:border-(--primary) focus:bg-white outline-none transition-all text-(--primary) placeholder:text-(--primary)/40 text-sm font-semibold shadow-xs"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-bold uppercase tracking-wider text-(--primary)/80 ml-1">Subject</label>
                <input
                  type="text"
                  placeholder="How can we help?"
                  className="w-full px-4 py-3 rounded-xl bg-white/70 border border-(--primary)/10 focus:border-(--primary) focus:bg-white outline-none transition-all text-(--primary) placeholder:text-(--primary)/40 text-sm font-semibold shadow-xs"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-bold uppercase tracking-wider text-(--primary)/80 ml-1">Message</label>
                <textarea
                  rows={4}
                  placeholder="Write your message here..."
                  className="w-full px-4 py-3 rounded-xl bg-white/70 border border-(--primary)/10 focus:border-(--primary) focus:bg-white outline-none transition-all text-(--primary) placeholder:text-(--primary)/40 text-sm font-semibold shadow-xs resize-none"
                />
              </div>

              <button
                type="submit"
                className="w-full py-3.5 bg-(--primary) text-white font-bold text-base rounded-xl shadow-lg shadow-(--primary)/20 hover:bg-(--primary)/90 active:scale-[0.98] transition-all flex items-center justify-center gap-2 cursor-pointer"
              >
                <Send size={18} />
                Send Message
              </button>
            </form>
          </div>
        </div>
      </main>
    </div>
  );
}

