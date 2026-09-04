"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowLeft, Home, Search, Sparkles } from "lucide-react";
import Image from "next/image"

export default function NotFound() {
  return (
    <main className="relative min-h-screen overflow-hidden bg-(--background) text-(--foreground)">
      {/* Background decoration */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <motion.div
          animate={{
            x: [0, 30, 0],
            y: [0, -25, 0],
          }}
          transition={{
            duration: 8,
            repeat: Infinity,
            ease: "easeInOut",
          }}
          className="absolute -left-32 -top-32 h-96 w-96 rounded-full bg-(--primary)/10 blur-3xl"
        />

        <motion.div
          animate={{
            x: [0, -35, 0],
            y: [0, 25, 0],
          }}
          transition={{
            duration: 10,
            repeat: Infinity,
            ease: "easeInOut",
          }}
          className="absolute -bottom-40 -right-32 h-112 w-md rounded-full bg-(--foreground)/5 blur-3xl"
        />

        {/* Floating particles */}
        {[...Array(8)].map((_, index) => (
          <motion.span
            key={index}
            initial={{
              opacity: 0,
              y: 20,
            }}
            animate={{
              opacity: [0, 0.5, 0],
              y: [20, -80, -140],
              x: [0, index % 2 === 0 ? 20 : -20, 0],
            }}
            transition={{
              duration: 4 + index * 0.5,
              repeat: Infinity,
              delay: index * 0.6,
              ease: "easeOut",
            }}
            className="absolute h-1.5 w-1.5 rounded-full bg-(--primary)/40"
            style={{
              left: `${10 + index * 11}%`,
              bottom: `${5 + (index % 3) * 8}%`,
            }}
          />
        ))}
      </div>

      {/* Content */}
      <div className="relative z-10 flex min-h-screen items-center justify-center px-6 py-16">
        <motion.section
          initial={{ opacity: 0, y: 25 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{
            duration: 0.7,
            ease: [0.22, 1, 0.36, 1],
          }}
          className="w-full max-w-2xl text-center"
        >
          {/* Logo / Brand */}
          <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{
              delay: 0.1,
              duration: 0.5,
            }}
            className="mb-10 flex justify-center"
          >
            <Link
              href="/"
              className="group inline-flex items-center gap-3"
              aria-label="Baseera AI home"
            >
              <div className="flex h-11 w-11 items-center justify-center transition-transform duration-300 group-hover:scale-105">
                <Image src={"/logo.png"} alt={"Logo"} width={50} height={50} />
              </div>

              <span className="text-xl font-bold tracking-tight text-(--primary)">
                Baseera AI
              </span>
            </Link>
          </motion.div>

          {/* 404 */}
          <div className="relative mx-auto mb-8 w-fit">
            <motion.div
              animate={{
                y: [0, -8, 0],
              }}
              transition={{
                duration: 3,
                repeat: Infinity,
                ease: "easeInOut",
              }}
              className="select-none text-[clamp(7rem,25vw,13rem)] font-black leading-none tracking-[-0.08em] text-(--primary)/10"
            >
              404
            </motion.div>

            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{
                delay: 0.25,
                duration: 0.6,
              }}
              className="absolute inset-0 flex items-center justify-center"
            >
              <span className="text-[clamp(5rem,18vw,10rem)] font-black leading-none tracking-[-0.08em] text-(--primary)">
                404
              </span>
            </motion.div>
          </div>

          {/* Heading */}
          <motion.h1
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.35, duration: 0.5 }}
            className="text-3xl font-bold tracking-tight sm:text-4xl"
          >
            This page wandered off.
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.45, duration: 0.5 }}
            className="mx-auto mt-4 max-w-md text-base leading-7 text-(--muted-foreground) sm:text-lg"
          >
            The page {"you're"} looking for {"doesn't"} exist, may have moved, or
            decided to take an unscheduled vacation.
          </motion.p>

          {/* Actions */}
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.55, duration: 0.5 }}
            className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row"
          >
            <Link
              href="/"
              className="group inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-(--primary) px-5 text-sm font-semibold text-(--primary-foreground) shadow-lg shadow-(--primary)/20 transition-all duration-300 hover:-translate-y-0.5 hover:shadow-xl hover:shadow-(--primary)/25 focus:outline-none focus:ring-2 focus:ring-(--primary) focus:ring-offset-2"
            >
              <Home className="h-4 w-4 transition-transform duration-300 group-hover:scale-110" />
              Back to Home
            </Link>

            <button
              type="button"
              onClick={() => window.history.back()}
              className="group inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-(--primary)/15 bg-(--secondary)/50 px-5 text-sm font-semibold text-(--foreground) backdrop-blur-sm transition-all duration-300 hover:-translate-y-0.5 hover:bg-(--secondary) focus:outline-none focus:ring-2 focus:ring-(--primary) focus:ring-offset-2"
            >
              <ArrowLeft className="h-4 w-4 transition-transform duration-300 group-hover:-translate-x-1" />
              Go Back
            </button>
          </motion.div>

          {/* Bottom hint */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.8, duration: 0.7 }}
            className="mt-12 inline-flex items-center gap-2 rounded-full border border-(--primary)/10 bg-(--secondary)/40 px-4 py-2 text-xs text-(--muted-foreground) backdrop-blur-sm"
          >
            <Search className="h-3.5 w-3.5" />
            <span>{"Let's"} get you back to where you need to be.</span>
          </motion.div>
        </motion.section>
      </div>
    </main>
  );
}