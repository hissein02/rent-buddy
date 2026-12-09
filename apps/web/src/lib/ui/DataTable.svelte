<script lang="ts" generics="T extends { id: number }">
	import {
		createTable,
		getCoreRowModel,
		type ColumnDef,
		type SortingState
	} from '@tanstack/table-core';
	import { ArrowDown, ArrowUp, ChevronRight, Paperclip } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import Badge from './Badge.svelte';
	import type { Column, Compact } from './table';

	let {
		rows,
		columns,
		compact,
		ordering = $bindable(''),
		onselect
	}: {
		rows: T[];
		columns: Column<T>[];
		compact: Compact<T>;
		ordering?: string;
		onselect: (row: T) => void;
	} = $props();

	// Sorting happens on the server; TanStack holds the column model and state.
	const sorting = $derived<SortingState>(
		ordering
			? [
					{
						id: columns.find((c) => c.sort === ordering.replace('-', ''))?.id ?? '',
						desc: ordering.startsWith('-')
					}
				]
			: []
	);

	const table = $derived.by(() => {
		const defs: ColumnDef<T>[] = columns.map((column) => ({
			id: column.id,
			accessorFn: column.value,
			header: column.header,
			enableSorting: !!column.sort,
			meta: column
		}));
		const instance = createTable<T>({
			data: rows,
			columns: defs,
			getCoreRowModel: getCoreRowModel(),
			manualSorting: true,
			state: {},
			onStateChange: () => {},
			renderFallbackValue: ''
		});
		instance.setOptions((options) => ({
			...options,
			state: { ...instance.initialState, sorting }
		}));
		return instance;
	});

	const meta = (value: unknown) => value as Column<T>;

	function toggle(column: Column<T>) {
		if (!column.sort) return;
		ordering = ordering === column.sort ? `-${column.sort}` : column.sort;
	}
</script>

<table class="hidden w-full md:table">
	<thead>
		{#each table.getHeaderGroups() as group}
			<tr class="border-b border-line">
				{#each group.headers as header}
					{@const column = meta(header.column.columnDef.meta)}
					{@const direction = header.column.getIsSorted()}
					<th
						class="px-3 py-2 text-xs font-semibold text-muted first:pl-5 last:pr-5 {column.align ===
						'right'
							? 'text-right'
							: 'text-left'}"
						aria-sort={direction ? (direction === 'asc' ? 'ascending' : 'descending') : undefined}
					>
						{#if column.sort}
							<button
								class="inline-flex items-center gap-1 hover:text-ink"
								onclick={() => toggle(column)}
							>
								{column.header}
								{#if direction === 'asc'}<ArrowUp
										size={13}
									/>{:else if direction === 'desc'}<ArrowDown size={13} />{/if}
							</button>
						{:else}
							{column.header}
						{/if}
					</th>
				{/each}
			</tr>
		{/each}
	</thead>
	<tbody class="rows">
		{#each table.getRowModel().rows as row (row.original.id)}
			<tr
				class="cursor-pointer transition-colors hover:bg-subtle focus-visible:bg-subtle"
				tabindex="0"
				onclick={() => onselect(row.original)}
				onkeydown={(e) => e.key === 'Enter' && onselect(row.original)}
			>
				{#each row.getVisibleCells() as cell, index}
					{@const column = meta(cell.column.columnDef.meta)}
					<td
						class="px-3 py-2.5 first:pl-5 last:pr-5 {column.align === 'right'
							? 'text-right tabular-nums'
							: ''} {column.nowrap ? 'whitespace-nowrap' : ''} {index === 0
							? 'font-medium'
							: 'text-muted'}"
					>
						{#if column.tone}
							<Badge label={column.value(row.original)} tone={column.tone(row.original)} />
						{:else}
							{column.value(row.original)}
							{#if column.attached?.(row.original)}
								<Paperclip
									size={13}
									class="ml-1 inline text-muted"
									aria-label={$t('files.title')}
								/>
							{/if}
						{/if}
					</td>
				{/each}
			</tr>
		{/each}
	</tbody>
</table>

<ul class="rows md:hidden">
	{#each rows as row (row.id)}
		{@const badge = compact.badge?.(row)}
		<li>
			<button class="row" onclick={() => onselect(row)}>
				<span class="min-w-0 flex-1">
					<span class="block truncate font-medium"
						>{compact.title(row)}
						{#if compact.attached?.(row)}
							<Paperclip size={13} class="ml-1 inline text-muted" aria-label={$t('files.title')} />
						{/if}</span
					>
					<span class="block truncate text-[13px] text-muted">{compact.subtitle(row)}</span>
				</span>
				<span class="flex shrink-0 flex-col items-end gap-1">
					{#if compact.trailing}<span class="text-sm tabular-nums">{compact.trailing(row)}</span
						>{/if}
					{#if badge}<Badge label={badge.label} tone={badge.tone} />{/if}
				</span>
				<ChevronRight size={16} class="shrink-0 text-muted/60" />
			</button>
		</li>
	{/each}
</ul>
