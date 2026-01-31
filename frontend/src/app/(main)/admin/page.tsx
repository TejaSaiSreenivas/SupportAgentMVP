'use client';

import { useAuth } from '@/hooks/useAuth';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

export const dynamic = 'force-dynamic';
import { useEffect } from 'react';

export default function AdminPage() {
  const { user, logout } = useAuth();
  const router = useRouter();

  // Check if user has admin role
  useEffect(() => {
    if (!user) {
      router.push('/login');
    }
    // TODO: Verify admin role from user object when available
  }, [user, router]);

  const handleLogout = () => {
    logout();
    router.push('/');
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navigation */}
      <nav className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <h1 className="text-2xl font-bold text-gray-900">RAG Support Agent - Admin</h1>
            <div className="flex items-center gap-4">
              <span className="text-sm text-gray-700">{user?.email}</span>
              <button
                onClick={handleLogout}
                className="text-gray-700 hover:text-gray-900 text-sm font-medium"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Sidebar Navigation */}
      <div className="flex">
        <aside className="w-64 bg-white shadow min-h-screen">
          <nav className="p-6 space-y-2">
            <Link
              href="/dashboard"
              className="block px-4 py-2 rounded text-gray-700 hover:bg-gray-100"
            >
              Dashboard
            </Link>
            <Link
              href="/documents"
              className="block px-4 py-2 rounded text-gray-700 hover:bg-gray-100"
            >
              Documents
            </Link>
            <Link
              href="/chat"
              className="block px-4 py-2 rounded text-gray-700 hover:bg-gray-100"
            >
              Chat
            </Link>
            <Link
              href="/organization"
              className="block px-4 py-2 rounded text-gray-700 hover:bg-gray-100"
            >
              Organization
            </Link>
            <Link
              href="/settings"
              className="block px-4 py-2 rounded text-gray-700 hover:bg-gray-100"
            >
              Settings
            </Link>
            <Link
              href="/admin"
              className="block px-4 py-2 rounded bg-blue-600 text-white"
            >
              Admin
            </Link>
          </nav>
        </aside>

        {/* Main Content */}
        <main className="flex-1 p-8">
          <div className="max-w-4xl">
            <h2 className="text-3xl font-bold text-gray-900 mb-8">Admin Dashboard</h2>

            {/* Admin Stats */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
              <div className="bg-white rounded-lg shadow p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">System Stats</h3>
                <div className="space-y-3 text-sm text-gray-600">
                  <p>Total Users: <span className="font-bold text-gray-900">1</span></p>
                  <p>Total Documents: <span className="font-bold text-gray-900">0</span></p>
                  <p>Total Organizations: <span className="font-bold text-gray-900">1</span></p>
                </div>
              </div>

              <div className="bg-white rounded-lg shadow p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">System Status</h3>
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                    <p className="text-sm text-gray-600">API: Online</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                    <p className="text-sm text-gray-600">Database: Online</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                    <p className="text-sm text-gray-600">Vector DB: Online</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Admin Actions */}
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Admin Actions</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <button className="p-4 border-2 border-gray-300 rounded text-center hover:bg-gray-50 transition">
                  <div className="text-2xl mb-2">👥</div>
                  <div className="font-medium text-gray-900">Manage Users</div>
                  <div className="text-sm text-gray-600">View and manage all users</div>
                </button>
                <button className="p-4 border-2 border-gray-300 rounded text-center hover:bg-gray-50 transition">
                  <div className="text-2xl mb-2">🏢</div>
                  <div className="font-medium text-gray-900">Manage Organizations</div>
                  <div className="text-sm text-gray-600">View and manage organizations</div>
                </button>
                <button className="p-4 border-2 border-gray-300 rounded text-center hover:bg-gray-50 transition">
                  <div className="text-2xl mb-2">📊</div>
                  <div className="font-medium text-gray-900">View Analytics</div>
                  <div className="text-sm text-gray-600">System analytics & reports</div>
                </button>
                <button className="p-4 border-2 border-gray-300 rounded text-center hover:bg-gray-50 transition">
                  <div className="text-2xl mb-2">⚙️</div>
                  <div className="font-medium text-gray-900">System Settings</div>
                  <div className="text-sm text-gray-600">Configure system settings</div>
                </button>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
