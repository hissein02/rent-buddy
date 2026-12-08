<script lang="ts">
	import { Check, CircleAlert, Clock } from '@lucide/svelte';
	import type { Tone } from './tones';
	import { toneClasses } from './tones';

	let { label, tone = 'neutral' }: { label: string; tone?: Tone } = $props();

	const icons = { good: Check, warn: Clock, bad: CircleAlert, accent: Clock, neutral: null };
	const Icon = $derived(icons[tone]);
</script>

<span
	class="inline-flex items-center gap-1 whitespace-nowrap rounded border px-1.5 text-xs font-medium leading-5 {toneClasses[
		tone
	]}"
>
	{label}
	{#if Icon}<Icon size={12} strokeWidth={2.5} />{/if}
</span>
