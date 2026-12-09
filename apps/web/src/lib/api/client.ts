import { browser } from '$app/environment';
import { goto } from '$app/navigation';
import type { PaginatedResponse } from './types';

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

const SESSION_EXPIRY_KEY = 'session_expires_at';
const REMEMBER_ME_DAYS = 30;
const REMEMBER_ME_DURATION_MS = REMEMBER_ME_DAYS * 24 * 60 * 60 * 1000;

function getAccessToken(): string | null {
	if (!browser) return null;
	return localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
}

function getRefreshToken(): string | null {
	if (!browser) return null;
	return localStorage.getItem('refresh_token') || sessionStorage.getItem('refresh_token');
}

/** Store the tokens of a fresh sign-in. The 30 days count from here. */
function setTokens(access: string, refresh?: string, rememberMe = false) {
	clearTokens(); // nothing left over from an earlier sign-in
	if (rememberMe) {
		localStorage.setItem(SESSION_EXPIRY_KEY, String(Date.now() + REMEMBER_ME_DURATION_MS));
	}
	storeTokens(rememberMe ? localStorage : sessionStorage, access, refresh);
}

/** Replace the tokens of the current session without extending it. */
function storeTokens(storage: Storage, access: string, refresh?: string) {
	storage.setItem('access_token', access);
	if (refresh) storage.setItem('refresh_token', refresh);
}

const currentStorage = () =>
	localStorage.getItem('refresh_token') ? localStorage : sessionStorage;

function clearTokens() {
	localStorage.removeItem('access_token');
	localStorage.removeItem('refresh_token');
	localStorage.removeItem(SESSION_EXPIRY_KEY);
	sessionStorage.removeItem('access_token');
	sessionStorage.removeItem('refresh_token');
}

function isSessionExpired(): boolean {
	const expiry = localStorage.getItem(SESSION_EXPIRY_KEY);
	if (!expiry) return false;
	return Date.now() > parseInt(expiry);
}

async function refreshAccessToken(): Promise<string | null> {
	if (isSessionExpired()) {
		clearTokens();
		return null;
	}
	const refresh = getRefreshToken();
	if (!refresh) return null;

	const res = await fetch(`${API_BASE}/api/v1/auth/token/refresh/`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ refresh })
	});

	if (!res.ok) {
		clearTokens();
		return null;
	}

	const data = await res.json();
	storeTokens(currentStorage(), data.access, data.refresh);
	return data.access;
}

async function apiFetch<T = unknown>(
	path: string,
	options: RequestInit = {},
	retry = true
): Promise<T> {
	const url = path.startsWith('http') ? path : `${API_BASE}/api/v1${path}`;
	const token = getAccessToken();

	const headers: Record<string, string> = {
		...(options.body && !(options.body instanceof FormData)
			? { 'Content-Type': 'application/json' }
			: {}),
		...(token ? { Authorization: `Bearer ${token}` } : {}),
		...(options.headers as Record<string, string> | undefined)
	};

	const res = await fetch(url, { ...options, headers });

	if (res.status === 401 && retry) {
		const newToken = await refreshAccessToken();
		if (newToken) {
			return apiFetch<T>(path, options, false);
		}
		clearTokens();
		if (browser) goto('/login');
		throw new Error('Session expired');
	}

	if (!res.ok) {
		let errorData: unknown;
		try {
			errorData = await res.json();
		} catch {
			errorData = { detail: res.statusText };
		}
		const fields = (typeof errorData === 'object' && errorData) || {};
		const err = new Error(
			'detail' in fields
				? String((fields as { detail: unknown }).detail)
				: Object.values(fields).flat().join(' ') || `HTTP ${res.status}`
		);
		(err as { data?: unknown }).data = errorData;
		(err as { status?: number }).status = res.status;
		throw err;
	}

	if (res.status === 204) return undefined as T;
	// A file (download or preview) rather than JSON. The content type is readable
	// across origins; Content-Disposition is not unless the server exposes it.
	if (!res.headers.get('Content-Type')?.includes('json')) return res.blob() as T;

	return res.json() as Promise<T>;
}

