// Organization Types
export interface Organization {
  id: number;
  name: string;
  creation_date: string;
}

// Project Types
export interface Project {
  id: number;
  name: string;
  description?: string | null;
  organization_id: number;
  creation_date: string;
  start_date?: string | null;
  end_date?: string | null;
  is_active?: boolean;
  created_at?: string; // Keep for backward compatibility
  updated_at?: string;
}

export interface ProjectWithUsers extends Project {
  users?: User[];
  user_count?: number;
}

// User Types
export interface User {
  id: number;
  email: string;
  first_name?: string;
  last_name?: string;
  organization_id: number | null; // Can be null after registration
  creation_date?: string;
  last_login?: string | null;
}

export interface UserWithOrg extends User {
  organization: Organization | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserWithOrg;
  organizations?: Organization[]; // Backend returns array of orgs
  organization?: Organization | null; // Keep for backward compatibility
}

// Authentication Request/Response Types
export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  username?: string;
  first_name?: string;
  last_name?: string;
  name?: string;
}

export interface CreateOrganizationRequest {
  name: string;
}

export interface CreateOrganizationResponse {
  id: number;
  name: string;
  creation_date: string;
}

// Document Types
export interface Document {
  doc_id: number;
  project_id: number;
  name: string;
  doc_path: string;
  upload_date: string;
}

export interface DocumentUploadResponse {
  doc_id: number;
  project_id: number;
  name: string;
  doc_path: string;
  message?: string;
}

// Chat Types
export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp?: string;
}

export interface ChatRequest {
  query: string;
}

export interface ChatResponse {
  response: string;
  sources?: string[];
}

// Error Types
export interface ApiError {
  detail: string;
  status?: number;
}

// Auth Context Types
export interface AuthContextType {
  user: UserWithOrg | null;
  organization: Organization | null;
  currentProject: Project | null;
  projects: Project[];
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, firstName?: string, lastName?: string, username?: string) => Promise<void>;
  logout: () => void;
  updateUser: (user: UserWithOrg) => void;
  setCurrentProject: (project: Project | null) => void;
  createOrganization: (name: string) => Promise<Organization>;
  loadProjects: () => Promise<void>;
  selectOrganization: (org: Organization) => Promise<void>;
}
