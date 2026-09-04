"use client";

import { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import { Menu, X, User, LogOut, LayoutDashboard } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";

export function Navbar() {
  const [isOpen, setIsOpen] = useState(false);
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const pathname = usePathname();
  const { user: sessionUser, loading: isLoading, logout } = useAuth();

  const session = sessionUser
    ? {
        user: {
          name: sessionUser.name || "User",
          email: sessionUser.email,
          image: sessionUser.picture,
        },
      }
    : null;

  const navLinks = [
    { label: "Home", href: "/" },
    { label: "Features", href: "/#features" },
    { label: "Analyze", href: "/analyze" },
    { label: "Contact", href: "/contact" },
  ];

  return (
    <header className="fixed top-0 left-0 right-0 z-50 transition-all duration-300 navbar-glass">
      <nav className="max-w-7xl mx-auto px-4 md:px-8 py-3 my-0 flex items-center justify-between">
        {/* Brand Logo */}
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="flex items-center justify-center w-9 h-9 rounded-xl p-1 group-hover:scale-105 transition-transform duration-200">
            <Image src="/logo.png" alt="Baseera Logo" width={45} height={45} className="w-full h-full object-contain" />
          </div>
          <div className="flex flex-col">
            <span className="text-lg font-bold text-(--primary) tracking-tight leading-none group-hover:text-(--primary)/80 transition-colors">
              Baseera <span className="text-xs font-semibold px-1.5 py-0.5 rounded-full bg-(--primary)/10 text-(--primary)">AI</span>
            </span>
          </div>
        </Link>

        {/* Desktop Navigation */}
        <div className="hidden md:flex items-center gap-8">
          {navLinks.map((link) => {
            const isActive = pathname === link.href;
            return (
              <Link
                key={link.label}
                href={link.href}
                className={`text-sm font-semibold transition-all relative py-1 ${
                  isActive
                    ? "text-(--primary)"
                    : "text-(--primary)/70 hover:text-(--primary)"
                } after:absolute after:left-0 after:bottom-0 after:h-[2px] after:bg-(--primary) after:transition-all after:duration-300 ${
                  isActive ? "after:w-full" : "after:w-0 hover:after:w-full"
                }`}
              >
                {link.label}
              </Link>
            );
          })}
        </div>

        {/* Desktop Auth Buttons / User Profile */}
        <div className="hidden md:flex items-center gap-4">
          {isLoading ? (
            <div className="h-9 w-24 bg-(--primary)/10 animate-pulse rounded-xl" />
          ) : session ? (
            <div className="flex items-center gap-3">
              <Link
                href="/how-it-works"
                className="text-xs font-bold text-(--primary)/80 hover:text-(--primary) px-3 py-1.5 rounded-lg bg-white/40 border border-white/60 hover:bg-white/70 transition-all"
              >
                How it works
              </Link>

              <div className="relative">
                <button
                  onClick={() => setIsProfileOpen(!isProfileOpen)}
                  className="flex items-center gap-2 p-1 rounded-full border-2 border-white/80 hover:border-(--primary)/30 transition-all focus:outline-none focus:ring-2 focus:ring-(--primary)/20 active:scale-95"
                  aria-label="User menu"
                >
                  <div className="relative w-8 h-8 rounded-full overflow-hidden bg-(--primary)/10">
                    {session.user?.image ? (
                      <Image
                        src={session.user.image}
                        alt={session.user.name || "User"}
                        fill
                        className="object-cover"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-(--primary)">
                        <User size={18} />
                      </div>
                    )}
                  </div>
                </button>

                {/* Profile Dropdown */}
                {isProfileOpen && (
                  <div className="absolute right-0 top-full mt-3 w-60 rounded-2xl bg-white/95 backdrop-blur-xl border border-white/80 shadow-2xl shadow-(--primary)/10 py-2 animate-in fade-in slide-in-from-top-2 flex flex-col z-50">
                    <div className="px-4 py-3 border-b border-(--primary)/5 mb-1 bg-(--secondary)/40 rounded-t-xl">
                      <p className="text-sm font-bold text-(--primary) truncate">
                        {session.user?.name}
                      </p>
                      <p className="text-xs text-(--primary)/60 truncate font-medium">
                        {session.user?.email}
                      </p>
                    </div>

                    <Link
                      href="/dashboard"
                      className="px-4 py-2.5 text-sm font-semibold text-(--primary)/80 hover:text-(--primary) hover:bg-(--primary)/5 flex items-center gap-2.5 transition-colors"
                      onClick={() => setIsProfileOpen(false)}
                    >
                      <LayoutDashboard size={17} className="text-(--primary)" />
                      Dashboard
                    </Link>

                    <button
                      onClick={() => {
                        setIsProfileOpen(false);
                        logout();
                      }}
                      className="w-full px-4 py-2.5 text-sm font-semibold text-red-600 hover:bg-red-50 flex items-center gap-2.5 transition-colors text-left"
                    >
                      <LogOut size={17} />
                      Logout
                    </button>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="flex items-center gap-2.5">
              <Link
                href="/login"
                className="px-4 py-2 rounded-xl bg-white/60 text-(--primary) font-bold text-xs md:text-sm hover:bg-white border border-white/80 transition-all shadow-sm active:scale-95"
              >
                Log In
              </Link>
              <Link
                href="/signup"
                className="px-4 py-2 rounded-xl bg-(--primary) text-white font-bold text-xs md:text-sm hover:bg-(--primary)/90 transition-all shadow-md shadow-(--primary)/20 active:scale-95"
              >
                Sign Up
              </Link>
            </div>
          )}
        </div>

        {/* Mobile Menu Button */}
        <button
          className="md:hidden p-2 rounded-xl text-(--primary) hover:bg-white/50 transition-colors"
          onClick={() => setIsOpen(!isOpen)}
          aria-label="Toggle Navigation Menu"
        >
          {isOpen ? <X size={24} /> : <Menu size={24} />}
        </button>

        {/* Mobile Menu Overlay */}
        {isOpen && (
          <div className="absolute top-full left-0 right-0 mt-2 p-4 rounded-2xl bg-white/95 backdrop-blur-2xl border border-white/80 shadow-2xl md:hidden flex flex-col gap-4 animate-in fade-in slide-in-from-top-4">
            <div className="flex flex-col gap-2">
              {navLinks.map((link) => (
                <Link
                  key={link.label}
                  href={link.href}
                  className="px-4 py-3 rounded-xl font-bold text-(--primary) hover:bg-(--primary)/5 transition-colors text-base"
                  onClick={() => setIsOpen(false)}
                >
                  {link.label}
                </Link>
              ))}
              {session && (
                <Link
                  href="/how-it-works"
                  className="px-4 py-3 rounded-xl font-bold text-(--primary) hover:bg-(--primary)/5 transition-colors text-base"
                  onClick={() => setIsOpen(false)}
                >
                  How it works
                </Link>
              )}
            </div>

            <div className="pt-3 border-t border-(--primary)/10">
              {isLoading ? (
                <div className="h-12 w-full bg-(--primary)/5 animate-pulse rounded-xl" />
              ) : session ? (
                <div className="space-y-3">
                  <div className="flex items-center gap-3 px-2 py-1">
                    <div className="relative w-10 h-10 rounded-full overflow-hidden bg-(--primary)/10">
                      {session.user?.image ? (
                        <Image
                          src={session.user.image}
                          alt={session.user.name || "User"}
                          fill
                          className="object-cover"
                        />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center text-(--primary)">
                          <User size={20} />
                        </div>
                      )}
                    </div>
                    <div className="flex flex-col min-w-0">
                      <span className="font-bold text-(--primary) truncate">
                        {session.user?.name}
                      </span>
                      <span className="text-xs text-(--primary)/60 truncate font-medium">
                        {session.user?.email}
                      </span>
                    </div>
                  </div>

                  <Link
                    href="/dashboard"
                    className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-(--primary)/10 text-(--primary) font-bold hover:bg-(--primary)/20 transition-all"
                    onClick={() => setIsOpen(false)}
                  >
                    <LayoutDashboard size={18} />
                    Dashboard
                  </Link>

                  <button
                    onClick={() => {
                      setIsOpen(false);
                      logout();
                    }}
                    className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-red-50 text-red-600 font-bold border border-red-100 hover:bg-red-100 transition-all"
                  >
                    <LogOut size={18} />
                    Logout
                  </button>
                </div>
              ) : (
                <div className="flex flex-col gap-2.5">
                  <Link
                    href="/signup"
                    className="w-full text-center px-4 py-3 rounded-xl bg-(--primary) text-white font-bold hover:bg-(--primary)/90 transition-all shadow-md shadow-(--primary)/20"
                    onClick={() => setIsOpen(false)}
                  >
                    Sign Up
                  </Link>
                  <Link
                    href="/login"
                    className="w-full text-center px-4 py-3 rounded-xl bg-white text-(--primary) font-bold border border-white/80 hover:bg-white/80 transition-all shadow-sm"
                    onClick={() => setIsOpen(false)}
                  >
                    Log In
                  </Link>
                </div>
              )}
            </div>
          </div>
        )}
      </nav>
    </header>
  );
}

