/** Promise-based replacement for window.confirm. */
type Request = { title: string; message?: string; action: string; resolve: (ok: boolean) => void };

export const confirmState = $state<{ request: Request | null }>({ request: null });

export function confirmAction(options: Omit<Request, 'resolve'>): Promise<boolean> {
	return new Promise((resolve) => (confirmState.request = { ...options, resolve }));
}

export function answer(ok: boolean) {
	confirmState.request?.resolve(ok);
	confirmState.request = null;
}
