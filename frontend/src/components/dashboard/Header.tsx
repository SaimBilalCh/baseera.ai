"use client";

import Image from "next/image";
import { Search, Bell, Menu, X } from "lucide-react";
import { useState } from "react";
import { useAuth } from "@/components/AuthProvider";

export default function Header() {
  const { user: sessionUser } = useAuth();
  const session = sessionUser
    ? { user: { name: sessionUser.name, image: sessionUser.picture } }
    : null;
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  return (
    <header className="flex items-center justify-between mb-10 relative z-10">
      <div className="flex items-center bg-white/40 backdrop-blur-xl border border-white/40 rounded-full px-4 py-3 w-full sm:w-96 shadow-sm focus-within:shadow-md transition-shadow">
        <button
          className="lg:hidden mr-3 text-(--primary)/50 cursor-pointer"
          onClick={() => setMobileNavOpen(!mobileNavOpen)}
          aria-label="Toggle navigation"
        >
          {mobileNavOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
        <Search size={20} className="text-(--primary)/40 mr-3 shrink-0" />
        <input
          type="text"
          placeholder="Search Video"
          className="bg-transparent border-none outline-none text-(--primary) placeholder:text-(--primary)/40 w-full text-sm font-medium"
        />
      </div>

      <div className="flex items-center gap-4">
        <button className="relative w-10 h-10 rounded-full bg-white/40 backdrop-blur-md border border-white/20 flex items-center justify-center text-(--primary) hover:bg-white/60 transition-colors">
          <Bell size={20} />
          <span className="absolute top-2 right-2.5 w-2 h-2 bg-red-500 rounded-full border-2 border-[#dbe0fe]"></span>
        </button>
        <div className="w-10 h-10 rounded-full overflow-hidden border-2 border-white shadow-md">
          {session?.user?.image ? (
            <Image
              src={session.user.image}
              alt="User"
              width={40}
              height={40}
              className="object-cover"
            />
          ) : (
            <div className="w-full h-full bg-(--primary)/20 flex items-center justify-center text-(--primary) font-bold">
              {session?.user?.name?.[0] || "U"}
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
