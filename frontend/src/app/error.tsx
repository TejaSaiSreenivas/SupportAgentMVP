'use client';

import Link from 'next/link';

export default function Error({ error }: { error: Error }) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-600 to-blue-800 flex items-center justify-center p-4">
      <div className="text-center text-white max-w-md bg-red-900 bg-opacity-50 p-8 rounded-lg">
        <h1 className="text-4xl font-bold mb-4">⚠️ Error</h1>
        <h2 className="text-2xl font-semibold mb-4">Something went wrong</h2>
        <p className="text-lg mb-8">{error.message || 'An unexpected error occurred'}</p>
        <Link
          href="/dashboard"
          className="inline-block bg-white text-blue-600 px-6 py-3 rounded-lg font-bold hover:bg-blue-50 transition"
        >
          Go Back to Dashboard
        </Link>
      </div>
    </div>
  );
}
