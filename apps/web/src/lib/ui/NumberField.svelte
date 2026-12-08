<script lang="ts">
	import { numberStyle } from '$lib/utils/format';
	import { groupNumber, parseNumber, wholePart } from '$lib/utils/numberInput';

	/**
	 * A number box that groups digits while you type. `value` is a plain number
	 * string such as "1250000", or '' when empty.
	 */
	let {
		value = $bindable(),
		id,
		invalid = false,
		label,
		decimals = false
	}: {
		value: string | number | null | undefined;
		id?: string;
		invalid?: boolean;
		label?: string;
		/** Amounts are whole numbers; set for measurements that are not. */
		decimals?: boolean;
	} = $props();

	let input: HTMLInputElement;
	let focused = $state(false);
	let text = $state('');

	const kept = (plain: string) => (decimals ? plain : wholePart(plain));
	// "250000.00" from the server reads as 250,000.
	const tidy = (v: unknown) => kept(String(v ?? '').replace(/\.0+$/, ''));

	// Follow outside changes, but never rewrite what is being typed.
	$effect(() => {
		const plain = tidy(value);
		const style = $numberStyle;
		if (!focused) text = groupNumber(plain, style);
		else if (kept(parseNumber(input.value, style)) !== kept(String(value ?? '')))
			text = groupNumber(plain, style);
	});

	function typed() {
		const caret = input.selectionStart ?? input.value.length;
		// Keep the caret after the same digit, whatever separators appear.
		const meaningful = parseNumber(input.value.slice(0, caret), $numberStyle).length;
		const plain = parseNumber(input.value, $numberStyle);
		const next = groupNumber(plain, $numberStyle);
		// A typed fraction stays visible until you leave the box, then drops.
		value = kept(plain);
		text = next;
		input.value = next;
		let position = 0;
		while (
			position < next.length &&
			parseNumber(next.slice(0, position), $numberStyle).length < meaningful
		)
			position++;
		input.setSelectionRange(position, position);
	}
</script>

<input
	bind:this={input}
	{id}
	class="input tabular-nums"
	type="text"
	inputmode={decimals ? 'decimal' : 'numeric'}
	autocomplete="off"
	aria-label={label}
	aria-invalid={invalid}
	value={text}
	oninput={typed}
	onfocus={() => (focused = true)}
	onblur={() => {
		focused = false;
		text = groupNumber(tidy(value), $numberStyle);
	}}
/>
