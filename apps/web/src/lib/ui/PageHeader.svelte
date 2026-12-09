<script lang="ts">
	import type { Snippet } from 'svelte';

	let { title, actions }: { title: string; actions?: Snippet } = $props();
</script>

<svelte:head><title>{title}</title></svelte:head>

<header class="mb-5 flex min-h-8 flex-wrap items-center justify-between gap-3">
	<h1 class="text-2xl font-bold tracking-[-0.015em]">{title}</h1>
	{#if actions}<div class="flex max-w-full flex-wrap items-center gap-2">
			{@render actions()}
		</div>{/if}
</header>
