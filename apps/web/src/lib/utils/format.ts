import { get, writable } from 'svelte/store';
import { locale } from 'svelte-i18n';

const intlLocale = () => ((get(locale) ?? 'en') === 'fr' ? 'fr-FR' : 'en-GB');

export type NumberStyle = 'us' | 'fr';

/** The viewer's choice of separators, independent of the language. */
export const numberStyle = writable<NumberStyle>('us');

export const SEPARATORS: Record<NumberStyle, { group: string; decimal: string }> = {
	us: { group: ',', decimal: '.' },
	// A narrow space that never breaks a number across lines.
	fr: { group: '\u202f', decimal: ',' }
};

// The language decides where the currency goes; the style decides the separators.
function localised(formatter: Intl.NumberFormat, value: number): string {
	const { group, decimal } = SEPARATORS[get(numberStyle)];
	return formatter
		.formatToParts(value)
		.map((part) => (part.type === 'group' ? group : part.type === 'decimal' ? decimal : part.value))
		.join('');
}

const whole = (amount: string | number) => Math.floor(Number(amount));

/** Whole units, rounded down. Dollars show as "$", not "US$". */
export function formatCurrency(amount: string | number, currency: string): string {
	const num = whole(amount);
	if (isNaN(num)) return '–';
	const formatter = new Intl.NumberFormat(intlLocale(), {
		style: 'currency',
		currency,
		currencyDisplay: 'narrowSymbol',
		minimumFractionDigits: 0,
		maximumFractionDigits: 0,
		useGrouping: true
	});
	return localised(formatter, num);
}

/** The same figure without its currency, where space is tight. */
/** A file size in a form people read: 340 KB, 2.1 MB. */
export function formatSize(bytes: number): string {
	if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
	return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatNumber(amount: string | number): string {
	return localised(new Intl.NumberFormat(intlLocale(), { useGrouping: true }), whole(amount));
}

// A bare YYYY-MM-DD is read as UTC unless a time is given.
const toDate = (value: string) => new Date(value.length === 10 ? `${value}T00:00:00` : value);

export function formatDate(value: string | null | undefined): string {
	if (!value) return '–';
	return new Intl.DateTimeFormat(intlLocale(), {
		day: 'numeric',
		month: 'short',
		year: 'numeric'
	}).format(toDate(value));
}

/** `month` is YYYY-MM. */
export function formatMonth(month: string, style: 'short' | 'long' = 'short'): string {
	return new Intl.DateTimeFormat(intlLocale(), {
		month: style,
		year: style === 'long' ? 'numeric' : undefined
	}).format(toDate(`${month}-01`));
}

/** Today as YYYY-MM-DD in local time. */
export const today = () => new Date().toLocaleDateString('en-CA');

/** Time elapsed since a due date: whole months, or days when under a month. */
export function lateness(due: string, now = new Date()): { unit: 'month' | 'day'; count: number } {
	const from = toDate(due);
	const months =
		(now.getFullYear() - from.getFullYear()) * 12 +
		(now.getMonth() - from.getMonth()) -
		(now.getDate() < from.getDate() ? 1 : 0);
	if (months >= 1) return { unit: 'month', count: months };
	// Rounded, so a clock change cannot cost a day.
	const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
	return { unit: 'day', count: Math.round((today.getTime() - from.getTime()) / 86_400_000) };
}
