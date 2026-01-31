import { API_ENDPOINTS, TIMEOUTS } from './constants';
import { 
  AuthResponse, 
  Document, 
  DocumentUploadResponse, 
  ChatResponse,
  LoginRequest,
  RegisterRequest,
  ChatRequest,
  ApiError,
  Project,
  ProjectWithUsers,
  CreateOrganizationRequest,
  CreateOrganizationResponse,
  Organization
} from './types';

class ApiClient {
  private baseURL: string;

  constructor(baseURL: string) {
    this.baseURL = baseURL;
  }

  private async getToken(): Promise<string | null> {
    // Get token from localStorage or cookies
    if (typeof window !== 'undefined') {
      // Try localStorage first - most reliable
      let token = localStorage.getItem('auth_token');
      if (token) {
        console.log('🔑 Token retrieved from localStorage');
        return token;
      }
      
      // Fallback to cookie parsing if localStorage is empty
      const cookieValue = document.cookie
        .split('; ')
        .find(row => row.startsWith('auth_token='))
        ?.split('=')[1];
      
      if (cookieValue) {
        console.log('🔑 Token retrieved from cookie, restoring to localStorage');
        // Restore to localStorage for future use
        localStorage.setItem('auth_token', cookieValue);
        return cookieValue;
      }
      
      console.log('⚠️ No token found in localStorage or cookies');
    }
    return null;
  }

