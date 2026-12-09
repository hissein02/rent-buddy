export type Option = { value: string | number; label: string; disabled?: boolean };

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Values = Record<string, any>;

export type Field = {
	key: string;
	label: string;
	type?:
		| 'text'
		| 'email'
		| 'password'
		| 'tel'
		| 'number'
		| 'date'
		| 'select'
		| 'textarea'
		| 'toggle'
		| 'checklist';
	options?: Option[];
	/** Options that depend on the other values of the form; wins over `options`. */
	optionsFor?: (values: Values) => Option[];
	/** For date fields: true for a date that cannot be chosen (YYYY-MM-DD). */
	unavailable?: (values: Values) => (date: string) => boolean;
	required?: boolean;
	half?: boolean;
	/** For number fields that may have a fraction. */
	decimals?: boolean;
	hint?: string;
	placeholder?: string;
	minlength?: number;
	show?: (values: Values) => boolean;
};

export type FieldErrors = Record<string, string>;

/** DRF answers `{field: [messages]}`; anything else becomes one general message. */
export function readErrors(
	error: unknown,
	fields: Field[]
): { fields: FieldErrors; general: string } {
	const data = (error as { data?: unknown })?.data;
	const found: FieldErrors = {};
	if (data && typeof data === 'object' && !('detail' in data)) {
		for (const [key, value] of Object.entries(data)) {
			if (fields.some((f) => f.key === key)) found[key] = [value].flat().join(' ');
		}
	}
	const general = Object.keys(found).length
		? ''
		: error instanceof Error
			? error.message
			: String(error);
	return { fields: found, general };
}

/**
 * Required fields left empty. Checked here, not by the browser, so every field
 * is flagged at once and in the same way, dropdowns and dates included.
 */
export function missingRequired(fields: Field[], values: Values, message: string): FieldErrors {
	const missing: FieldErrors = {};
	for (const field of fields) {
		const visible = !field.show || field.show(values);
		if (field.required && visible && String(values[field.key] ?? '').trim() === '') {
			missing[field.key] = message;
		}
	}
	return missing;
}
