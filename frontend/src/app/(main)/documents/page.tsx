'use client';

import { useAuth } from '@/hooks/useAuth';
import { useDocuments } from '@/hooks/useFetch';
import { useEffect, useRef, useState } from 'react';

export const dynamic = 'force-dynamic';

export default function DocumentsPage() {
  const { organization, currentProject } = useAuth();
  const { documents, isLoading, error, loadDocuments, uploadDocument, deleteDocument } = useDocuments(currentProject?.id || null);
  const [uploadError, setUploadError] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  console.log('DocumentsPage rendered - organization:', organization?.id, 'project:', currentProject?.id);

  useEffect(() => {
    if (currentProject) {
      loadDocuments();
    }
  }, [currentProject, loadDocuments]);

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

  const handleDelete = async (id: number, projectId: number) => {
    console.log('handleDelete called with id:', id, 'projectId:', projectId);
    if (!confirm('Are you sure you want to delete this document?')) return;
    try {
      await deleteDocument(id, projectId);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Delete failed');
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
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-pink-50 p-8">
      <div className="max-w-6xl mx-auto">
        <div className="mb-8">
          <h2 className="text-4xl font-bold bg-gradient-to-r from-indigo-600 to-pink-600 bg-clip-text text-transparent flex items-center gap-3">
            <span>📄</span>
            <span>Documents</span>
          </h2>
          <p className="text-gray-600 mt-2 text-lg">
            Project: <span className="font-semibold text-indigo-600">{currentProject.name}</span>
          </p>
        </div>

        {/* Upload Section */}
        <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-8 mb-8 border border-gray-100">
          <h3 className="text-xl font-bold text-gray-900 mb-6 flex items-center gap-2">
            <span>📤</span>
            <span>Upload Document</span>
          </h3>
          {uploadError && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm shadow-sm animate-fade-in flex items-center gap-2">
              <span>⚠️</span>
              <span>{uploadError}</span>
            </div>
          )}
          <div className="border-2 border-dashed border-indigo-200 rounded-2xl p-12 text-center bg-gradient-to-br from-indigo-50/50 to-pink-50/50 hover:border-indigo-400 transition-all duration-300">
            <div className="text-6xl mb-4">📤</div>
            <p className="text-gray-700 font-medium mb-6">Drag and drop your files here or click to browse</p>
            <label className="inline-block">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={isUploading}
                className="bg-gradient-to-r from-indigo-600 to-pink-600 text-white px-8 py-3 rounded-xl font-semibold hover:from-indigo-700 hover:to-pink-700 disabled:opacity-50 transition-all duration-200 shadow-lg hover:shadow-xl"
              >
                {isUploading ? '⏳ Uploading...' : '📁 Choose File'}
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
        <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg overflow-hidden border border-gray-100">
          <div className="bg-gradient-to-r from-indigo-600 to-pink-600 px-8 py-5">
            <h3 className="text-xl font-bold text-white flex items-center justify-between">
              <span className="flex items-center gap-2">
                <span>📚</span>
                <span>Your Documents</span>
              </span>
              <span className="bg-white/20 px-4 py-1 rounded-full text-sm">{documents.length}</span>
            </h3>
          </div>

          {isLoading ? (
            <div className="p-12 text-center">
              <div className="inline-block animate-spin rounded-full h-12 w-12 border-4 border-indigo-200 border-t-indigo-600 mb-4"></div>
              <p className="text-gray-600 font-medium">Loading documents...</p>
            </div>
          ) : error ? (
            <div className="p-12 text-center">
              <div className="text-5xl mb-4">❌</div>
              <p className="text-red-600 font-medium">Error loading documents: {error.message}</p>
            </div>
          ) : documents.length === 0 ? (
            <div className="p-12 text-center">
              <div className="text-6xl mb-4">📄</div>
              <p className="text-gray-600 font-medium text-lg">No documents yet. Upload one to get started!</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gradient-to-r from-gray-50 to-gray-100">
                  <tr>
                    <th scope="col" className="px-8 py-4 text-left text-xs font-bold text-gray-700 uppercase tracking-wider">
                      File Name
                    </th>
                    <th scope="col" className="px-8 py-4 text-left text-xs font-bold text-gray-700 uppercase tracking-wider">
                      Upload Date
                    </th>
                    <th scope="col" className="px-8 py-4 text-right text-xs font-bold text-gray-700 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-100">
                  {documents.map((doc, idx) => (
                    <tr key={doc.doc_id} className="hover:bg-gradient-to-r hover:from-indigo-50/50 hover:to-pink-50/50 transition-all duration-200 animate-fade-in" style={{ animationDelay: `${idx * 0.05}s` }}>
                      <td className="px-8 py-5 whitespace-nowrap">
                        <div className="flex items-center gap-3">
                          <div className="text-3xl">📄</div>
                          <div className="text-sm font-semibold text-gray-900">{doc.name}</div>
                        </div>
                      </td>
                      <td className="px-8 py-5 whitespace-nowrap">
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
                      <td className="px-8 py-5 whitespace-nowrap text-right text-sm font-medium">
                        <button
                          onClick={() => handleDelete(doc.doc_id, currentProject.id)}
                          className="bg-red-50 text-red-600 px-4 py-2 rounded-lg hover:bg-red-600 hover:text-white transition-all duration-200 font-semibold"
                        >
                          🗑️ Delete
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
    </div>
  );
}