  private async makeRequest<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const token = await this.getToken();
    
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };
    
    if (options.headers instanceof Headers) {
      options.headers.forEach((value, key) => {
        headers[key] = value;
      });
    } else if (options.headers) {
      Object.assign(headers, options.headers);
    }

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
      console.log('🔑 Token found for request to:', endpoint.split('?')[0]);
    } else {
      console.warn('⚠️  No token found for request to:', endpoint);
      console.log('localStorage auth_token:', localStorage.getItem('auth_token') ? 'EXISTS' : 'MISSING');
    }

    try {
      const response = await fetch(endpoint, {
        ...options,
        headers,
        signal: AbortSignal.timeout(TIMEOUTS.FETCH),
      });

      if (!response.ok) {
        const error: ApiError = await response.json().catch(() => ({
          detail: `HTTP ${response.status}`,
          status: response.status,
        }));
        console.error('API Error:', error);
        
        // Handle 401 Unauthorized - token issue
        if (response.status === 401) {
          console.error('❌ 401 Unauthorized - Token may be invalid or expired');
          console.log('Token in localStorage:', localStorage.getItem('auth_token') ? 'EXISTS' : 'MISSING');
          console.log('Token in cookie:', document.cookie.includes('auth_token') ? 'EXISTS' : 'MISSING');
          const errorMsg = typeof error.detail === 'string'
            ? error.detail
            : 'Unauthorized: Please log in again';
          throw new Error(errorMsg);
        }
        
        // Provide more helpful error messages for common status codes
        if (response.status === 422) {
          const errorMsg = typeof error.detail === 'string' 
            ? error.detail 
            : 'Validation error: Please check your input fields';
          throw new Error(errorMsg);
        }
        
        throw new Error(error.detail || `HTTP ${response.status}`);
      }

      if (response.status === 204) {
        return null as unknown as T;
      }

      return await response.json();
    } catch (error) {
      if (error instanceof Error) {
        // Handle timeout errors
        if (error.name === 'TimeoutError' || error.message.includes('timeout')) {
          throw new Error(`Request timed out after ${TIMEOUTS.FETCH / 1000} seconds. Please try again.`);
        }
        // Handle abort errors
        if (error.name === 'AbortError') {
          throw new Error('Request was cancelled. Please try again.');
        }
        // Handle network errors
        if (error instanceof TypeError && error.message.includes('fetch')) {
          throw new Error('Network error: Unable to connect to backend');
        }
      }
      throw error;
    }
  }

  private async streamRequest(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ReadableStreamDefaultReader<Uint8Array>> {
    const token = await this.getToken();
    
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };
    
    if (options.headers instanceof Headers) {
      options.headers.forEach((value, key) => {
        headers[key] = value;
      });
    } else if (options.headers) {
      Object.assign(headers, options.headers);
    }

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    } else {
      console.warn('No token found for stream request to:', endpoint);
    }

    const response = await fetch(endpoint, {
      ...options,
      headers,
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    if (!response.body) {
      throw new Error('Response body is empty');
    }

    return response.body.getReader();
  }

  // Auth endpoints
  async register(data: RegisterRequest): Promise<AuthResponse> {
    // Try with all possible field variations to match backend expectations
    const payload: any = {
      email: data.email,
      password: data.password,
    };
    
    // Add first_name and last_name if provided
    if (data.first_name) {
      payload.first_name = data.first_name;
    }
    if (data.last_name) {
      payload.last_name = data.last_name;
    }
    
    // Add username/name if provided
    if (data.username) {
      payload.username = data.username;
    }
    if (data.name) {
      payload.name = data.name;
    }
    
    // If no username provided, use email as username (common pattern)
    if (!data.username && !data.name) {
      payload.username = data.email.split('@')[0]; // Use email prefix as username
    }
    
    // If name field is needed and not provided, combine first_name and last_name
    if (!data.name && data.first_name && data.last_name) {
      payload.name = `${data.first_name} ${data.last_name}`;
    }
    
    console.log('Sending registration request with payload:', { ...payload, password: '***' });
    
    return this.makeRequest<AuthResponse>(API_ENDPOINTS.REGISTER, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async login(data: LoginRequest): Promise<AuthResponse> {
    const formData = new FormData();
    formData.append('username', data.email); // OAuth2 uses 'username' field
    formData.append('password', data.password);

    const token = await this.getToken();
    const headers: Record<string, string> = {};

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    console.log('Sending login request for:', data.email);
    const response = await fetch(API_ENDPOINTS.TOKEN, {
      method: 'POST',
      headers,
      body: formData,
      signal: AbortSignal.timeout(TIMEOUTS.FETCH),
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({
        detail: `HTTP ${response.status}`,
      }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    const loginResponse = await response.json();
    console.log('Backend login response:', loginResponse);
    
    // Try to extract user info from JWT token or fetch from endpoint
    if (!loginResponse.user || !loginResponse.organization) {
      console.log('User/org missing from login response, attempting to fetch...');
      try {
        // Try the /auth/me endpoint
        const meResponse = await fetch(API_ENDPOINTS.ME, {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${loginResponse.access_token}`,
            'Content-Type': 'application/json',
          },
          signal: AbortSignal.timeout(TIMEOUTS.FETCH),
        });

        if (meResponse.ok) {
          const userData = await meResponse.json();
          console.log('Got data from /auth/me:', userData);
          loginResponse.user = userData.user || userData;
          loginResponse.organization = userData.organization;
        } else {
          console.warn('/auth/me returned status:', meResponse.status);
          const errorText = await meResponse.text();
          console.log('Error response:', errorText);
        }
      } catch (err) {
        console.error('Failed to fetch from /auth/me:', err);
      }
    }
    
    // Last resort: create minimal user from email only if no user data at all
    if (!loginResponse.user) {
      console.warn('No user data in response, using email:', data.email);
      loginResponse.user = {
        id: 0,
        email: data.email,
        organization_id: null,
        creation_date: new Date().toISOString(),
        organization: null,
      };
    }

    // Organization can be null - user needs to create one
    // DO NOT create placeholder organization data
    if (!loginResponse.organization) {
      console.log('No organization found for user - user needs to create one');
      loginResponse.organization = null;
    }

    return loginResponse;
  }

  // Organization endpoints
  async createOrganization(data: CreateOrganizationRequest): Promise<CreateOrganizationResponse> {
    return this.makeRequest<CreateOrganizationResponse>(API_ENDPOINTS.CREATE_ORGANIZATION, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getOrganizations(): Promise<Organization[]> {
    return this.makeRequest<Organization[]>(API_ENDPOINTS.ORGANIZATIONS);
  }

  async getUserOrganizations(userId: number): Promise<Organization[]> {
    return this.makeRequest<Organization[]>(API_ENDPOINTS.USER_ORGANIZATIONS(userId));
  }

  // Project endpoints
  async createProject(name: string, organizationId: number, description?: string): Promise<Project> {
    return this.makeRequest<Project>(API_ENDPOINTS.PROJECTS, {
      method: 'POST',
      body: JSON.stringify({ name, organization_id: organizationId, description }),
    });
  }

  async getProjects(): Promise<Project[]> {
    return this.makeRequest<Project[]>(API_ENDPOINTS.PROJECTS);
  }

  async getMyProjects(): Promise<Project[]> {
    return this.makeRequest<Project[]>(API_ENDPOINTS.MY_PROJECTS);
  }

  async getProjectDetails(projectId: number): Promise<ProjectWithUsers> {
    const result = await this.makeRequest<any>(API_ENDPOINTS.PROJECT_DETAILS(projectId));
    
    // Backend returns { project: {...}, users: [...] }
    // We need to flatten it to match ProjectWithUsers interface
    if (result && result.project) {
      return {
        ...result.project,
        users: result.users || [],
        user_count: result.users?.length || 0,
      };
    }
    
    // Fallback if already flat
    return result;
  }

  async updateProject(projectId: number, name: string, organizationId?: number, description?: string): Promise<Project> {
    const payload: any = { name, description };
    if (organizationId) {
      payload.organization_id = organizationId;
    }
    return this.makeRequest<Project>(API_ENDPOINTS.UPDATE_PROJECT(projectId), {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  }

  async deleteProject(projectId: number): Promise<void> {
    return this.makeRequest<void>(API_ENDPOINTS.DELETE_PROJECT(projectId), {
      method: 'DELETE',
    });
  }

  async assignUserToProject(projectId: number, userId: number): Promise<void> {
    return this.makeRequest<void>(API_ENDPOINTS.ASSIGN_USER_TO_PROJECT(projectId), {
      method: 'POST',
      body: JSON.stringify({ user_id: userId }),
    });
  }

  async removeUserFromProject(projectId: number, userId: number): Promise<void> {
    return this.makeRequest<void>(API_ENDPOINTS.REMOVE_USER_FROM_PROJECT(projectId, userId), {
      method: 'DELETE',
    });
  }

  async uploadDocument(file: File, orgId: number, projectId: number): Promise<DocumentUploadResponse> {
    console.log('=== UPLOAD DOCUMENT START ===');
    console.log('📤 File:', file.name, 'Size:', file.size, 'Type:', file.type);
    console.log('Organization ID:', orgId, 'Project ID:', projectId);
    console.log('Using UPLOAD timeout:', TIMEOUTS.UPLOAD, 'ms (5 minutes)');
    
    const formData = new FormData();
    formData.append('file', file);
    formData.append('organization_id', orgId.toString());

    console.log('FormData prepared');

    const token = await this.getToken();
    console.log('Token retrieved:', token ? 'Yes' : 'No');
    
    if (!token) {
      throw new Error('Not authenticated');
    }

    const uploadUrl = API_ENDPOINTS.UPLOAD(projectId);
    console.log('Upload URL:', uploadUrl);
    
    const startTime = Date.now();
    console.log('⏳ Sending upload request...');

    try {
      const response = await fetch(uploadUrl, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
        },
        body: formData,
        signal: AbortSignal.timeout(TIMEOUTS.UPLOAD),
      });

      const fetchTime = Date.now() - startTime;
      console.log(`✅ Upload fetch completed in ${fetchTime}ms. Status: ${response.status}`);
      console.log('Response headers:', {
        'content-type': response.headers.get('content-type'),
        'content-length': response.headers.get('content-length'),
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.error('❌ Upload failed with status:', response.status, 'body:', errorText);
        try {
          const error = JSON.parse(errorText);
          throw new Error(error.detail || `HTTP ${response.status}`);
        } catch {
          throw new Error(errorText || `HTTP ${response.status}`);
        }
      }

      console.log('⏳ Parsing response JSON...');
      const result = await response.json();
      const totalTime = Date.now() - startTime;
      console.log(`✅ Upload successful in ${totalTime}ms:`, result);
      console.log('=== UPLOAD DOCUMENT END ===');
      return result;
    } catch (err) {
      const totalTime = Date.now() - startTime;
      console.error(`❌ Upload error after ${totalTime}ms:`, err);
      if (err instanceof Error) {
        if (err.name === 'TimeoutError' || err.message.includes('timeout')) {
          console.error('⏱️ Upload timed out after', TIMEOUTS.UPLOAD, 'ms');
          throw new Error(`Upload timed out after ${TIMEOUTS.UPLOAD / 1000} seconds. Try uploading a smaller file or check your connection.`);
        }
        if (err.name === 'AbortError') {
          console.error('🛑 Upload was aborted');
          throw new Error('Upload was cancelled. Please try again.');
        }
      }
      console.log('=== UPLOAD DOCUMENT ERROR ===');
      throw err;
    }
  }

  async getDocuments(projectId: number): Promise<Document[]> {
    console.log('📄 Calling GET /projects/' + projectId + '/documents');
    const result = await this.makeRequest<any>(API_ENDPOINTS.DOCUMENTS(projectId));
    console.log('📄 GET /documents response:', result);
    
    // Backend returns { organization_id, documents: [...], total }
    if (result && typeof result === 'object' && 'documents' in result) {
      console.log('📄 Extracting documents array from response');
      const docs = result.documents;
      console.log('📄 Found', docs.length, 'documents');
      console.log('📄 First document:', docs[0]);
      return docs;
    }
    
    // Fallback if it's already an array
    if (Array.isArray(result)) {
      console.log('📄 Response is already an array with', result.length, 'documents');
      if (result.length > 0) {
        console.log('📄 First document:', result[0]);
      }
      return result;
    }
    
    console.warn('📄 Unexpected response format, returning empty array');
    return [];
  }

  async deleteDocument(id: number, projectId: number): Promise<void> {
    console.log('🗑️ API deleteDocument called with id:', id, 'projectId:', projectId);
    const url = API_ENDPOINTS.DELETE_DOCUMENT(id, projectId);
    console.log('🗑️ DELETE URL:', url);
    return this.makeRequest<void>(url, {
      method: 'DELETE',
    });
  }

  // Playground endpoints
  async *streamPlayground(query: string): AsyncGenerator<string> {
    const response = await fetch(API_ENDPOINTS.PLAYGROUND, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${await this.getToken()}`,
      },
      body: JSON.stringify({ query }),
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    if (!response.body) {
      throw new Error('No response body');
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        // Parse SSE format: "data: message\n\n"
        const lines = chunk.split('\n');
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            yield data;
          }
        }
      }
    } finally {
      reader.releaseLock();
    }
  }

  async playground(query: string, projectId: number): Promise<ChatResponse> {
    const token = await this.getToken();
    const params = new URLSearchParams({
      query: query,
      project_id: projectId.toString(),
      top_k: '5',
    });
    
    const url = `${API_ENDPOINTS.PLAYGROUND}?${params.toString()}`;
    console.log('🚀 Playground request starting...');
    console.log('Query:', query);
    console.log('Project ID:', projectId);
    console.log('URL:', url);
    console.log('Using CHAT_STREAM timeout:', TIMEOUTS.CHAT_STREAM, 'ms (2 minutes)');
    
    const startTime = Date.now();
    
    try {
      console.log('⏳ Sending fetch request...');
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        signal: AbortSignal.timeout(TIMEOUTS.CHAT_STREAM),
      });

      const fetchTime = Date.now() - startTime;
      console.log(`✅ Fetch completed in ${fetchTime}ms`);

      if (!response.ok) {
        const errorText = await response.text();
        console.error('❌ Playground error:', response.status, errorText);
        throw new Error(errorText || `HTTP ${response.status}`);
      }

      console.log('⏳ Reading response text...');
      const text = await response.text();
      const totalTime = Date.now() - startTime;
      console.log(`✅ Response received in ${totalTime}ms, length: ${text.length} chars`);
      console.log('Response preview:', text.substring(0, 200));
      
      return {
        response: text,
        sources: [],
      };
    } catch (error) {
      const totalTime = Date.now() - startTime;
      console.error(`❌ Playground request failed after ${totalTime}ms`);
      if (error instanceof Error) {
        if (error.name === 'TimeoutError' || error.message.includes('timeout')) {
          console.error('⏱️ Request timed out after', TIMEOUTS.CHAT_STREAM, 'ms');
          throw new Error(`Request timed out after ${TIMEOUTS.CHAT_STREAM / 1000} seconds. The server might be processing a complex query.`);
        }
        if (error.name === 'AbortError') {
          console.error('🛑 Request was aborted');
          throw new Error('Request was cancelled. Please try again.');
        }
        console.error('Error details:', error.message);
      }
      throw error;
    }
  }
}

// Export singleton instance
export const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
);
