<script lang="ts">
	import { Popover } from 'bits-ui';
	import { ChevronsUpDown, Search } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import type { Option } from './forms';

	/** A menu where any number of options can be ticked, with one control for all or none. */
	let {
		selected = $bindable(),
		options,
		label,
		onchange
	}: {
		selected: (string | number)[];
		options: Option[];
		label: string;
		/** Called after the user changes the selection. */
		onchange?: (selected: (string | number)[]) => void;
	} = $props();

	const SEARCH_FROM = 8;

	let search = $state('');
	const shown = $derived(
		search.trim()
			? options.filter((o) => o.label.toLowerCase().includes(search.trim().toLowerCase()))
			: options
	);
	const count = $derived(options.filter((o) => selected.includes(o.value)).length);
	const everything = $derived(options.length > 0 && count === options.length);
	const summary = $derived(
		everything
			? $t('common.all')
			: count === 0
				? $t('filters.none')
				: `${count} / ${options.length}`
	);

	function set(next: (string | number)[]) {
		selected = next;
		onchange?.(next);
	}
	const toggle = (value: string | number) =>
		set(selected.includes(value) ? selected.filter((v) => v !== value) : [...selected, value]);
</script>

<Popover.Root onOpenChange={() => (search = '')}>
	<Popover.Trigger class="input flex w-auto min-w-40 items-center gap-2" aria-label={label}>
		<span class="min-w-0 flex-1 truncate text-left">
			<span class="text-muted">{label}:</span>
			{summary}
		</span>
		<ChevronsUpDown size={14} class="shrink-0 text-muted" />
	</Popover.Trigger>
	<Popover.Portal>
		<Popover.Content sideOffset={4} class="popover w-72 max-w-[calc(100vw-1.5rem)]">
			<div class="flex items-center justify-between gap-2 border-b border-line px-3 py-2">
				<span class="text-[13px] text-muted">{count} / {options.length}</span>
				<button
					type="button"
					class="btn-plain"
					onclick={() => set(everything ? [] : options.map((o) => o.value))}
				>
					{everything ? $t('filters.unselectAll') : $t('filters.selectAll')}
				</button>
			</div>
			{#if options.length >= SEARCH_FROM}
				<div class="flex items-center gap-2 border-b border-line px-3">
					<Search size={15} class="shrink-0 text-muted" />
					<input
						class="min-h-11 w-full bg-transparent text-base outline-none sm:min-h-9 sm:text-sm"
						placeholder={$t('common.search')}
						aria-label={$t('common.search')}
						bind:value={search}
					/>
				</div>
			{/if}
			<ul class="max-h-64 overflow-y-auto p-1">
				{#each shown as option (option.value)}
					<li>
						<label class="option hover:bg-fill">
							<input
								type="checkbox"
								checked={selected.includes(option.value)}
								onchange={() => toggle(option.value)}
							/>
							<span class="min-w-0 flex-1 truncate">{option.label}</span>
						</label>
					</li>
				{:else}
					<li class="px-2 py-3 text-muted">{$t('common.noResults')}</li>
				{/each}
			</ul>
		</Popover.Content>
	</Popover.Portal>
</Popover.Root>
