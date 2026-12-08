import { writable, derived } from 'svelte/store';
import type { Branding, User } from '$lib/api/types';

export const currentUser = writable<User | null>(null);
export const isAuthenticated = derived(currentUser, ($user) => $user !== null);

export function setUser(user: User | null) {
	currentUser.set(user);
}

export const brand = writable<Branding | null>(null);
