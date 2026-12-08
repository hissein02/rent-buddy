/**
 * Interface preferences. The account is the source of truth; this device keeps
 * a copy so the sign-in page and first paint already look right.
 */
import { writable } from 'svelte/store';
import { browser } from '$app/environment';
import { api } from '$lib/api/client';
import type { Preferences, User } from '$lib/api/types';
import { setLocale } from '$lib/i18n';
import { setUser } from '$lib/stores/auth';
import { numberStyle } from '$lib/utils/format';

export const resolvedTheme = writable<'light' | 'dark'>('light');

const deviceIsDark = () => window.matchMedia('(prefers-color-scheme: dark)').matches;

export function applyTheme(theme: Preferences['theme']) {
	localStorage.setItem('theme', theme);
	const resolved = theme === 'dark' || (theme === 'system' && deviceIsDark()) ? 'dark' : 'light';
	document.documentElement.dataset.theme = resolved;
	document
		.querySelector('meta[name="theme-color"]')
		?.setAttribute('content', resolved === 'dark' ? '#131213' : '#f5f4f5');
	resolvedTheme.set(resolved);
}

/** Apply the stored copy and follow the device while the theme is "system". */
export function watchTheme() {
	if (!browser) return () => {};
	const stored = () => (localStorage.getItem('theme') ?? 'light') as Preferences['theme'];
	applyTheme(stored());
	const media = window.matchMedia('(prefers-color-scheme: dark)');
	const update = () => applyTheme(stored());
	media.addEventListener('change', update);
	return () => media.removeEventListener('change', update);
}

export function applyPreferences(user: User) {
	applyTheme(user.theme);
	localStorage.setItem('start-page', user.start_page);
	numberStyle.set(user.number_format);
	if (user.language) setLocale(user.language);
}

export async function savePreferences(changes: Partial<Preferences>) {
	const user = await api.updateMe(changes);
	setUser(user);
	applyPreferences(user);
}

export const startPage = () => `/${localStorage.getItem('start-page') ?? 'dashboard'}`;