export const api = {
	// Public - no auth required
	branding: () => apiFetch<import('./types').Branding>('/branding/'),

	// App name and logo (admin only)
	company: {
		update: (data: { display_name: string }) =>
			apiFetch('/settings/company/', { method: 'PUT', body: JSON.stringify(data) }),
		uploadLogo: (file: File) => {
			const body = new FormData();
			body.append('logo', file);
			return apiFetch('/settings/company/logo/', { method: 'POST', body });
		},
		deleteLogo: () => apiFetch('/settings/company/logo/', { method: 'DELETE' })
	},

	// Auth
	/** First launch: is there still no account, and is a setup code asked for? */
	setupStatus: () => apiFetch<{ needed: boolean; code_required: boolean }>('/auth/setup/'),

	/** Create the first admin and sign in. */
	setup: (data: Record<string, string>) =>
		apiFetch<{ access: string; refresh: string }>(
			'/auth/setup/',
			{ method: 'POST', body: JSON.stringify(data) },
			false
		).then((tokens) => setTokens(tokens.access, tokens.refresh)),

	login: (username: string, password: string, rememberMe = false) =>
		apiFetch<{ access: string; refresh: string }>(
			'/auth/login/',
			{
				method: 'POST',
				body: JSON.stringify({ username, password })
			},
			false
		).then((data) => {
			setTokens(data.access, data.refresh, rememberMe);
			return data;
		}),

	logout: () => {
		const refresh = getRefreshToken();
		return apiFetch('/auth/logout/', {
			method: 'POST',
			body: JSON.stringify({ refresh })
		}).finally(clearTokens);
	},

	me: () => apiFetch<import('./types').User>('/auth/me/'),

	updateMe: (changes: Partial<import('./types').User>) =>
		apiFetch<import('./types').User>('/auth/me/', {
			method: 'PATCH',
			body: JSON.stringify(changes)
		}),

	changePassword: async (oldPassword: string, newPassword: string) => {
		const tokens = await apiFetch<{ access: string; refresh: string }>('/auth/change-password/', {
			method: 'POST',
			body: JSON.stringify({ old_password: oldPassword, new_password: newPassword })
		});
		// The old tokens are now dead.
		storeTokens(currentStorage(), tokens.access, tokens.refresh);
	},

	// Users (admin only)
	users: {
		list: (params = '') => apiFetch<PaginatedResponse<import('./types').User>>(`/users/?${params}`),
		create: (data: import('./types').UserCreatePayload) =>
			apiFetch<import('./types').User>('/users/', { method: 'POST', body: JSON.stringify(data) }),
		update: (id: number, data: import('./types').UserUpdatePayload) =>
			apiFetch<import('./types').User>(`/users/${id}/`, {
				method: 'PATCH',
				body: JSON.stringify(data)
			}),
		delete: (id: number) => apiFetch(`/users/${id}/`, { method: 'DELETE' }),
		setPassword: (id: number, newPassword: string) =>
			apiFetch<{ detail: string }>(`/users/${id}/set-password/`, {
				method: 'POST',
				body: JSON.stringify({ new_password: newPassword })
			})
	},

	// Owners
	owners: {
		list: (params = '') =>
			apiFetch<PaginatedResponse<import('./types').Owner>>(`/owners/?${params}`),
		create: (data: unknown) =>
			apiFetch<import('./types').Owner>('/owners/', {
				method: 'POST',
				body: JSON.stringify(data)
			}),
		update: (id: number, data: unknown) =>
			apiFetch<import('./types').Owner>(`/owners/${id}/`, {
				method: 'PATCH',
				body: JSON.stringify(data)
			}),
		delete: (id: number) => apiFetch(`/owners/${id}/`, { method: 'DELETE' }),
		grantAccess: (id: number, data: { username: string; password: string }) =>
			apiFetch<import('./types').Owner>(`/owners/${id}/access/`, {
				method: 'POST',
				body: JSON.stringify(data)
			}),
		revokeAccess: (id: number) => apiFetch(`/owners/${id}/access/`, { method: 'DELETE' })
	},

	// Properties
	properties: {
		list: (params = '') =>
			apiFetch<PaginatedResponse<import('./types').Property>>(`/properties/?${params}`),
		create: (data: unknown) =>
			apiFetch<import('./types').Property>('/properties/', {
				method: 'POST',
				body: JSON.stringify(data)
			}),
		update: (id: number, data: unknown) =>
			apiFetch<import('./types').Property>(`/properties/${id}/`, {
				method: 'PATCH',
				body: JSON.stringify(data)
			}),
		delete: (id: number) => apiFetch(`/properties/${id}/`, { method: 'DELETE' })
	},

	// Units
	units: {
		list: (params = '') => apiFetch<PaginatedResponse<import('./types').Unit>>(`/units/?${params}`),
		create: (data: unknown) =>
			apiFetch<import('./types').Unit>('/units/', { method: 'POST', body: JSON.stringify(data) }),
		update: (id: number, data: unknown) =>
			apiFetch<import('./types').Unit>(`/units/${id}/`, {
				method: 'PATCH',
				body: JSON.stringify(data)
			}),
		delete: (id: number) => apiFetch(`/units/${id}/`, { method: 'DELETE' })
	},

	// Tenants
	tenants: {
		list: (params = '') =>
			apiFetch<PaginatedResponse<import('./types').Tenant>>(`/tenants/?${params}`),
		create: (data: unknown) =>
			apiFetch<import('./types').Tenant>('/tenants/', {
				method: 'POST',
				body: JSON.stringify(data)
			}),
		update: (id: number, data: unknown) =>
			apiFetch<import('./types').Tenant>(`/tenants/${id}/`, {
				method: 'PATCH',
				body: JSON.stringify(data)
			}),
		delete: (id: number) => apiFetch(`/tenants/${id}/`, { method: 'DELETE' })
	},

	// Leases
	leases: {
		list: (params = '') =>
			apiFetch<PaginatedResponse<import('./types').Lease>>(`/leases/?${params}`),
		create: (data: unknown) =>
			apiFetch<import('./types').Lease>('/leases/', {
				method: 'POST',
				body: JSON.stringify(data)
			}),
		update: (id: number, data: unknown) =>
			apiFetch<import('./types').Lease>(`/leases/${id}/`, {
				method: 'PATCH',
				body: JSON.stringify(data)
			}),
		expire: (id: number) =>
			apiFetch<import('./types').Lease>(`/leases/${id}/expire/`, { method: 'POST' }),
		activate: (id: number) =>
			apiFetch<import('./types').Lease>(`/leases/${id}/activate/`, { method: 'POST' }),
		terminate: (id: number, data: unknown) =>
			apiFetch<import('./types').Lease>(`/leases/${id}/terminate/`, {
				method: 'POST',
				body: JSON.stringify(data)
			}),
		delete: (id: number) => apiFetch(`/leases/${id}/`, { method: 'DELETE' }),
		deletionPreview: (id: number) =>
			apiFetch<{ lease_repr: string; will_delete: Record<string, number>; total: number }>(
				`/leases/${id}/deletion-preview/`
			),
		forceDelete: (id: number, reason = '') =>
			apiFetch(`/leases/${id}/force-delete/`, {
				method: 'DELETE',
				body: JSON.stringify({ confirm: true, reason })
			})
	},

	recordedPayments: {
		list: (params = '') =>
			apiFetch<PaginatedResponse<import('./types').RecordedPayment>>(
				`/reports/payments/?${params}`
			),
		update: (id: number, data: unknown) =>
			apiFetch(`/reports/payments/${id}/`, { method: 'PATCH', body: JSON.stringify(data) }),
		delete: (id: number) => apiFetch(`/reports/payments/${id}/`, { method: 'DELETE' })
	},

	// Payment schedule and dashboard
	reports: {
		dashboard: () => apiFetch<import('./types').DashboardKPI>('/reports/dashboard/'),
		yearly: (year?: number) =>
			apiFetch<import('./types').YearlyRent>(`/reports/yearly/${year ? `?year=${year}` : ''}`),
		schedule: (params = '') =>
			apiFetch<import('./types').PaymentSchedule>(`/reports/payment-schedule/?${params}`)
	},

	rent: {
		markPaid: (data: unknown) =>
			apiFetch<{ invoice_id: number }>('/reports/payment-schedule/mark-paid/', {
				method: 'POST',
				body: JSON.stringify(data)
			}),
		undo: (invoiceId: number) =>
			apiFetch('/reports/payment-schedule/undo/', {
				method: 'POST',
				body: JSON.stringify({ invoice_id: invoiceId })
			})
	},

	notes: {
		list: (params = '') => apiFetch<PaginatedResponse<import('./types').Note>>(`/notes/?${params}`),
		create: (data: unknown) =>
			apiFetch<import('./types').Note>('/notes/', { method: 'POST', body: JSON.stringify(data) }),
		update: (id: number, data: unknown) =>
			apiFetch<import('./types').Note>(`/notes/${id}/`, {
				method: 'PATCH',
				body: JSON.stringify(data)
			}),
		delete: (id: number) => apiFetch(`/notes/${id}/`, { method: 'DELETE' })
	},

	attachments: {
		list: (params = '') =>
			apiFetch<PaginatedResponse<import('./types').Attachment>>(`/attachments/?${params}`),
		upload: (file: File, target: Record<string, number>) => {
			const body = new FormData();
			body.append('file', file);
			for (const [key, id] of Object.entries(target)) body.append(key, String(id));
			return apiFetch<import('./types').Attachment>('/attachments/', { method: 'POST', body });
		},
		preview: (id: number) => apiFetch<Blob>(`/attachments/${id}/preview/`),
		download: (id: number) => apiFetch<Blob>(`/attachments/${id}/download/`),
		delete: (id: number) => apiFetch(`/attachments/${id}/`, { method: 'DELETE' })
	}
};

export function mediaUrl(path: string | null): string | null {
	if (!path) return null;
	return path.startsWith('http') ? path : `${API_BASE}${path}`;
}

export { setTokens, clearTokens, getAccessToken, API_BASE };
