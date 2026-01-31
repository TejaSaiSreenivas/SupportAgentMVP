'use client';

import { useAuth } from '@/hooks/useAuth';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faUser, faEnvelope, faIdCard, faCalendar, faLock } from '@fortawesome/free-solid-svg-icons';

export const dynamic = 'force-dynamic';
import { useState } from 'react';

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const router = useRouter();

  const handleLogout = () => {
    logout();
    router.push('/');
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (newPassword !== confirmPassword) {
      setError('New passwords do not match');
      return;
    }

    if (newPassword.length < 6) {
      setError('Password must be at least 6 characters');
      return;
    }

    // TODO: Call API to change password
    setSuccess('Password changed successfully!');
    setCurrentPassword('');
    setNewPassword('');
    setConfirmPassword('');
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navigation */}
      {/* <nav className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <h1 className="text-2xl font-bold text-gray-900">RAG Support Agent</h1>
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
      </nav> */}

      {/* Sidebar Navigation */}
      {/* <div className="flex">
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
              className="block px-4 py-2 rounded bg-blue-600 text-white"
            >
              Settings
            </Link>
          </nav>
        </aside> */}

        {/* Main Content */}
        <main className="min-h-screen bg-gray-50 p-6">
          <div className="max-w-4xl mx-auto">
            <h2 className="text-3xl font-bold text-gray-800 mb-6">Account Settings</h2>

            {/* Profile Section */}
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
              <div className="flex items-center gap-2 mb-4">
                <FontAwesomeIcon icon={faUser} className="text-gray-600 w-5 h-5" />
                <h3 className="text-lg font-semibold text-gray-800">Profile Information</h3>
              </div>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-600 mb-1 flex items-center gap-2">
                    <FontAwesomeIcon icon={faEnvelope} className="w-4 h-4" />
                    Email Address
                  </label>
                  <p className="text-base font-semibold text-gray-900">{user?.email}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-600 mb-1 flex items-center gap-2">
                    <FontAwesomeIcon icon={faIdCard} className="w-4 h-4" />
                    User ID
                  </label>
                  <p className="text-base font-semibold text-gray-900">{user?.id}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-600 mb-1 flex items-center gap-2">
                    <FontAwesomeIcon icon={faCalendar} className="w-4 h-4" />
                    Member Since
                  </label>
                  <p className="text-base font-semibold text-gray-900">
                    {user?.creation_date
                      ? new Date(user.creation_date).toLocaleDateString()
                      : 'N/A'}
                  </p>
                </div>
              </div>
            </div>

            {/* Change Password Section */}
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <div className="flex items-center gap-2 mb-4">
                <FontAwesomeIcon icon={faLock} className="text-gray-600 w-5 h-5" />
                <h3 className="text-lg font-semibold text-gray-800">Change Password</h3>
              </div>

              {error && (
                <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
                  {error}
                </div>
              )}

              {success && (
                <div className="mb-4 p-4 bg-green-50 border border-green-200 rounded text-green-700 text-sm">
                  {success}
                </div>
              )}

              <form onSubmit={handlePasswordChange} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Current Password
                  </label>
                  <input
                    type="password"
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    required
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm"
                    placeholder="••••••••"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    New Password
                  </label>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    required
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm"
                    placeholder="••••••••"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Confirm New Password
                  </label>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    required
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm"
                    placeholder="••••••••"
                  />
                </div>

                <button
                  type="submit"
                  className="w-full bg-slate-700 text-white py-2.5 rounded-lg font-medium hover:bg-slate-800 transition text-sm"
                >
                  Update Password
                </button>
              </form>
            </div>
          </div>
        </main>
      </div>
    // </div>
  );
}
