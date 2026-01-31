export const APP_VERSION = '1.0.0';

export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const API_ENDPOINTS = {
  // Auth endpoints
  REGISTER: `${API_URL}/auth/register`,
  TOKEN: `${API_URL}/auth/token`,
  ME: `${API_URL}/users/me`,
  
  // Organization endpoints
  ORGANIZATIONS: `${API_URL}/organizations`,
  USER_ORGANIZATIONS: (userId: number) => `${API_URL}/organizations/${userId}`,
  CREATE_ORGANIZATION: `${API_URL}/organizations`,
  
  // Project endpoints
  PROJECTS: `${API_URL}/projects`,
  MY_PROJECTS: `${API_URL}/projects/my-projects`,
  PROJECT_DETAILS: (id: number) => `${API_URL}/projects/${id}`,
  UPDATE_PROJECT: (id: number) => `${API_URL}/projects/${id}`,
  DELETE_PROJECT: (id: number) => `${API_URL}/projects/${id}`,
  ASSIGN_USER_TO_PROJECT: (projectId: number) => `${API_URL}/projects/${projectId}/users`,
  REMOVE_USER_FROM_PROJECT: (projectId: number, userId: number) => 
    `${API_URL}/projects/${projectId}/users/${userId}`,
  
  // Document endpoints
  UPLOAD: (projectId: number) =>`${API_URL}/projects/${projectId}/documents`,
  DOCUMENTS: (projectId: number) => `${API_URL}/projects/${projectId}/documents`,
  DELETE_DOCUMENT: (id: number, projectId: number) => `${API_URL}/projects/${projectId}/documents/${id}`,
  
  // Playground endpoint
  PLAYGROUND: `${API_URL}/chat`,
};

export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  SELECT_ORGANIZATION: '/select-organization',
  DASHBOARD: '/dashboard',
  DOCUMENTS: '/documents',
  PLAYGROUND: '/playground',
  ORGANIZATION: '/organization',
  SETTINGS: '/settings',
  ADMIN: '/admin',
  UNAUTHORIZED: '/unauthorized',
  NOT_FOUND: '/not-found',
};

export const CACHE_KEYS = {
  USER: 'user',
  ORGANIZATION: 'organization',
  DOCUMENTS: 'documents',
  AUTH_TOKEN: 'auth_token',
};

export const TIMEOUTS = {
  FETCH: 60000, // 60 seconds (increased for slower requests)
  CHAT_STREAM: 300000, // 2 minutes
  UPLOAD: 300000, // 5 minutes (for large file uploads)
};
