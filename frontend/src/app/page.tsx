'use client';

import Link from 'next/link';
import Image from 'next/image';
import { useAuth } from '@/hooks/useAuth';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

export const dynamic = 'force-dynamic';

export default function Home() {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (isAuthenticated && !isLoading) {
      router.push('/dashboard');
    }
  }, [isAuthenticated, isLoading, router]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 relative overflow-hidden">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,_rgba(255,255,255,0.08),_transparent_50%)]" />
      <div className="absolute -top-32 -right-24 h-96 w-96 rounded-full bg-amber-400/10 blur-3xl" />
      <div className="absolute bottom-0 left-0 h-80 w-80 rounded-full bg-sky-400/10 blur-3xl" />

      <nav className="relative z-10 border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center gap-3">
              <div className="h-8 w-8 rounded-full bg-white/10 flex items-center justify-center">
                <span className="text-sm font-semibold text-white">SA</span>
              </div>
              <h1 className="text-xl font-semibold text-white">Support Agent</h1>
            </div>
            <div className="flex items-center gap-4">
              <Link href="/login" className="text-slate-200 hover:text-white transition-colors">
                Login
              </Link>
              <Link 
                href="/register" 
                className="bg-white text-slate-900 px-4 py-2 rounded-lg font-semibold hover:bg-slate-100 transition"
              >
                Sign Up
              </Link>
            </div>
          </div>
        </div>
      </nav>

      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 lg:py-24">
        <div className="grid lg:grid-cols-[1.1fr_0.9fr] gap-12 items-center">
          <div>
            <p className="uppercase tracking-[0.2em] text-xs text-slate-300 mb-4">
              Calm, Consistent Support
            </p>
            <h2 className="text-4xl sm:text-5xl font-bold text-white mb-6 leading-tight">
              Support that feels effortless for your team and your customers
            </h2>
            <p className="text-lg text-slate-300 mb-8 max-w-xl">
              Keep every conversation clear and on-brand. Help your team respond faster, stay aligned, and make customers feel heard.
            </p>
            <div className="flex flex-wrap gap-4">
              <Link 
                href="/register" 
                className="inline-flex items-center justify-center bg-white text-slate-900 px-6 py-3 rounded-lg font-semibold hover:bg-slate-100 transition"
              >
                Get Started
              </Link>
              <Link 
                href="/login" 
                className="inline-flex items-center justify-center border border-white/20 text-white px-6 py-3 rounded-lg font-semibold hover:border-white/40 transition"
              >
                Sign In
              </Link>
            </div>
          </div>

          <div className="relative">
            <div className="absolute -inset-4 rounded-3xl bg-gradient-to-br from-white/10 to-white/5 blur-2xl" />
            <div className="relative rounded-3xl overflow-hidden border border-white/10 bg-white/5">
              <div className="relative h-[360px] sm:h-[420px]">
                <Image
                  src="/agent-image.png"
                  alt="Support Agent Preview"
                  fill
                  className="object-cover"
                  priority
                  unoptimized
                />
              </div>
              <div className="p-6 border-t border-white/10">
                <p className="text-sm text-slate-300">
                  A calm workspace where every request feels organized and personal.
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-16 grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-white/5 border border-white/10 rounded-2xl p-5">
            <h3 className="text-lg font-semibold text-white mb-2">Clear answers, every time</h3>
            <p className="text-sm text-slate-300">
              Keep replies consistent so customers get the same great experience from any teammate.
            </p>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-2xl p-5">
            <h3 className="text-lg font-semibold text-white mb-2">Faster response flow</h3>
            <p className="text-sm text-slate-300">
              Reduce back-and-forth so your team can close issues quickly and confidently.
            </p>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-2xl p-5">
            <h3 className="text-lg font-semibold text-white mb-2">Smooth onboarding</h3>
            <p className="text-sm text-slate-300">
              New teammates get up to speed fast with clear guidance built into their workflow.
            </p>
          </div>
          <div className="bg-white/5 border border-white/10 rounded-2xl p-5">
            <h3 className="text-lg font-semibold text-white mb-2">Always on-brand</h3>
            <p className="text-sm text-slate-300">
              Keep tone and messaging aligned so every response feels intentional.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
