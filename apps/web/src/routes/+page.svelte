<script lang="ts">
	import { goto } from '$app/navigation';
	import { startPage } from '$lib/preferences';
	import { onMount } from 'svelte';
	onMount(() => goto(startPage()));
</script>
