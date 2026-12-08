<script lang="ts">
	let {
		value = $bindable(),
		options,
		label,
		tabs = false
	}: {
		value: string;
		options: { value: string; label: string }[];
		label: string;
		tabs?: boolean;
	} = $props();
</script>

<div
	class="flex max-w-full overflow-x-auto {tabs
		? 'w-full gap-5 border-b border-line'
		: 'rounded-control border border-line bg-surface shadow-button'}"
	role="group"
	aria-label={label}
>
	{#each options as option}
		{@const on = value === option.value}
		<button
			type="button"
			class="whitespace-nowrap text-[13px] font-semibold transition-colors
				{tabs
				? `-mb-px min-h-10 border-b-2 sm:min-h-9 ${on ? 'border-accent text-accent' : 'border-transparent text-muted hover:text-ink'}`
				: `min-h-9 flex-1 border-l border-line px-3 first:border-l-0 sm:min-h-[30px] ${on ? 'bg-subtle text-accent' : 'text-muted hover:text-ink'}`}"
			aria-pressed={on}
			onclick={() => (value = option.value)}>{option.label}</button
		>
	{/each}
</div>
