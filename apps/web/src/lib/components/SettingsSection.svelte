<script lang="ts">
	import type { Snippet } from 'svelte';

	/** Explanation on the left, controls on the right; stacked on small screens. */
	let {
		title,
		hint = '',
		children
	}: { title: string; hint?: string; children: Snippet } = $props();
</script>

<section
	class="grid gap-3 border-t border-line py-6 first:border-t-0 first:pt-0 lg:grid-cols-[16rem_1fr] lg:gap-8"
>
	<div>
		<h2 class="text-base font-semibold">{title}</h2>
		{#if hint}<p class="mt-1 text-[13px] text-muted">{hint}</p>{/if}
	</div>
	<div class="card min-w-0 p-4">{@render children()}</div>
</section>
