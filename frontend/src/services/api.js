/**
 * Centralized API client for communicating with the FastAPI backend.
 *
 * All responses and backend error envelopes ({ error: { code, message, details } })
 * are normalized here so UI components receive readable Error messages.
 */

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || 'http://localhost:8000/api/v1';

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
  const timeoutId = setTimeout(() => controller.abort(), 10000);

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      signal: controller.signal,
      ...options,
    });

    const contentType = response.headers.get('content-type') || '';
    const payload = contentType.includes('application/json') ? await response.json() : null;

    if (!response.ok) {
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
  getHealth: () => request('/health'),
  getDashboardSummary: (role = 'admin') =>
    request(`/dashboard/summary?role=${encodeURIComponent(role)}`),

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

  listAssets: (params = {}) => {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '')
    ).toString();
    return request(`/assets${query ? `?${query}` : ''}`);
  },
  createAsset: (body) =>
    request('/assets', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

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

  listImpactRecords: () => request('/impact'),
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

