"use client";

import Sidebar from "@/components/dashboard/Sidebar";
import Header from "@/components/dashboard/Header";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen bg-[#dbe0fe]">
      <Sidebar />

      {/* Main Content */}
      <main className="flex-1 ml-64 p-8 relative overflow-hidden">
        {/* Background Patterns */}
        <div
          className="fixed inset-0 pointer-events-none z-0 opacity-[0.03]"
          style={{
            backgroundImage: "url('/image.png')",
            backgroundSize: "cover",
          }}
        ></div>

        <Header />

        <div className="relative z-10 h-full">{children}</div>
      </main>
    </div>
  );
}
