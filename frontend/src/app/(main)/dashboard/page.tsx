'use client';

import { useAuth } from '@/hooks/useAuth';
import { useState, useEffect } from 'react';
import Link from 'next/link';

export const dynamic = 'force-dynamic';

export default function Dashboard() {
  const { user, organization, currentProject, projects, createOrganization, loadProjects } = useAuth();
  const [showOrgSetup, setShowOrgSetup] = useState(false);
  const [orgName, setOrgName] = useState('');
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    // Check if user needs to set up organization
    if (user && !organization) {
      setShowOrgSetup(true);
    } else if (organization) {
      loadProjects();
    }
  }, [user, organization, loadProjects]);

  const handleCreateOrganization = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsCreating(true);

    try {
      await createOrganization(orgName);
      setShowOrgSetup(false);
      // Projects will be loaded after organization is created
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create organization');
    } finally {
      setIsCreating(false);
    }
  };

  // Organization Setup Screen
  if (showOrgSetup) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="max-w-md w-full bg-white rounded-lg shadow-lg p-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">Setup Your Organization</h2>
          <p className="text-gray-600 mb-6">
            Create an organization to start collaborating with your team and managing projects.
          </p>

          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleCreateOrganization} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Organization Name *
              </label>
              <input
                type="text"
                value={orgName}
                onChange={(e) => setOrgName(e.target.value)}
                required
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none"
                placeholder="My Company"
                disabled={isCreating}
              />
            </div>

            <button
              type="submit"
              disabled={isCreating}
              className="w-full bg-blue-600 text-white py-2 rounded-lg font-medium hover:bg-blue-700 transition disabled:opacity-50"
            >
              {isCreating ? 'Creating...' : 'Create Organization'}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // Project Setup Warning (if no projects exist)
  const showProjectSetup = organization && projects.length === 0;

  return (
    <div className="p-8">
      <div className="max-w-4xl">
        <h2 className="text-3xl font-bold text-gray-900 mb-8">Welcome to your Dashboard</h2>

        {showProjectSetup && (
          <div className="mb-8 bg-yellow-50 border border-yellow-200 rounded-lg p-6">
            <h3 className="text-lg font-semibold text-yellow-900 mb-2">⚠️ No Projects Yet</h3>
            <p className="text-yellow-800 mb-4">
              You need to create a project to start uploading documents and using the chat feature.
            </p>
            <p className="text-sm text-yellow-700">
              Use the sidebar to create your first project.
            </p>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          {/* Organization Card */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Organization</h3>
            <p className="text-2xl font-bold text-blue-600">{organization?.name || 'N/A'}</p>
            <p className="text-sm text-gray-600 mt-2">
              Created: {organization?.creation_date ? new Date(organization.creation_date).toLocaleDateString() : 'N/A'}
            </p>
          </div>

          {/* Current Project Card */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Current Project</h3>
            {currentProject ? (
              <>
                <p className="text-2xl font-bold text-green-600">{currentProject.name}</p>
                {currentProject.description && (
                  <p className="text-sm text-gray-600 mt-2">{currentProject.description}</p>
                )}
              </>
            ) : (
              <p className="text-gray-500">No project selected</p>
            )}
          </div>

          {/* User Info Card */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Your Account</h3>
            <p className="text-lg text-gray-700">{user?.email}</p>
            <p className="text-sm text-gray-600 mt-2">
              Member since: {user?.creation_date ? new Date(user.creation_date).toLocaleDateString() : 'N/A'}
            </p>
          </div>

          {/* Projects Summary Card */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">My Projects</h3>
            <p className="text-2xl font-bold text-purple-600">{projects.length}</p>
            <p className="text-sm text-gray-600 mt-2">
              Active projects in your organization
            </p>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Link
              href="/documents"
              className={`p-4 border-2 rounded text-center transition ${
                currentProject
                  ? 'border-blue-300 hover:bg-blue-50'
                  : 'border-gray-200 bg-gray-50 cursor-not-allowed opacity-60'
              }`}
              onClick={(e) => !currentProject && e.preventDefault()}
            >
              <div className="text-2xl mb-2">📄</div>
              <div className="font-medium text-gray-900">Manage Documents</div>
              <div className="text-sm text-gray-600">Upload & view files</div>
              {!currentProject && (
                <div className="text-xs text-red-600 mt-2">Select a project first</div>
              )}
            </Link>
            <Link
              href="/chat"
              className={`p-4 border-2 rounded text-center transition ${
                currentProject
                  ? 'border-green-300 hover:bg-green-50'
                  : 'border-gray-200 bg-gray-50 cursor-not-allowed opacity-60'
              }`}
              onClick={(e) => !currentProject && e.preventDefault()}
            >
              <div className="text-2xl mb-2">💬</div>
              <div className="font-medium text-gray-900">Ask a Question</div>
              <div className="text-sm text-gray-600">Chat with AI</div>
              {!currentProject && (
                <div className="text-xs text-red-600 mt-2">Select a project first</div>
              )}
            </Link>
            <Link
              href="/organization"
              className="p-4 border-2 border-purple-300 rounded text-center hover:bg-purple-50 transition"
            >
              <div className="text-2xl mb-2">🏢</div>
              <div className="font-medium text-gray-900">Organization</div>
              <div className="text-sm text-gray-600">Team & projects</div>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
