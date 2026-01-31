'use client';

import React, { createContext, useCallback, useEffect, useState } from 'react';
import { AuthContextType, UserWithOrg, Organization, Project } from '@/lib/types';
import { apiClient } from '@/lib/api';
import { setToken, getToken, clearToken } from '@/lib/auth';

export const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserWithOrg | null>(null);
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [currentProject, setCurrentProjectState] = useState<Project | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [token, setTokenState] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isMounted, setIsMounted] = useState(false);
  const [isInitialized, setIsInitialized] = useState(false);

  // Initialize from localStorage on mount (client-side only)
  useEffect(() => {
    try {
      const storedToken = getToken();
      if (storedToken) {
        console.log('=== AUTH RESTORE START ===');
        console.log('Token found in storage, restoring session');
        setTokenState(storedToken);
        
        // Ensure token is also in cookie for middleware
        const expiresDate = new Date();
        expiresDate.setDate(expiresDate.getDate() + 7);
        const isProduction = window.location.protocol === 'https:';
        const secureSetting = isProduction ? '; Secure' : '';
        document.cookie = `auth_token=${storedToken}; path=/; expires=${expiresDate.toUTCString()}; SameSite=Lax${secureSetting}`;
        console.log('Token synced to cookie (secure:', isProduction + ')');
        
        const storedUser = localStorage.getItem('user');
        const storedOrg = localStorage.getItem('organization');
        const storedProject = localStorage.getItem('currentProject');
        const storedProjects = localStorage.getItem('projects');
        
        console.log('Restored from storage - User:', storedUser ? 'Yes' : 'No', 'Org:', storedOrg ? 'Yes' : 'No');
        
        if (storedUser) {
          const parsedUser = JSON.parse(storedUser);
          console.log('Parsed user:', parsedUser?.email);
          setUser(parsedUser);
        }
        if (storedOrg) {
          const parsedOrg = JSON.parse(storedOrg);
          // Validate that parsed org has required fields
          if (parsedOrg && parsedOrg.id && parsedOrg.name) {
            console.log('Parsed organization:', parsedOrg?.name);
            setOrganization(parsedOrg);
          } else {
            console.log('⚠️  Invalid organization data in storage, removing');
            localStorage.removeItem('organization');
            localStorage.removeItem('projects');
            localStorage.removeItem('currentProject');
          }
        }
        if (storedProject) {
          const parsedProject = JSON.parse(storedProject);
          console.log('Parsed current project:', parsedProject?.name);
          setCurrentProjectState(parsedProject);
        }
        if (storedProjects) {
          const parsedProjects = JSON.parse(storedProjects);
          console.log('Parsed projects:', parsedProjects?.length);
          setProjects(parsedProjects);
        }
        console.log('=== AUTH RESTORE COMPLETE ===');
      } else {
        console.log('No token found in storage - user not authenticated');
      }
    } catch (error) {
      console.error('Failed to restore session:', error);
      clearToken();
    } finally {
      setIsLoading(false);
      setIsMounted(true);
      setIsInitialized(true);
    }
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    setIsLoading(true);
    try {
      console.log('🔐 === LOGIN START ===');
      const response = await apiClient.login({ email, password });
      
      console.log('📝 Login response keys:', Object.keys(response));
      console.log('Token present:', !!response.access_token);
      console.log('User present:', !!response.user);
      console.log('Organization present:', !!response.organization);
      
      // Save token FIRST
      setToken(response.access_token);
      setTokenState(response.access_token);
      localStorage.setItem('auth_token', response.access_token);
      console.log('✅ Token stored');
      
      // If we have user data, save it
      if (response.user) {
        console.log('✅ User data found:', response.user.email);
        setUser(response.user);
        localStorage.setItem('user', JSON.stringify(response.user));
      } else {
        console.error('❌ No user data in response - this should not happen');
        throw new Error('Login failed: No user data returned');
      }
      
      // Handle organizations array from backend
      const organizations = response.organizations || (response.organization ? [response.organization] : []);
      console.log('📋 Organizations found:', organizations.length);
      
      if (organizations.length === 1) {
        // Single organization - auto-select it
        const singleOrg = organizations[0];
        console.log('✅ Single organization found, auto-selecting:', singleOrg.name);
        setOrganization(singleOrg);
        localStorage.setItem('organization', JSON.stringify(singleOrg));
        localStorage.removeItem('available_organizations');
        
        // Load projects if organization exists
        try {
          const projectsData = await apiClient.getMyProjects();
          console.log('✅ Projects loaded:', projectsData.length);
          setProjects(projectsData);
          localStorage.setItem('projects', JSON.stringify(projectsData));
          
          // Set first project as current if available
          if (projectsData.length > 0) {
            const storedProject = localStorage.getItem('currentProject');
            let projectToSet = projectsData[0];
            
            if (storedProject) {
              const parsed = JSON.parse(storedProject);
              const found = projectsData.find(p => p.id === parsed.id);
              if (found) projectToSet = found;
            }
            
            setCurrentProjectState(projectToSet);
            localStorage.setItem('currentProject', JSON.stringify(projectToSet));
          }
        } catch (err) {
          console.log('Failed to load projects:', err);
        }
      } else if (organizations.length > 1) {
        // Multiple organizations - store them for selection
        console.log('✅ Multiple organizations found:', organizations.length);
        localStorage.setItem('available_organizations', JSON.stringify(organizations));
        setOrganization(null);
        setProjects([]);
        setCurrentProjectState(null);
        // Note: Caller should redirect to /select-organization
      } else if (response.user && response.user.organization_id) {
        // User has organization_id but no organization object - fetch it
        console.log('⚠️  User has organization_id but no organization object, fetching...');
        try {
          const orgs = await apiClient.getUserOrganizations(response.user.id);
          const userOrg = orgs.find(org => org.id === response.user.organization_id);
          if (userOrg) {
            console.log('✅ Fetched organization:', userOrg.name);
            setOrganization(userOrg);
            localStorage.setItem('organization', JSON.stringify(userOrg));
            
            // Load projects
            const projectsData = await apiClient.getMyProjects();
            setProjects(projectsData);
            localStorage.setItem('projects', JSON.stringify(projectsData));
            
            if (projectsData.length > 0) {
              setCurrentProjectState(projectsData[0]);
              localStorage.setItem('currentProject', JSON.stringify(projectsData[0]));
            }
          } else {
            console.log('⚠️  Organization not found in user organizations');
            setOrganization(null);
          }
        } catch (err) {
          console.error('Failed to fetch user organizations:', err);
          setOrganization(null);
        }
      } else if (response.user && response.user.id) {
        // User has no organization_id - check if they have any organizations
        console.log('⚠️  No organization_id, fetching user organizations...');
        try {
          const orgs = await apiClient.getUserOrganizations(response.user.id);
          console.log('Found', orgs.length, 'organizations for user');
          
          if (orgs.length === 0) {
            console.log('⚠️  No organizations found - user needs to create one');
            setOrganization(null);
            setProjects([]);
            setCurrentProjectState(null);
          } else {
            // User has organizations - store them for selection
            localStorage.setItem('available_organizations', JSON.stringify(orgs));
            console.log('✅ Stored', orgs.length, 'organizations for selection');
          }
        } catch (err) {
          console.error('Failed to fetch user organizations:', err);
          setOrganization(null);
        }
      } else {
        console.log('⚠️  No organization - user needs to create one');
        // User has no organization yet
        setOrganization(null);
        setProjects([]);
        setCurrentProjectState(null);
        localStorage.removeItem('organization');
        localStorage.removeItem('projects');
        localStorage.removeItem('currentProject');
      }
      
      console.log('🔐 === LOGIN COMPLETE ===');
      console.log('localStorage keys:', Object.keys(localStorage));
      
    } catch (err) {
      console.error('❌ Login error:', err);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const register = useCallback(
    async (email: string, password: string, firstName?: string, lastName?: string, username?: string) => {
      setIsLoading(true);
      try {
        console.log('📝 === REGISTER START ===');
        const response = await apiClient.register({
          email,
          password,
          first_name: firstName,
          last_name: lastName,
          username,
        });
        
        console.log('📝 Register response keys:', Object.keys(response));
        console.log('Token present:', !!response.access_token);
        console.log('User present:', !!response.user);
        console.log('Organization present:', !!response.organization);
        
        // Save token FIRST - both localStorage and cookie
        setToken(response.access_token);
        setTokenState(response.access_token);
        localStorage.setItem('auth_token', response.access_token);
        console.log('✅ Token stored in localStorage and cookie');
        
        // Save user data
        setUser(response.user);
        localStorage.setItem('user', JSON.stringify(response.user));
        console.log('✅ User data stored:', response.user?.email);
        
        // Organization may be null after registration
        if (response.organization) {
          console.log('✅ Organization data found:', response.organization.id);
          setOrganization(response.organization);
          localStorage.setItem('organization', JSON.stringify(response.organization));
        } else {
          console.log('⚠️  No organization - user needs to create one');
          setOrganization(null);
          setProjects([]);
          setCurrentProjectState(null);
          localStorage.removeItem('organization');
          localStorage.removeItem('projects');
          localStorage.removeItem('currentProject');
        }
        
        console.log('📝 === REGISTER COMPLETE ===');
        console.log('localStorage keys:', Object.keys(localStorage));
        
      } catch (err) {
        console.error('❌ Registration error:', err);
        throw err;
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  const createOrganization = useCallback(async (name: string) => {
    setIsLoading(true);
    try {
      console.log('🏢 === CREATE ORGANIZATION START ===');
      console.log('Organization name:', name);
      console.log('Token in localStorage:', !!localStorage.getItem('auth_token'));
      console.log('Token in state:', !!token);
      
      const newOrg = await apiClient.createOrganization({ name });
      console.log('✅ Organization created:', newOrg.id, newOrg.name);
      
      setOrganization(newOrg);
      localStorage.setItem('organization', JSON.stringify(newOrg));
      
      // Update user with new organization_id
      if (user) {
        const updatedUser = { ...user, organization_id: newOrg.id };
        setUser(updatedUser);
        localStorage.setItem('user', JSON.stringify(updatedUser));
        console.log('✅ User updated with organization_id:', newOrg.id);
      }
      
      console.log('🏢 === CREATE ORGANIZATION COMPLETE ===');
      return newOrg;
    } catch (err) {
      console.error('❌ Create organization error:', err);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, [user, token]);

  const loadProjects = useCallback(async () => {
    if (!organization) return;
    
    try {
      const projectsData = await apiClient.getMyProjects();
      setProjects(projectsData);
      localStorage.setItem('projects', JSON.stringify(projectsData));
      
      // If current project is not in the list, clear it
      if (currentProject && !projectsData.find(p => p.id === currentProject.id)) {
        setCurrentProjectState(null);
        localStorage.removeItem('currentProject');
      }
    } catch (err) {
      console.error('Failed to load projects:', err);
    }
  }, [organization, currentProject]);

  const setCurrentProject = useCallback((project: Project | null) => {
    setCurrentProjectState(project);
    if (project) {
      localStorage.setItem('currentProject', JSON.stringify(project));
    } else {
      localStorage.removeItem('currentProject');
    }
  }, []);

  const selectOrganization = useCallback(async (org: Organization) => {
    console.log('🏛️ === SELECT ORGANIZATION START ===');
    console.log('Selected organization:', org.name, 'ID:', org.id);
    
    setOrganization(org);
    localStorage.setItem('organization', JSON.stringify(org));
    
    // Update user with selected organization_id
    if (user) {
      const updatedUser = { ...user, organization_id: org.id };
      setUser(updatedUser);
      localStorage.setItem('user', JSON.stringify(updatedUser));
    }
    
    // Clear available organizations list
    localStorage.removeItem('available_organizations');
    
    // Load projects for this organization
    try {
      const projectsData = await apiClient.getMyProjects();
      console.log('✅ Projects loaded:', projectsData.length);
      setProjects(projectsData);
      localStorage.setItem('projects', JSON.stringify(projectsData));
      
      // Set first project as current if available
      if (projectsData.length > 0) {
        setCurrentProjectState(projectsData[0]);
        localStorage.setItem('currentProject', JSON.stringify(projectsData[0]));
      }
    } catch (err) {
      console.error('Failed to load projects:', err);
    }
    
    console.log('🏛️ === SELECT ORGANIZATION COMPLETE ===');
  }, [user]);

  const logout = useCallback(() => {
    console.log('🚪 === LOGOUT START ===');
    clearToken();
    setUser(null);
    setOrganization(null);
    setTokenState(null);
    setProjects([]);
    setCurrentProjectState(null);
    console.log('🚪 === LOGOUT COMPLETE ===');
  }, []);

  const updateUser = useCallback((newUser: UserWithOrg) => {
    setUser(newUser);
    localStorage.setItem('user', JSON.stringify(newUser));
  }, []);

  const value: AuthContextType = {
    user,
    organization,
    currentProject,
    projects,
    token,
    isLoading,
    isAuthenticated: !!token,
    login,
    register,
    logout,
    updateUser,
    setCurrentProject,
    createOrganization,
    loadProjects,
    selectOrganization,
  };

  // Show loading while initializing from storage
  if (!isInitialized) {
    return (
      <AuthContext.Provider value={value}>
        <div className="flex items-center justify-center min-h-screen">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </AuthContext.Provider>
    );
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
