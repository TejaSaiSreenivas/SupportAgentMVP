'use client';

import { useAuth } from '@/hooks/useAuth';
import { useState, useEffect } from 'react';
import { apiClient } from '@/lib/api';
import { ProjectWithUsers } from '@/lib/types';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faBuilding, faFolder, faUsers, faCalendar, faEdit, faTrash, faTimes, faUserPlus } from '@fortawesome/free-solid-svg-icons';

export const dynamic = 'force-dynamic';

export default function OrganizationPage() {
  const { organization, projects, loadProjects, setCurrentProject } = useAuth();
  const [projectsList, setProjectsList] = useState<ProjectWithUsers[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [showMembersModal, setShowMembersModal] = useState(false);
  const [selectedProject, setSelectedProject] = useState<ProjectWithUsers | null>(null);

  useEffect(() => {
    loadProjectDetails();
  }, [projects]);

  const loadProjectDetails = async () => {
    setIsLoading(true);
    try {
      const detailedProjects = await Promise.all(
        projects.map(p => apiClient.getProjectDetails(p.id))
      );
      setProjectsList(detailedProjects);
    } catch (err) {
      console.error('Failed to load project details:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteProject = (project: ProjectWithUsers) => {
    setSelectedProject(project);
    setShowDeleteModal(true);
  };

  const confirmDelete = async () => {
    if (!selectedProject) return;

    try {
      await apiClient.deleteProject(selectedProject.id);
      await loadProjects();
      loadProjectDetails();
      setShowDeleteModal(false);
      setSelectedProject(null);
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to delete project');
    }
  };

  const handleEditProject = (project: ProjectWithUsers) => {
    setSelectedProject(project);
    setShowEditModal(true);
  };

  if (!organization) {
    return (
      <div className="p-8">
        <div className="max-w-2xl mx-auto bg-yellow-50 border border-yellow-200 rounded-lg p-6">
          <h2 className="text-xl font-semibold text-yellow-900 mb-2">⚠️ No Organization</h2>
          <p className="text-yellow-800">
            Please create an organization first from the dashboard.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-6xl mx-auto">
        <h2 className="text-3xl font-bold text-gray-800 mb-6 flex items-center gap-3">
          <FontAwesomeIcon icon={faBuilding} className="text-gray-700 w-8 h-8" />
          <span>Organization & Projects</span>
        </h2>

        {/* Organization Info */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
            <FontAwesomeIcon icon={faBuilding} className="text-gray-600 w-5 h-5" />
            <span>Organization Information</span>
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-600 mb-1">
                Organization Name
              </label>
              <p className="text-base font-semibold text-gray-900">{organization.name}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-600 mb-1">
                Organization ID
              </label>
              <p className="text-base font-semibold text-gray-900">{organization.id}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-600 mb-1">
                Created On
              </label>
              <p className="text-base font-semibold text-gray-900">
                {new Date(organization.creation_date).toLocaleDateString()}
              </p>
            </div>
          </div>
        </div>

        {/* Projects Section */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
          <div className="bg-slate-700 px-6 py-4 flex justify-between items-center">
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
              <FontAwesomeIcon icon={faFolder} className="w-5 h-5" />
              <span>Projects ({projectsList.length})</span>
            </h3>
          </div>

          {isLoading ? (
            <div className="p-6 text-center text-gray-500">
              <div className="animate-spin rounded-full h-8 w-8 border-4 border-gray-200 border-t-slate-700 mx-auto mb-2"></div>
              Loading projects...
            </div>
          ) : projectsList.length === 0 ? (
            <div className="p-6 text-center text-gray-500">
              <p className="mb-2">No projects yet.</p>
              <p className="text-sm">Use the sidebar to create your first project.</p>
            </div>
          ) : (
            <div className="divide-y divide-gray-200">
              {projectsList.map((project) => (
                <div key={project.id} className="p-6 hover:bg-gray-50 transition-colors">
                  <div className="flex justify-between items-start mb-3">
                    <div className="flex-1">
                      <h4 className="text-base font-semibold text-gray-900">{project.name}</h4>
                      {project.description && (
                        <p className="text-gray-600 mt-1 text-sm">{project.description}</p>
                      )}
                    </div>
                    <div className="flex gap-2 ml-4">
                      <button                        onClick={() => {
                          setSelectedProject(project);
                          setShowMembersModal(true);
                        }}
                        className="text-blue-600 hover:text-blue-700 text-sm font-medium px-3 py-1.5 rounded hover:bg-blue-50 transition-colors flex items-center gap-1.5"
                      >
                        <FontAwesomeIcon icon={faUsers} className="w-3.5 h-3.5" />
                        <span>Members</span>
                      </button>
                      <button                        onClick={() => handleEditProject(project)}
                        className="text-slate-700 hover:text-slate-900 text-sm font-medium px-3 py-1.5 rounded hover:bg-gray-100 transition-colors flex items-center gap-1.5"
                      >
                        <FontAwesomeIcon icon={faEdit} className="w-3.5 h-3.5" />
                        <span>Edit</span>
                      </button>
                      <button
                        onClick={() => handleDeleteProject(project)}
                        className="text-red-600 hover:text-red-700 text-sm font-medium px-3 py-1.5 rounded hover:bg-red-50 transition-colors flex items-center gap-1.5"
                      >
                        <FontAwesomeIcon icon={faTrash} className="w-3.5 h-3.5" />
                        <span>Delete</span>
                      </button>
                    </div>
                  </div>
                  <div className="flex items-center gap-4 text-sm text-gray-500">
                    <span className="flex items-center gap-1.5">
                      <FontAwesomeIcon icon={faUsers} className="w-4 h-4" />
                      {project.user_count || 0} members
                    </span>
                    <span className="flex items-center gap-1.5">
                      <FontAwesomeIcon icon={faCalendar} className="w-4 h-4" />
                      Created {new Date(project.creation_date).toLocaleDateString()}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {showDeleteModal && selectedProject && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-[100]" onClick={() => setShowDeleteModal(false)}>
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between p-4 border-b border-gray-200">
              <h3 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                <FontAwesomeIcon icon={faTrash} className="text-red-600 w-5 h-5" />
                <span>Delete Project</span>
              </h3>
              <button
                onClick={() => setShowDeleteModal(false)}
                className="text-gray-400 hover:text-gray-600 transition-colors"
              >
                <FontAwesomeIcon icon={faTimes} className="w-5 h-5" />
              </button>
            </div>
            <div className="p-6">
              <p className="text-gray-700 mb-2">Are you sure you want to delete this project?</p>
              <p className="text-sm font-semibold text-gray-900 bg-gray-50 p-3 rounded border border-gray-200">
                {selectedProject.name}
              </p>
              <p className="text-sm text-red-600 mt-3">This action cannot be undone. All documents and data will be permanently deleted.</p>
            </div>
            <div className="flex justify-end gap-3 p-4 border-t border-gray-200">
              <button
                onClick={() => setShowDeleteModal(false)}
                className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors text-sm font-medium"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors text-sm font-medium flex items-center gap-2"
              >
                <FontAwesomeIcon icon={faTrash} className="w-3.5 h-3.5" />
                <span>Delete Project</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Edit Project Modal */}
      {showEditModal && selectedProject && (
        <EditProjectModal
          project={selectedProject}
          onClose={() => {
            setShowEditModal(false);
            setSelectedProject(null);
          }}
          onSuccess={() => {
            loadProjects();
            loadProjectDetails();
            setShowEditModal(false);
            setSelectedProject(null);
          }}
        />
      )}

      {/* Members Modal */}
      {showMembersModal && selectedProject && (
        <MembersModal
          project={selectedProject}
          onClose={() => {
            setShowMembersModal(false);
            setSelectedProject(null);
          }}
          onSuccess={() => {
            loadProjectDetails();
          }}
        />
      )}
    </div>
  );
}

function EditProjectModal({
  project,
  onClose,
  onSuccess,
}: {
  project: ProjectWithUsers;
  onClose: () => void;
  onSuccess: () => void;
}) {
  const [name, setName] = useState(project.name);
  const [description, setDescription] = useState(project.description || '');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      await apiClient.updateProject(project.id, name, undefined, description);
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update project');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-[100]" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md mx-4" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
            <FontAwesomeIcon icon={faEdit} className="text-gray-700 w-5 h-5" />
            <span>Edit Project</span>
          </h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <FontAwesomeIcon icon={faTimes} className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6">

        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Project Name *
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm"
              disabled={isLoading}
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Description
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm"
              rows={3}
              disabled={isLoading}
            />
          </div>

          <div className="flex justify-end gap-3 pt-4">
            <button
              type="button"
              onClick={onClose}
              disabled={isLoading}
              className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors text-sm font-medium disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isLoading}
              className="px-4 py-2 bg-slate-700 text-white rounded-md hover:bg-slate-800 transition-colors text-sm font-medium disabled:opacity-50"
            >
              {isLoading ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </form>
        </div>
      </div>
    </div>
  );
}

function MembersModal({
  project,
  onClose,
  onSuccess,
}: {
  project: ProjectWithUsers;
  onClose: () => void;
  onSuccess: () => void;
}) {
  const [newMemberEmail, setNewMemberEmail] = useState('');
  const [newMemberRole, setNewMemberRole] = useState('member');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  // ESC key to close modal
  useEffect(() => {
    const handleEscKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose();
      }
    };

    document.addEventListener('keydown', handleEscKey);
    return () => document.removeEventListener('keydown', handleEscKey);
  }, [onClose]);

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      // For now, we'll just show a message that this feature needs backend support
      // In a real implementation, you'd call an API endpoint to add the member
      setError('This feature requires backend API support to add members by email.');
      setIsLoading(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add member');
      setIsLoading(false);
    }
  };

  const handleRemoveMember = async (userId: number) => {
    if (!confirm('Are you sure you want to remove this member from the project?')) return;

    try {
      await apiClient.removeUserFromProject(project.id, userId);
      onSuccess();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to remove member');
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-[100]" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-2xl mx-4 max-h-[80vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-gray-200 sticky top-0 bg-white">
          <h2 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
            <FontAwesomeIcon icon={faUsers} className="text-gray-700 w-5 h-5" />
            <span>Project Members - {project.name}</span>
          </h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <FontAwesomeIcon icon={faTimes} className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6">
          {/* Add Member Form */}
          <div className="mb-6 p-4 bg-gray-50 rounded-lg border border-gray-200">
            <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
              <FontAwesomeIcon icon={faUserPlus} className="w-4 h-4" />
              Add New Member
            </h3>
            {error && (
              <div className="mb-3 p-3 bg-yellow-50 border border-yellow-200 rounded-lg text-yellow-700 text-sm">
                {error}
              </div>
            )}
            <form onSubmit={handleAddMember} className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Email Address *
                  </label>
                  <input
                    type="email"
                    value={newMemberEmail}
                    onChange={(e) => setNewMemberEmail(e.target.value)}
                    required
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm"
                    placeholder="user@example.com"
                    disabled={isLoading}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Role *
                  </label>
                  <select
                    value={newMemberRole}
                    onChange={(e) => setNewMemberRole(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm"
                    disabled={isLoading}
                  >
                    <option value="member">Member</option>
                    <option value="admin">Admin</option>
                    <option value="viewer">Viewer</option>
                  </select>
                </div>
              </div>
              <button
                type="submit"
                disabled={isLoading}
                className="w-full px-4 py-2 bg-slate-700 text-white rounded-lg hover:bg-slate-800 transition-colors text-sm font-medium disabled:opacity-50 flex items-center justify-center gap-2"
              >
                <FontAwesomeIcon icon={faUserPlus} className="w-4 h-4" />
                {isLoading ? 'Adding...' : 'Add Member'}
              </button>
            </form>
          </div>

          {/* Members List */}
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-3">
              Current Members ({project.users?.length || 0})
            </h3>
            {project.users && project.users.length > 0 ? (
              <div className="space-y-2">
                {project.users.map((user) => (
                  <div
                    key={user.id}
                    className="flex items-center justify-between p-3 bg-white border border-gray-200 rounded-lg hover:border-gray-300 transition-colors"
                  >
                    <div className="flex-1">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-slate-100 rounded-full flex items-center justify-center">
                          <FontAwesomeIcon icon={faUsers} className="text-slate-600 w-4 h-4" />
                        </div>
                        <div>
                          <p className="font-medium text-gray-900 text-sm">
                            {user.first_name && user.last_name
                              ? `${user.first_name} ${user.last_name}`
                              : user.email}
                          </p>
                          <p className="text-xs text-gray-500">{user.email}</p>
                          <div className="flex items-center gap-3 mt-1">
                            <span className="text-xs text-gray-500 flex items-center gap-1">
                              <FontAwesomeIcon icon={faCalendar} className="w-3 h-3" />
                              Joined {user.creation_date ? new Date(user.creation_date).toLocaleDateString() : 'N/A'}
                            </span>
                            <span className="text-xs bg-slate-100 text-slate-700 px-2 py-0.5 rounded font-medium">
                              Member
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>
                    <button
                      onClick={() => handleRemoveMember(user.id)}
                      className="text-red-600 hover:text-red-700 text-sm font-medium px-3 py-1.5 rounded hover:bg-red-50 transition-colors"
                    >
                      Remove
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 bg-gray-50 rounded-lg border border-gray-200">
                <FontAwesomeIcon icon={faUsers} className="text-gray-400 w-12 h-12 mb-2" />
                <p className="text-sm text-gray-500">No members yet</p>
                <p className="text-xs text-gray-400 mt-1">Add members to collaborate on this project</p>
              </div>
            )}
          </div>
        </div>

        <div className="flex justify-end p-4 border-t border-gray-200 bg-gray-50">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors text-sm font-medium"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
