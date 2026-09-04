import { Navbar } from "@/components/Navbar";
import { Features } from "@/components/Features";
import { Footer } from "@/components/Footer";
import Hero from "@/components/Hero";

export default function Home() {
  return (
    <div className="relative min-h-screen font-sans selection:bg-(--primary)/30 selection:text-(--primary-foreground)">
      <Navbar />
      <main className="relative z-10 flex flex-col items-center">
        {/* Hero Section */}
        <Hero />

        {/* Features Section */}
        <Features />
        <Footer />

        {/* Decorative elements to match the "locked" fingerprint/brain background feel */}
        <div className="fixed inset-0 -z-10 pointer-events-none overflow-hidden opacity-20">
          <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/20 rounded-full blur-[128px]" />
          <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-primary/30 rounded-full blur-[128px]" />
        </div>
      </main>
    </div>
  );
}
