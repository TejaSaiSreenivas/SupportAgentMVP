'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { useRouter } from 'next/navigation';
import { Organization } from '@/lib/types';
import { apiClient } from '@/lib/api';

export const dynamic = 'force-dynamic';

export default function SelectOrganizationPage() {
  const [availableOrgs, setAvailableOrgs] = useState<Organization[]>([]);
  const [selectedOrgId, setSelectedOrgId] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSelecting, setIsSelecting] = useState(false);
  const [error, setError] = useState('');
  const { user, organization, selectOrganization } = useAuth();
  const router = useRouter();

  useEffect(() => {
    // If user already has an organization, redirect to dashboard
    if (organization) {
      console.log('User already has organization, redirecting to dashboard');
      router.push('/dashboard');
      return;
    }

    const loadOrganizations = async () => {
      try {
        // Check if we have stored organizations
        const storedOrgs = localStorage.getItem('available_organizations');
        if (storedOrgs) {
          const orgs = JSON.parse(storedOrgs);
          setAvailableOrgs(orgs);
          if (orgs.length === 1) {
            // Only one org, auto-select it
            setSelectedOrgId(orgs[0].id);
          } else if (orgs.length === 0) {
            // No organizations, go to dashboard to create one
            localStorage.removeItem('available_organizations');
            router.push('/dashboard');
            return;
          }
        } else if (user?.id) {
          // Fetch user's organizations
          const orgs = await apiClient.getUserOrganizations(user.id);
          setAvailableOrgs(orgs);
          
          if (orgs.length === 0) {
            localStorage.removeItem('available_organizations');
            router.push('/dashboard');
            return;
          }
          
          localStorage.setItem('available_organizations', JSON.stringify(orgs));
          if (orgs.length === 1) {
            setSelectedOrgId(orgs[0].id);
          }
        } else {
          setError('User information not found. Please login again.');
          setTimeout(() => router.push('/login'), 2000);
        }
      } catch (err) {
        console.error('Failed to load organizations:', err);
        setError('Failed to load organizations. Please try again.');
      } finally {
        setIsLoading(false);
      }
    };

    loadOrganizations();
  }, [user, organization, router]);

  const handleSelectOrganization = async () => {
    if (!selectedOrgId) {
      setError('Please select an organization');
      return;
    }

    setIsSelecting(true);
    setError('');

    try {
      const selectedOrg = availableOrgs.find(org => org.id === selectedOrgId);
      if (!selectedOrg) {
        throw new Error('Selected organization not found');
      }

      console.log('🏢 Organization selected:', selectedOrg.name);

      // Use the selectOrganization method from AuthContext
      await selectOrganization(selectedOrg);

      // Redirect to dashboard
      router.push('/dashboard');
    } catch (err) {
      console.error('Failed to select organization:', err);
      setError(err instanceof Error ? err.message : 'Failed to select organization');
      setIsSelecting(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-600 to-blue-800 flex items-center justify-center p-4">
        <div className="bg-white rounded-lg shadow-lg p-8">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
            <p className="text-gray-600">Loading organizations...</p>
          </div>
        </div>
      </div>
    );
  }

  if (availableOrgs.length === 0) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-600 to-blue-800 flex items-center justify-center p-4">
        <div className="w-full max-w-md bg-white rounded-lg shadow-lg p-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">No Organizations Found</h2>
          <p className="text-gray-600 mb-6">
            You don't have access to any organizations yet. Please create one to get started.
          </p>
          <button
            onClick={() => router.push('/dashboard')}
            className="w-full bg-blue-600 text-white py-2 rounded-lg font-medium hover:bg-blue-700 transition"
          >
            Go to Dashboard
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-600 to-blue-800 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-lg shadow-lg p-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2 text-center">Select Organization</h1>
        <p className="text-gray-600 mb-6 text-center">
          You have access to {availableOrgs.length} organization{availableOrgs.length > 1 ? 's' : ''}. Please select one to continue.
        </p>

        {error && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
            {error}
          </div>
        )}

        <div className="space-y-3 mb-6">
          {availableOrgs.map((org) => (
            <div
              key={org.id}
              onClick={() => setSelectedOrgId(org.id)}
              className={`p-4 border-2 rounded-lg cursor-pointer transition ${
                selectedOrgId === org.id
                  ? 'border-blue-600 bg-blue-50'
                  : 'border-gray-300 hover:border-blue-400 bg-white'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <h3 className="font-semibold text-gray-900">{org.name}</h3>
                  <p className="text-sm text-gray-500">ID: {org.id}</p>
                </div>
                <div className={`w-5 h-5 rounded-full border-2 flex items-center justify-center ${
                  selectedOrgId === org.id
                    ? 'border-blue-600 bg-blue-600'
                    : 'border-gray-300'
                }`}>
                  {selectedOrgId === org.id && (
                    <svg className="w-3 h-3 text-white" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="space-y-3">
          <button
            onClick={handleSelectOrganization}
            disabled={!selectedOrgId || isSelecting}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-medium hover:bg-blue-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isSelecting ? 'Loading...' : 'Continue'}
          </button>

          <p className="text-sm text-gray-500 text-center">
            Note: You can change organization by logging out and logging in again.
          </p>
        </div>
      </div>
    </div>
  );
}
