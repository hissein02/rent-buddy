import { SEPARATORS, type NumberStyle } from './format';

/**
 * What the user typed, as a plain number string ("-1234567.5"), or ''.
 * Grouping marks are dropped; in the French style a "." also means decimal.
 */
export function parseNumber(text: string, style: NumberStyle): string {
	let clean = text.replace(/\s/g, '');
	clean = style === 'us' ? clean.replace(/,/g, '') : clean.replace(/,/g, '.');
	const sign = clean.startsWith('-') ? '-' : '';
	const [whole, ...rest] = clean.replace(/[^0-9.]/g, '').split('.');
	if (!whole && !rest.length) return sign;
	return sign + (whole || '0') + (rest.length ? `.${rest.join('').slice(0, 2)}` : '');
}

/** A plain number string shown with the chosen separators. */
export function groupNumber(plain: string, style: NumberStyle): string {
	if (plain === '' || plain === '-') return plain;
	const { group, decimal } = SEPARATORS[style];
	const [whole, fraction] = plain.split('.');
	const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, group);
	return fraction === undefined ? grouped : grouped + decimal + fraction;
}

/** The whole part of a plain number string: rounds down what was typed. */
export const wholePart = (plain: string) => plain.split('.')[0];
