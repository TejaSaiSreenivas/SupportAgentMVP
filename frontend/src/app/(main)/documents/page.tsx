'use client';

import { useAuth } from '@/hooks/useAuth';
import { useDocuments } from '@/hooks/useFetch';
import { useEffect, useRef, useState } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faTimes, faTrash, faFile, faCloudUploadAlt, faSpinner, faFileArrowUp } from '@fortawesome/free-solid-svg-icons';

export const dynamic = 'force-dynamic';

export default function DocumentsPage() {
  const { organization, currentProject } = useAuth();
  const { documents, isLoading, error, loadDocuments, uploadDocument, deleteDocument } = useDocuments(currentProject?.id || null);
  const [uploadError, setUploadError] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState<{ id: number; projectId: number; name: string } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  console.log('DocumentsPage rendered - organization:', organization?.id, 'project:', currentProject?.id);

  useEffect(() => {
    if (currentProject) {
      loadDocuments();
    }
  }, [currentProject, loadDocuments]);

  // ESC key to close delete modal
  useEffect(() => {
    const handleEscKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setDeleteConfirm(null);
      }
    };

    document.addEventListener('keydown', handleEscKey);
    return () => document.removeEventListener('keydown', handleEscKey);
  }, []);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    console.log('handleFileUpload called - file:', file?.name);
    
    if (!file) {
      console.warn('No file selected');
      return;
    }
    if (!organization) {
      console.warn('Organization not loaded');
      setUploadError('Organization not loaded. Please refresh the page.');
      return;
    }
    if (!currentProject) {
      console.warn('No project selected');
      setUploadError('Please select a project first.');
      return;
    }

    setUploadError('');
    setIsUploading(true);

    try {
      console.log('Starting upload for file:', file.name, 'org:', organization.id, 'project:', currentProject.id);
      await uploadDocument(file, organization.id, currentProject.id);
      console.log('Upload completed successfully');
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Upload failed';
      console.error('Upload error:', errorMsg);
      setUploadError(errorMsg);
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleDelete = async (id: number, projectId: number, name: string) => {
    setDeleteConfirm({ id, projectId, name });
  };

  const confirmDelete = async () => {
    if (!deleteConfirm) return;
    console.log('confirmDelete called with id:', deleteConfirm.id, 'projectId:', deleteConfirm.projectId);
    try {
      await deleteDocument(deleteConfirm.id, deleteConfirm.projectId);
      setDeleteConfirm(null);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Delete failed');
      setDeleteConfirm(null);
    }
  };

  // Show project selection prompt if no project is selected
  if (!currentProject) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-pink-50 p-8">
        <div className="max-w-2xl mx-auto mt-20">
          <div className="bg-white/80 backdrop-blur-sm border border-yellow-200 rounded-2xl p-8 shadow-lg hover:shadow-xl transition-shadow duration-300">
            <div className="text-center">
              <div className="text-6xl mb-4">📂</div>
              <h2 className="text-2xl font-bold text-gray-900 mb-3">No Project Selected</h2>
              <p className="text-gray-600 mb-2">
                Please select a project from the sidebar to view and manage documents.
              </p>
              <p className="text-sm text-gray-500">
                Documents are organized by project. Select a project to continue.
              </p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-6xl mx-auto">
        <div className="mb-6">
          <h2 className="text-3xl font-bold text-gray-800 flex items-center gap-3">
            <FontAwesomeIcon icon={faFile} className="text-gray-700 w-8 h-8" />
            <span>Documents</span>
          </h2>
          <p className="text-gray-600 mt-2">
            Project: <span className="font-semibold text-gray-800">{currentProject.name}</span>
          </p>
        </div>

        {/* Upload Section */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
            <FontAwesomeIcon icon={faCloudUploadAlt} className="text-gray-600 w-5 h-5" />
            <span>Upload Document</span>
          </h3>
          {uploadError && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm flex items-center gap-2">
              <span>⚠️</span>
              <span>{uploadError}</span>
            </div>
          )}
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center bg-gray-50 hover:border-gray-400 transition-all">
            <div className="text-5xl mb-3">
              <FontAwesomeIcon icon={faCloudUploadAlt} className="text-gray-600 w-5 h-5" />
            </div>
            <p className="text-gray-600 mb-4">Drag and drop your files here or click to browse</p>
            <label className="inline-block">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={isUploading}
                className="bg-slate-700 text-white px-6 py-2.5 rounded-lg hover:bg-slate-800 disabled:opacity-50 transition-all text-sm font-medium"
              >
                {/* {isUploading ? '⏳ Uploading...' : '📁 Choose File'} */}
                {isUploading ? (
                  <>
                    <FontAwesomeIcon icon={faSpinner} className="w-4 h-4" spin />
                    Uploading...
                  </>
                ) : (
                  <>
                    <FontAwesomeIcon icon={faFileArrowUp} className="w-4 h-4" />
                    Choose File
                  </>
                )}
              </button>
              <input
                ref={fileInputRef}
                type="file"
                onChange={handleFileUpload}
                disabled={isUploading}
                className="hidden"
              />
            </label>
          </div>
        </div>

        {/* Documents List */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
          <div className="bg-slate-700 px-6 py-4">
            <h3 className="text-lg font-semibold text-white flex items-center justify-between">
              <span className="flex items-center gap-2">
                <span>📚</span>
                <span>Your Documents</span>
              </span>
              <span className="bg-white/20 px-3 py-1 rounded-full text-sm">{documents.length}</span>
            </h3>
          </div>

          {isLoading ? (
            <div className="p-8 text-center">
              <div className="inline-block animate-spin rounded-full h-10 w-10 border-4 border-gray-200 border-t-slate-700 mb-3"></div>
              <p className="text-gray-600">Loading documents...</p>
            </div>
          ) : error ? (
            <div className="p-8 text-center">
              <div className="text-4xl mb-3">❌</div>
              <p className="text-red-600">Error loading documents: {error.message}</p>
            </div>
          ) : documents.length === 0 ? (
            <div className="p-8 text-center">
              <div className="text-5xl mb-3">📄</div>
              <p className="text-gray-600">No documents yet. Upload one to get started!</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th scope="col" className="px-6 py-3 text-left text-xs font-semibold text-gray-700 uppercase">
                      File Name
                    </th>
                    <th scope="col" className="px-6 py-3 text-left text-xs font-semibold text-gray-700 uppercase">
                      Upload Date
                    </th>
                    <th scope="col" className="px-6 py-3 text-right text-xs font-semibold text-gray-700 uppercase">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-100">
                  {documents.map((doc, idx) => (
                    <tr key={doc.doc_id} className="hover:bg-gray-50 transition-colors">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center gap-3">
                          <div className="text-2xl">📄</div>
                          <div className="text-sm font-medium text-gray-900">{doc.name}</div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="text-sm text-gray-600">
                          {new Date(doc.upload_date).toLocaleDateString('en-US', {
                            year: 'numeric',
                            month: 'short',
                            day: 'numeric',
                            hour: '2-digit',
                            minute: '2-digit'
                          })}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                        <button
                          onClick={() => handleDelete(doc.doc_id, currentProject.id, doc.name)}
                          className="bg-red-50 text-red-600 px-3 py-2 rounded-lg hover:bg-red-600 hover:text-white transition-all duration-200 font-medium text-sm flex items-center gap-2 ml-auto"
                        >
                          <FontAwesomeIcon icon={faTrash} className="w-3.5 h-3.5" />
                          <span>Delete</span>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {deleteConfirm && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-[100]" onClick={() => setDeleteConfirm(null)}>
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between p-4 border-b border-gray-200">
              <h3 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                <FontAwesomeIcon icon={faTrash} className="text-red-600 w-5 h-5" />
                <span>Confirm Delete</span>
              </h3>
              <button
                onClick={() => setDeleteConfirm(null)}
                className="text-gray-400 hover:text-gray-600 transition-colors"
              >
                <FontAwesomeIcon icon={faTimes} className="w-5 h-5" />
              </button>
            </div>
            <div className="p-6">
              <p className="text-gray-700 mb-2">Are you sure you want to delete this document?</p>
              <p className="text-sm font-semibold text-gray-900 bg-gray-50 p-3 rounded border border-gray-200">
                {deleteConfirm.name}
              </p>
              <p className="text-sm text-red-600 mt-3">This action cannot be undone.</p>
            </div>
            <div className="flex justify-end gap-3 p-4 border-t border-gray-200">
              <button
                onClick={() => setDeleteConfirm(null)}
                className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors text-sm font-medium"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors text-sm font-medium flex items-center gap-2"
              >
                <FontAwesomeIcon icon={faTrash} className="w-3.5 h-3.5" />
                <span>Delete</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
