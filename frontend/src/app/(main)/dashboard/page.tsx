'use client';

import { useAuth } from '@/hooks/useAuth';
import { useState, useEffect } from 'react';
import Link from 'next/link';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faBuilding, faFolder, faUser, faFileAlt, faCircleQuestion, faExclamationTriangle } from '@fortawesome/free-solid-svg-icons';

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
      <div className="min-h-screen bg-gray-50 flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="flex items-center gap-3 mb-4">
            <FontAwesomeIcon icon={faBuilding} className="text-gray-700 w-8 h-8" />
            <h2 className="text-2xl font-bold text-gray-800">Setup Your Organization</h2>
          </div>
          <p className="text-gray-600 mb-6 text-sm">
            Create an organization to start collaborating with your team and managing projects.
          </p>

          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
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
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm"
                placeholder="My Company"
                disabled={isCreating}
              />
            </div>

            <button
              type="submit"
              disabled={isCreating}
              className="w-full bg-slate-700 text-white py-2.5 rounded-lg font-medium hover:bg-slate-800 transition disabled:opacity-50 text-sm"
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
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-6xl mx-auto">
        <h2 className="text-3xl font-bold text-gray-800 mb-6">Dashboard</h2>

        {showProjectSetup && (
          <div className="mb-6 bg-yellow-50 border border-yellow-200 rounded-lg p-4 flex items-start gap-3">
            <FontAwesomeIcon icon={faExclamationTriangle} className="text-yellow-600 w-5 h-5 mt-0.5" />
            <div>
              <h3 className="text-base font-semibold text-yellow-900 mb-1">No Projects Yet</h3>
              <p className="text-yellow-800 text-sm mb-2">
                You need to create a project to start uploading documents and using the chat feature.
              </p>
              <p className="text-sm text-yellow-700">
                Use the sidebar to create your first project.
              </p>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          {/* Organization Card */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-5">
            <div className="flex items-center gap-2 mb-3">
              <FontAwesomeIcon icon={faBuilding} className="text-gray-600 w-5 h-5" />
              <h3 className="text-sm font-semibold text-gray-700">Organization</h3>
            </div>
            <p className="text-xl font-bold text-gray-900">{organization?.name || 'N/A'}</p>
            <p className="text-xs text-gray-500 mt-1">
              Created: {organization?.creation_date ? new Date(organization.creation_date).toLocaleDateString() : 'N/A'}
            </p>
          </div>

          {/* Current Project Card */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-5">
            <div className="flex items-center gap-2 mb-3">
              <FontAwesomeIcon icon={faFolder} className="text-gray-600 w-5 h-5" />
              <h3 className="text-sm font-semibold text-gray-700">Current Project</h3>
            </div>
            {currentProject ? (
              <>
                <p className="text-xl font-bold text-gray-900">{currentProject.name}</p>
                {currentProject.description && (
                  <p className="text-xs text-gray-500 mt-1">{currentProject.description}</p>
                )}
              </>
            ) : (
              <p className="text-gray-500 text-sm">No project selected</p>
            )}
          </div>

          {/* User Info Card */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-5">
            <div className="flex items-center gap-2 mb-3">
              <FontAwesomeIcon icon={faUser} className="text-gray-600 w-5 h-5" />
              <h3 className="text-sm font-semibold text-gray-700">Your Account</h3>
            </div>
            <p className="text-base font-semibold text-gray-900">{user?.email}</p>
            <p className="text-xs text-gray-500 mt-1">
              Member since: {user?.creation_date ? new Date(user.creation_date).toLocaleDateString() : 'N/A'}
            </p>
          </div>

          {/* Projects Summary Card */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-5">
            <div className="flex items-center gap-2 mb-3">
              <FontAwesomeIcon icon={faFolder} className="text-gray-600 w-5 h-5" />
              <h3 className="text-sm font-semibold text-gray-700">My Projects</h3>
            </div>
            <p className="text-xl font-bold text-gray-900">{projects.length}</p>
            <p className="text-xs text-gray-500 mt-1">
              Active projects in your organization
            </p>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">Quick Actions</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Link
              href="/documents"
              className={`p-4 border-2 rounded-lg text-center transition ${
                currentProject
                  ? 'border-gray-300 hover:bg-gray-50 hover:border-slate-400'
                  : 'border-gray-200 bg-gray-50 cursor-not-allowed opacity-60'
              }`}
              onClick={(e) => !currentProject && e.preventDefault()}
            >
              <FontAwesomeIcon icon={faFileAlt} className="text-gray-700 w-8 h-8 mb-2" />
              <div className="font-semibold text-gray-900 text-sm">Manage Documents</div>
              <div className="text-xs text-gray-600 mt-1">Upload & view files</div>
              {!currentProject && (
                <div className="text-xs text-red-600 mt-2">Select a project first</div>
              )}
            </Link>
            <Link
              href="/playground"
              className={`p-4 border-2 rounded-lg text-center transition ${
                currentProject
                  ? 'border-gray-300 hover:bg-gray-50 hover:border-slate-400'
                  : 'border-gray-200 bg-gray-50 cursor-not-allowed opacity-60'
              }`}
              onClick={(e) => !currentProject && e.preventDefault()}
            >
              <FontAwesomeIcon icon={faCircleQuestion} className="text-gray-700 w-8 h-8 mb-2" />
              <div className="font-semibold text-gray-900 text-sm">Ask a Question</div>
              <div className="text-xs text-gray-600 mt-1">Chat with AI</div>
              {!currentProject && (
                <div className="text-xs text-red-600 mt-2">Select a project first</div>
              )}
            </Link>
            <Link
              href="/organization"
              className="p-4 border-2 border-gray-300 rounded-lg text-center hover:bg-gray-50 hover:border-slate-400 transition"
            >
              <FontAwesomeIcon icon={faBuilding} className="text-gray-700 w-8 h-8 mb-2" />
              <div className="font-semibold text-gray-900 text-sm">Organization</div>
              <div className="text-xs text-gray-600 mt-1">Team & projects</div>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
