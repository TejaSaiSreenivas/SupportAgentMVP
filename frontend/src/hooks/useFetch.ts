'use client';

import { useCallback, useState } from 'react';
import { Document } from '@/lib/types';
import { apiClient } from '@/lib/api';

interface UseFetchState<T> {
  data: T | null;
  isLoading: boolean;
  error: Error | null;
}

export function useFetch<T>(initialData: T | null = null) {
  const [state, setState] = useState<UseFetchState<T>>({
    data: initialData,
    isLoading: false,
    error: null,
  });

  const fetch = useCallback(async (fn: () => Promise<T>) => {
    setState({ data: null, isLoading: true, error: null });
    try {
      const data = await fn();
      setState({ data, isLoading: false, error: null });
      return data;
    } catch (error) {
      const err = error instanceof Error ? error : new Error(String(error));
      setState({ data: null, isLoading: false, error: err });
      throw err;
    }
  }, []);

  return { ...state, fetch };
}

export function useDocuments(projectId: number | null) {
  const { data: documents, isLoading, error, fetch } = useFetch<Document[]>([]);

  const loadDocuments = useCallback(async () => {
    if (!projectId) {
      console.log('📄 No projectId provided, skipping load');
      return [];
    }
    console.log('📄 Loading documents for project:', projectId);
    try {
      const result = await fetch(() => apiClient.getDocuments(projectId));
      console.log('📄 getDocuments raw result:', result);
      
      // Ensure result is always an array
      if (!Array.isArray(result)) {
        console.log('📄 Result is not an array, extracting...');
        // If API returns wrapped response like { documents: [...] }
        const docsArray = (result as any)?.documents || (result as any)?.data || [];
        console.log('📄 Extracted array:', docsArray);
        return Array.isArray(docsArray) ? docsArray : [];
      }
      console.log('📄 Returning', result.length, 'documents');
      return result || [];
    } catch (err) {
      console.error('❌ Error loading documents:', err);
      return [];
    }
  }, [fetch, projectId]);

  const uploadDocument = useCallback(
    async (file: File, orgId: number, projectId: number) => {
      try {
        console.log('📤 uploadDocument hook called with:', file.name, 'orgId:', orgId, 'projectId:', projectId);
        const result = await apiClient.uploadDocument(file, orgId, projectId);
        console.log('📤 uploadDocument result:', result);
        // Reload documents after upload
        console.log('📤 Reloading documents after upload...');
        await loadDocuments();
        console.log('📤 Documents reloaded');
        return result;
      } catch (err) {
        console.error('❌ uploadDocument error:', err);
        throw err;
      }
    },
    [loadDocuments]
  );

  const deleteDocument = useCallback(
    async (id: number, projectId: number) => {
      console.log('❌ deleteDocument hook called with id:', id, 'projectId:', projectId);
      await apiClient.deleteDocument(id, projectId);
      // Reload documents after delete
      await loadDocuments();
    },
    [loadDocuments]
  );

  return {
    documents: Array.isArray(documents) ? documents : [],
    isLoading,
    error,
    loadDocuments,
    uploadDocument,
    deleteDocument,
  };
}
