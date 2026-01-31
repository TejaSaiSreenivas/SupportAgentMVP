// Authentication utilities
export const setToken = (token: string) => {
  if (typeof window !== 'undefined') {
    // Save to localStorage
    localStorage.setItem('auth_token', token);
    
    // Also set cookie for middleware to access - NO encoding, JWT tokens have special chars
    const expiresDate = new Date();
    expiresDate.setDate(expiresDate.getDate() + 7);
    
    // Don't use Secure flag in development (localhost uses HTTP)
    const isProduction = window.location.protocol === 'https:';
    const secureSetting = isProduction ? '; Secure' : '';
    
    // Don't encode the token - it's already a valid string
    document.cookie = `auth_token=${token}; path=/; expires=${expiresDate.toUTCString()}; SameSite=Lax${secureSetting}`;
    
    console.log('🔐 Token set - localStorage and cookie', 'expires:', expiresDate.toUTCString(), 'secure:', isProduction);
  }
};

export const getToken = (): string | null => {
  if (typeof window !== 'undefined') {
    // Try localStorage first (most reliable)
    let token = localStorage.getItem('auth_token');
    if (token) {
      console.log('Token found in localStorage');
      return token;
    }
    
    // Fallback to cookie if localStorage is empty
    const cookieValue = document.cookie
      .split('; ')
      .find(row => row.startsWith('auth_token='))
      ?.split('=')[1];
    
    if (cookieValue) {
      console.log('Token found in cookie, restoring to localStorage');
      localStorage.setItem('auth_token', cookieValue);
      return cookieValue;
    }
    
    console.log('No token found');
    return null;
  }
  return null;
};

export const clearToken = () => {
  if (typeof window !== 'undefined') {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('user');
    localStorage.removeItem('organization');
    localStorage.removeItem('available_organizations');
    localStorage.removeItem('projects');
    localStorage.removeItem('currentProject');
    // Clear cookie - set to past date
    document.cookie = 'auth_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 UTC; SameSite=Lax';
    console.log('Token cleared');
  }
};

export const isAuthenticated = (): boolean => {
  return getToken() !== null;
};

export const decodeToken = (token: string): any => {
  try {
    const base64Url = token.split('.')[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(
      atob(base64)
        .split('')
        .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
        .join('')
    );
    return JSON.parse(jsonPayload);
  } catch (error) {
    return null;
  }
};

export const isTokenExpired = (token: string): boolean => {
  const decoded = decodeToken(token);
  if (!decoded || !decoded.exp) return true;
  return decoded.exp * 1000 < Date.now();
};
