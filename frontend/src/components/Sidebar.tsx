'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useAuth } from '@/hooks/useAuth';
import { useState, useEffect } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faChartLine, faFileAlt, faRobot, faBuilding, faCog, faFolder, faPlus, faTimes, faChevronDown, faCheck } from '@fortawesome/free-solid-svg-icons';

export default function Sidebar() {
  const pathname = usePathname();
  const { currentProject, projects, setCurrentProject, loadProjects } = useAuth();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showProjectDropdown, setShowProjectDropdown] = useState(false);

  const navItems = [
    { href: '/dashboard', label: 'Dashboard', icon: faChartLine },
    { href: '/documents', label: 'Documents', icon: faFileAlt },
    { href: '/playground', label: 'Playground', icon: faRobot },
    { href: '/organization', label: 'Organization', icon: faBuilding },
    { href: '/settings', label: 'Settings', icon: faCog },
  ];

  return (
    <>
      <aside className="w-64 bg-white shadow-sm border-r border-gray-200 min-h-screen flex flex-col">
        {/* Project Selector */}
        <div className="p-4 border-b border-gray-200">
          <label className="block text-xs font-semibold text-gray-600 mb-2 uppercase flex items-center gap-2">
            <FontAwesomeIcon icon={faFolder} className="w-3.5 h-3.5" />
            Current Project
          </label>
          {projects.length > 0 ? (
            <>
              <div className="relative">
                <button
                  onClick={() => setShowProjectDropdown(!showProjectDropdown)}
                  className="w-full px-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none text-sm bg-white hover:bg-gray-50 transition-colors flex items-center justify-between text-left"
                >
                  <span className="flex items-center gap-2 text-gray-800 font-medium">
                    <FontAwesomeIcon icon={faFolder} className="w-3.5 h-3.5 text-slate-600" />
                    {currentProject?.name || 'Select a project'}
                  </span>
                  <FontAwesomeIcon 
                    icon={faChevronDown} 
                    className={`w-3.5 h-3.5 text-gray-500 transition-transform ${showProjectDropdown ? 'rotate-180' : ''}`}
                  />
                </button>
                
                {showProjectDropdown && (
                  <div className="absolute z-50 mt-1 w-full bg-white border border-gray-300 rounded-lg shadow-lg max-h-60 overflow-auto">
                    <div 
                      onClick={() => {
                        setCurrentProject(null);
                        setShowProjectDropdown(false);
                      }}
                      className="px-3 py-2.5 hover:bg-gray-100 cursor-pointer text-sm text-gray-500 border-b border-gray-200"
                    >
                      Select a project
                    </div>
                    {projects.map((project) => (
                      <div
                        key={project.id}
                        onClick={() => {
                          setCurrentProject(project);
                          setShowProjectDropdown(false);
                        }}
                        className={`px-3 py-2.5 hover:bg-slate-50 cursor-pointer text-sm flex items-center justify-between transition-colors ${
                          currentProject?.id === project.id ? 'bg-slate-100' : ''
                        }`}
                      >
                        <span className="flex items-center gap-2 text-gray-800 font-medium">
                          <FontAwesomeIcon icon={faFolder} className="w-3.5 h-3.5 text-slate-600" />
                          {project.name}
                        </span>
                        {currentProject?.id === project.id && (
                          <FontAwesomeIcon icon={faCheck} className="w-4 h-4 text-slate-700" />
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
              <button
                onClick={() => setShowCreateModal(true)}
                className="w-full mt-2 px-3 py-2 bg-slate-100 text-slate-700 rounded-lg hover:bg-slate-200 transition-colors text-sm font-medium flex items-center justify-center gap-2"
              >
                <FontAwesomeIcon icon={faPlus} className="w-3.5 h-3.5" />
                Add Project
              </button>
            </>
          ) : (
            <div className="text-center">
              <p className="text-sm text-gray-500 mb-2">No projects yet</p>
              <button
                onClick={() => setShowCreateModal(true)}
                className="w-full px-3 py-2 bg-slate-700 text-white rounded-lg hover:bg-slate-800 transition-colors text-sm font-medium flex items-center justify-center gap-2"
              >
                <FontAwesomeIcon icon={faPlus} className="w-3.5 h-3.5" />
                Create Project
              </button>
            </div>
          )}
        </div>

        {/* Navigation Links */}
        <nav className="p-3 space-y-1 flex-1">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors text-sm font-medium ${
                  isActive
                    ? 'bg-slate-700 text-white'
                    : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                <FontAwesomeIcon icon={item.icon} className="w-4 h-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </aside>

      {/* Create Project Modal */}
      {showCreateModal && (
        <CreateProjectModal
          onClose={() => setShowCreateModal(false)}
          onSuccess={() => {
            loadProjects();
            setShowCreateModal(false);
          }}
        />
      )}
    </>
  );
}

function CreateProjectModal({ onClose, onSuccess }: { onClose: () => void; onSuccess: () => void }) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const { organization, setCurrentProject } = useAuth();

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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      if (!organization) {
        throw new Error('No organization selected');
      }
      
      const { apiClient } = await import('@/lib/api');
      const newProject = await apiClient.createProject(name, organization.id, description);
      setCurrentProject(newProject);
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create project');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-[100]" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md mx-4" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
            <FontAwesomeIcon icon={faFolder} className="text-gray-700 w-5 h-5" />
            <span>Create New Project</span>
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
              placeholder="My Awesome Project"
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
              placeholder="Project description (optional)"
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
              {isLoading ? 'Creating...' : 'Create'}
            </button>
          </div>
        </form>
        </div>
      </div>
    </div>
  );
}
