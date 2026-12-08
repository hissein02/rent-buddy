import type { Currency } from '$lib/api/types';

/** Every currency a lease can use. */
export const CURRENCIES: { value: Currency; label: string }[] = [
	{ value: 'USD', label: 'US Dollar (USD)' },
	{ value: 'EUR', label: 'Euro (EUR)' },
	{ value: 'XAF', label: 'FCFA (XAF)' }
];
