<script lang="ts">
	import { numberStyle } from '$lib/utils/format';
	import { groupNumber, parseNumber } from '$lib/utils/numberInput';

	/**
	 * An amount box that groups digits while you type. `value` is a plain number
	 * string such as "1250000.5", or '' when empty.
	 */
	let {
		value = $bindable(),
		id,
		invalid = false,
		label
	}: {
		value: string | number | null | undefined;
		id?: string;
		invalid?: boolean;
		label?: string;
	} = $props();

	let input: HTMLInputElement;
	let focused = $state(false);
	let text = $state('');

	// "250000.00" from the server reads as 250,000, not 250,000.00.
	const tidy = (v: unknown) => String(v ?? '').replace(/\.0+$/, '');

	// Follow outside changes, but never rewrite what is being typed.
	$effect(() => {
		const plain = tidy(value);
		const style = $numberStyle;
		if (!focused) text = groupNumber(plain, style);
		else if (parseNumber(input.value, style) !== String(value ?? ''))
			text = groupNumber(plain, style);
	});

	function typed() {
		const caret = input.selectionStart ?? input.value.length;
		// Keep the caret after the same digit, whatever separators appear.
		const meaningful = parseNumber(input.value.slice(0, caret), $numberStyle).length;
		const plain = parseNumber(input.value, $numberStyle);
		const next = groupNumber(plain, $numberStyle);
		value = plain;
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
	inputmode="decimal"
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
