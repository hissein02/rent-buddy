import type { Tone } from './tones';

export type Column<T> = {
	id: string;
	header: string;
	value: (row: T) => string;
	/** API `ordering` name; makes the column sortable. */
	sort?: string;
	align?: 'right';
	nowrap?: boolean;
	tone?: (row: T) => Tone;
};

/** How a row reads on a phone, where there is no room for columns. */
export type Compact<T> = {
	title: (row: T) => string;
	subtitle: (row: T) => string;
	trailing?: (row: T) => string;
	badge?: (row: T) => { label: string; tone: Tone } | null;
};
