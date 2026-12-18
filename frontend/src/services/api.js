/**
 * Centralized API client for communicating with the FastAPI backend.
 *
 * - Attaches JWT Bearer tokens automatically to protected requests.
 * - Normalizes backend error envelopes ({ error: { code, message, details } }).
 * - Emits `udaan:unauthorized` on 401 responses for expired/invalid sessions.
 */

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || 'http://localhost:8000/api/v1';

export const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1$/, '');
const TOKEN_STORAGE_KEY = 'udaan_access_token';

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function resolveMediaUrl(url) {
  if (!url) return null;
  if (url.startsWith('http://') || url.startsWith('https://')) {
    return url;
  }
  return `${API_ORIGIN}${url.startsWith('/') ? '' : '/'}${url}`;
}

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'NETWORK_ERROR', details = null } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function request(path, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 12000);
  const token = getStoredToken();

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(options.headers || {}),
      },
      signal: controller.signal,
      ...options,
    });

    const contentType = response.headers.get('content-type') || '';
    const payload = contentType.includes('application/json') ? await response.json() : null;

    if (!response.ok) {
      if (response.status === 401 && !path.startsWith('/auth/login') && !path.startsWith('/auth/register')) {
        window.dispatchEvent(new CustomEvent('udaan:unauthorized'));
      }
      const errObj = payload?.error;
      throw new ApiError(
        errObj?.message || `Request failed with status ${response.status}`,
        {
          status: response.status,
          code: errObj?.code || 'HTTP_ERROR',
          details: errObj?.details || null,
        }
      );
    }

    return payload;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error.name === 'AbortError') {
      throw new ApiError('Request timed out while contacting the UDAAN API.', {
        code: 'TIMEOUT',
      });
    }
    throw new ApiError(
      'Unable to reach the UDAAN backend server. Verify FastAPI is running on port 8000.',
      { code: 'NETWORK_ERROR' }
    );
  } finally {
    clearTimeout(timeoutId);
  }
}

export const udaanApi = {
  // Health
  getHealth: () => request('/health'),

  // Authentication
  register: (body) =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  login: (body) =>
    request('/auth/login', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getMe: () => request('/auth/me'),

  // Dashboard
  getDashboardSummary: () => request('/dashboard/summary'),

  // Users (Admin governance)
  listUsers: (params = {}) => {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '')
    ).toString();
    return request(`/users${query ? `?${query}` : ''}`);
  },
  updateUserStatus: (userId, status) =>
    request(`/users/${encodeURIComponent(userId)}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),

  // Assets & S3 Image Upload
  listAssets: (params = {}) => {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '' && v !== false)
    ).toString();
    return request(`/assets${query ? `?${query}` : ''}`);
  },
  createAsset: (body) =>
    request('/assets', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  updateAssetStatus: (assetId, status) =>
    request(`/assets/${encodeURIComponent(assetId)}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  presignAssetImage: (assetId, body) =>
    request(`/assets/${encodeURIComponent(assetId)}/image/presign`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  confirmAssetImage: (assetId, objectKey) =>
    request(`/assets/${encodeURIComponent(assetId)}/image/confirm`, {
      method: 'POST',
      body: JSON.stringify({ object_key: objectKey }),
    }),
  uploadFileToPresignedUrl: async (uploadUrl, file) => {
    const response = await fetch(uploadUrl, {
      method: 'PUT',
      headers: {
        'Content-Type': file.type,
      },
      body: file,
    });
    if (!response.ok) {
      let msg = `Image upload failed (status ${response.status}).`;
      try {
        const err = await response.json();
        if (err?.error?.message) msg = err.error.message;
      } catch {
        // S3 XML errors or empty responses
      }
      throw new ApiError(msg, { status: response.status, code: 'UPLOAD_FAILED' });
    }
  },

  // Beneficiaries
  listBeneficiaries: (params = {}) => {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '')
    ).toString();
    return request(`/beneficiaries${query ? `?${query}` : ''}`);
  },
  createBeneficiary: (body) =>
    request('/beneficiaries', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  // Claims
  listClaims: (params = {}) => {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '')
    ).toString();
    return request(`/claims${query ? `?${query}` : ''}`);
  },
  createClaim: (body) =>
    request('/claims', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  updateClaimStatus: (claimId, status) =>
    request(`/claims/${encodeURIComponent(claimId)}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),

  // Impact
  listImpactRecords: () => request('/impact'),
  createImpactRecord: (body) =>
    request('/impact', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
};

export function formatInr(value) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(value || 0));
}

export function formatLabel(slug = '') {
  return slug
    .split('_')
    .map((part) => (part ? part[0].toUpperCase() + part.slice(1) : ''))
    .join(' ');
}
