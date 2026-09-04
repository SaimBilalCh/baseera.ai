"use client";

import Link from "next/link";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { LayoutDashboard, BarChart2, Star, LogOut } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";

const navItems = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Reports", href: "/dashboard/reports", icon: BarChart2 },
  { label: "Reviews", href: "/dashboard/reviews", icon: Star },
];

export default function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const { logout } = useAuth();

  return (
    <aside className="fixed inset-y-0 left-0 z-50 w-64 bg-(--primary)/10 backdrop-blur-xl border-r border-(--primary)/20 shadow-2xl flex flex-col">
      <div className="p-6 flex items-center gap-3">
        <div className="relative w-8 h-8">
          <Image src="/logo.png" alt="Baseera" fill className="object-contain" />
        </div>
        <span className="text-2xl font-bold text-(--primary) tracking-tight">
          Baseera
        </span>
      </div>

      <nav className="flex-1 px-4 py-6 space-y-2">
        {navItems.map((item) => {
          const isActive =
            pathname === item.href ||
            (item.href !== "/dashboard" && pathname.startsWith(item.href));
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-4 px-4 py-4 rounded-sm transition-all duration-200 group ${
                isActive
                  ? "bg-white/20 text-(--primary) font-bold shadow-lg backdrop-blur-md"
                  : "text-(--primary)/60 hover:bg-white/10 hover:text-(--primary) font-medium"
              }`}
            >
              <item.icon
                size={22}
                className={
                  isActive
                    ? "text-(--primary)"
                    : "text-(--primary)/60 group-hover:text-(--primary)"
                }
              />
              <span>{item.label}</span>
              {isActive && (
                <div className="ml-auto w-1.5 h-1.5 rounded-full bg-(--primary) shadow-[0_0_8px_rgba(55,50,116,0.5)]" />
              )}
            </Link>
          );
        })}
      </nav>

      <div className="p-4 mt-auto">
        <button
          onClick={async () => {
            await logout();
            router.push("/login");
          }}
          className="w-full flex items-center gap-3 px-6 py-4 bg-[#6c63ff] text-white rounded-sm font-bold hover:bg-[#5a52e0] transition-all shadow-lg shadow-(--primary)/20"
        >
          <LogOut size={20} />
          <span>Logout</span>
        </button>
      </div>
    </aside>
  );
}
