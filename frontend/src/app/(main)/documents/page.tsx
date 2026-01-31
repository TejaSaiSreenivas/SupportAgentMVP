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
      <div className="p-8">
        <div className="max-w-2xl mx-auto bg-yellow-50 border border-yellow-200 rounded-lg p-6">
          <h2 className="text-xl font-semibold text-yellow-900 mb-2">⚠️ No Project Selected</h2>
          <p className="text-yellow-800 mb-4">
            Please select a project from the sidebar to view and manage documents.
          </p>
          <p className="text-sm text-yellow-700">
            Documents are organized by project. Select a project to continue.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="max-w-4xl">
        <div className="mb-4">
          <h2 className="text-3xl font-bold text-gray-900">Documents</h2>
          <p className="text-gray-600 mt-1">
            Project: <span className="font-medium">{currentProject.name}</span>
          </p>
        </div>

        {/* Upload Section */}
        <div className="bg-white rounded-lg shadow p-6 mb-8">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Upload Document</h3>
          {uploadError && (
            <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
              {uploadError}
            </div>
          )}
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center">
            <div className="text-4xl mb-2">📤</div>
            <p className="text-gray-600 mb-4">Drag and drop your files here or click to browse</p>
            <label className="inline-block">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={isUploading}
                className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 disabled:opacity-50"
              >
                {isUploading ? 'Uploading...' : 'Choose File'}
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
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-semibold text-gray-900">
              Your Documents ({documents.length})
            </h3>
          </div>

          {isLoading ? (
            <div className="p-6 text-center text-gray-500">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-2"></div>
              Loading documents...
            </div>
          ) : error ? (
            <div className="p-6 text-center text-red-600">
              Error loading documents: {error.message}
            </div>
          ) : documents.length === 0 ? (
            <div className="p-6 text-center text-gray-500">
              No documents yet. Upload one to get started!
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      File Name
                    </th>
                    <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Upload Date
                    </th>
                    <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {documents.map((doc) => (
                    <tr key={doc.doc_id} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center">
                          <span className="text-2xl mr-3">📄</span>
                          <div className="text-sm font-medium text-gray-900">{doc.name}</div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="text-sm text-gray-500">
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
                          onClick={() => handleDelete(doc.doc_id, currentProject.id)}
                          className="text-red-600 hover:text-red-900 transition-colors"
                        >
                          Delete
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
