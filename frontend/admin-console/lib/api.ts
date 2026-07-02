/**
 * API utility with automatic token refresh on 401
 */

// Use Next.js API proxy for all client-to-BFF communication to avoid CORS
const BFF_URL = '/api/proxy';
let isRefreshing = false;
let refreshSubscribers: ((token: string) => void)[] = [];

function subscribeTokenRefresh(callback: (token: string) => void) {
  refreshSubscribers.push(callback);
}

function onRefreshed(token: string) {
  refreshSubscribers.forEach(callback => callback(token));
  refreshSubscribers = [];
}

export async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem('refresh_token');
  
  if (!refreshToken) {
    return null;
  }

  try {
    const res = await fetch(`${BFF_URL}/api/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken })
    });

    if (!res.ok) {
      // Refresh failed, clear auth and return null
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
      localStorage.removeItem('user_role');
      return null;
    }

    const data = await res.json();
    
    // Update stored tokens if they exist
    if (data.access_token && data.refresh_token) {
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        
        // Decode and update role if needed - wrapped with safety to prevent crashes
        try {
            const parts = data.access_token.split('.');
            if (parts.length >= 2) {
                const decoded = JSON.parse(atob(parts[1]));
                const userRole = decoded.role || 'user';
                localStorage.setItem('user_role', userRole);
            } else {
                console.warn('[refreshAccessToken] Malformed token received (missing parts)');
            }
        } catch (decodeErr) {
            console.error('[refreshAccessToken] Failed to decode new access token:', decodeErr);
        }
    } else {
        console.error('[refreshAccessToken] Response missing tokens:', data);
        return null;
    }
    
    return data.access_token;
  } catch (err) {
    console.error('Token refresh failed (Network/Fetch Error):', err);
    return null;
  }
}

export async function fetchWithAuth(
  url: string,
  options: RequestInit = {}
): Promise<Response> {
  const token = localStorage.getItem('access_token');
  
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> || {}),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let response: Response;
  try {
    console.log(`[fetchWithAuth] Calling: ${url}`);
    response = await fetch(url, {
      ...options,
      headers,
    });
  } catch (err) {
    // This is a browser-level "Failed to fetch" (Network Error, CORS, or DNS)
    console.error(`[fetchWithAuth] CRITICAL NETWORK ERROR fetching ${url}:`, err);
    
    // NFR-DIAG-001: Provide extremely clear error message for "Failed to Fetch"
    const isLocal = url.includes('localhost') || url.includes('127.0.0.1') || url.startsWith('/');
    const diagnosticHint = isLocal 
        ? "Ensure the backend BFF server is running (usually on port 8003) and the Next.js proxy is active." 
        : "Check your internet connection or the server status.";
        
    const networkError = new Error(`Connection to server failed. ${diagnosticHint} (Original error: ${err instanceof Error ? err.message : String(err)})`);
    (networkError as any).isNetworkError = true;
    throw networkError;
  }

  // If proxy returned a 502/504, log it explicitly
  if (response.status >= 500) {
    try {
        const errorData = await response.clone().json();
        console.error(`[fetchWithAuth] Proxy/Server Error (${response.status}):`, errorData);
    } catch (e) {
        console.error(`[fetchWithAuth] Proxy/Server Error (${response.status}): ${response.statusText}`);
    }
  }

  // If 401, try to refresh token and retry
  if (response.status === 401) {
    console.warn(`[fetchWithAuth] Unauthorized (401) for ${url}. Attempting token refresh...`);
    if (!isRefreshing) {
      isRefreshing = true;
      const newToken = await refreshAccessToken();
      isRefreshing = false;

      if (newToken) {
        console.log(`[fetchWithAuth] Token refresh success. Retrying ${url}...`);
        onRefreshed(newToken);
        
        // Retry the original request with new token
        const retryHeaders = {
          'Content-Type': 'application/json',
          ...options.headers,
          'Authorization': `Bearer ${newToken}`,
        };

        response = await fetch(url, {
          ...options,
          headers: retryHeaders,
        });
      } else {
        console.error(`[fetchWithAuth] Token refresh failed. Redirecting to login.`);
        // Only redirect if not already on login page to avoid loops
        if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
            window.location.href = '/login';
        }
      }
    } else {
      return new Promise(resolve => {
        subscribeTokenRefresh((token: string) => {
          const retryHeaders = {
            'Content-Type': 'application/json',
            ...options.headers,
            'Authorization': `Bearer ${token}`,
          };

          resolve(
            fetch(url, {
              ...options,
              headers: retryHeaders,
            })
          );
        });
      });
    }
  }

  return response;
}

/**
 * Wrapper for FormData requests (file uploads)
 */
export async function fetchWithAuthFormData(
  url: string,
  formData: FormData,
  options: RequestInit = {}
): Promise<Response> {
  const token = localStorage.getItem('access_token');
  
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let response = await fetch(url, {
    method: 'POST',
    ...options,
    headers,
    body: formData,
  });

  // If 401, try to refresh token and retry
  if (response.status === 401) {
    if (!isRefreshing) {
      isRefreshing = true;
      const newToken = await refreshAccessToken();
      isRefreshing = false;

      if (newToken) {
        onRefreshed(newToken);
        
        // Retry the original request with new token
        const retryHeaders = {
          ...options.headers,
          'Authorization': `Bearer ${newToken}`,
        };

        response = await fetch(url, {
          method: 'POST',
          ...options,
          headers: retryHeaders,
          body: formData,
        });
      } else {
        // Refresh failed, redirect to login
        window.location.href = '/login';
      }
    } else {
      // Refresh is in progress, wait for it
      return new Promise(resolve => {
        subscribeTokenRefresh((token: string) => {
          const retryHeaders = {
            ...options.headers,
            'Authorization': `Bearer ${token}`,
          };

          resolve(
            fetch(url, {
              method: 'POST',
              ...options,
              headers: retryHeaders,
              body: formData,
            })
          );
        });
      });
    }
  }

  return response;
}
