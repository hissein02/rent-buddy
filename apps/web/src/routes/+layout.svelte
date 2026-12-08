<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { watchTheme } from '$lib/preferences';
	import '../app.css';

	let { children }: { children: Snippet } = $props();

	onMount(watchTheme);
</script>

{@render children()}
