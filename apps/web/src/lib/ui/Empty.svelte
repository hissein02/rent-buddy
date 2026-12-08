<script lang="ts">
	import type { Component, Snippet } from 'svelte';

	let {
		icon: Icon,
		title,
		children
	}: { icon?: Component<{ size?: number }>; title: string; children?: Snippet } = $props();
</script>

<div class="flex flex-col items-center gap-3 px-6 py-14 text-center text-muted">
	{#if Icon}<Icon size={28} />{/if}
	<p>{title}</p>
	{#if children}{@render children()}{/if}
</div>
