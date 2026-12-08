<script lang="ts">
	let { rows = 5 }: { rows?: number } = $props();
</script>

<div class="rows" aria-busy="true">
	{#each { length: rows } as _}
		<div class="flex items-center gap-4 px-5 py-4">
			<div class="h-3.5 w-1/3 animate-pulse rounded-full bg-fill"></div>
			<div class="ml-auto h-3.5 w-1/5 animate-pulse rounded-full bg-fill"></div>
		</div>
	{/each}
</div>
