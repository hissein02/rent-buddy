<script lang="ts" generics="T extends { id: number }">
	import type { Component, Snippet } from 'svelte';
	import { ChevronLeft, ChevronRight, Plus, Search } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import { confirmAction } from '$lib/ui/confirm.svelte';
	import DataTable from '$lib/ui/DataTable.svelte';
	import Empty from '$lib/ui/Empty.svelte';
	import FormFields from '$lib/ui/FormFields.svelte';
	import PageHeader from '$lib/ui/PageHeader.svelte';
	import Sheet from '$lib/ui/Sheet.svelte';
	import Skeleton from '$lib/ui/Skeleton.svelte';
	import {
		missingRequired,
		readErrors,
		type Field,
		type FieldErrors,
		type Values
	} from '$lib/ui/forms';
	import type { Column, Compact } from '$lib/ui/table';

	/** The list-and-panel screen every kind of record shares. */
	let {
		title,
		icon,
		emptyText,
		columns,
		compact,
		load,
		searchable = true,
		filter = '',
		filters,
		createLabel = '',
		createFields,
		blank,
		create,
		editTitle,
		editSubtitle,
		editFields,
		toForm,
		update,
		canUpdate = () => true,
		remove,
		canRemove = () => true,
		removeMessage,
		onremoveerror,
		details,
		extra
	}: {
		title: string;
		icon: Component<{ size?: number }>;
		emptyText: string;
		columns: Column<T>[];
		compact: Compact<T>;
		load: (params: URLSearchParams) => Promise<{ results: T[]; count: number }>;
		searchable?: boolean;
		/** Extra query string; changing it reloads. */
		filter?: string;
		filters?: Snippet;
		createLabel?: string;
		createFields?: Field[];
		blank?: () => Values;
		create?: (values: Values) => Promise<unknown>;
		editTitle: (row: T) => string;
		editSubtitle?: (row: T) => string;
		editFields: (row: T) => Field[];
		toForm: (row: T) => Values;
		update?: (row: T, values: Values) => Promise<unknown>;
		canUpdate?: (row: T) => boolean;
		remove?: (row: T) => Promise<unknown>;
		canRemove?: (row: T) => boolean;
		removeMessage?: (row: T) => string;
		/** Return true to handle a failed delete yourself. */
		onremoveerror?: (row: T, error: unknown) => Promise<boolean>;
		details?: Snippet<[T]>;
		/** Receives the row, `done` (close the panel and reload) and `refresh` (reload only). */
		extra?: Snippet<[T, () => Promise<void>, () => Promise<void>]>;
	} = $props();

	const PAGE_SIZE = 25;

	let rows = $state.raw<T[]>([]);
	let count = $state(0);
	let page = $state(1);
	let search = $state('');
	let query = $state('');
	let ordering = $state('');
	let loading = $state(true);
	let loadError = $state('');

	let open = $state(false);
	let editing = $state.raw<T | null>(null);
	let values = $state<Values>({});
	let errors = $state<FieldErrors>({});
	let error = $state('');
	let saving = $state(false);

	const fields = $derived(editing ? editFields(editing) : (createFields ?? []));

	// "Required" goes away as soon as the field is filled in.
	$effect(() => {
		for (const key of Object.keys(errors)) {
			if (errors[key] === $t('common.required') && String(values[key] ?? '').trim() !== '')
				delete errors[key];
		}
	});
	const pages = $derived(Math.max(1, Math.ceil(count / PAGE_SIZE)));

	let request = 0;
	async function refresh() {
		const mine = ++request;
		const params = new URLSearchParams(filter);
		params.set('page', String(page));
		params.set('page_size', String(PAGE_SIZE));
		if (query) params.set('search', query);
		if (ordering) params.set('ordering', ordering);
		try {
			const result = await load(params);
			if (mine !== request) return;
			rows = result.results;
			count = result.count;
			loadError = '';
		} catch (e) {
			if (mine !== request) return;
			// The page we were on may have just emptied.
			if (page > 1) page = 1;
			else loadError = e instanceof Error ? e.message : String(e);
		}
		loading = false;
	}

	$effect(() => {
		const text = search;
		const timer = setTimeout(() => {
			if (query !== text) {
				query = text;
				page = 1;
			}
		}, 250);
		return () => clearTimeout(timer);
	});

	$effect(() => {
		void [page, query, ordering, filter];
		refresh();
	});

	function start(row: T | null) {
		editing = row;
		values = row ? toForm(row) : (blank?.() ?? {});
		errors = {};
		error = '';
		open = true;
	}

	async function save(event: SubmitEvent) {
		event.preventDefault();
		errors = missingRequired(fields, values, $t('common.required'));
		error = '';
		if (Object.keys(errors).length) return;
		saving = true;
		try {
			const data = $state.snapshot(values) as Values;
			if (editing) await update?.(editing, data);
			else await create?.(data);
			open = false;
			toast.success($t('ui.saved'));
		} catch (e) {
			const read = readErrors(e, fields);
			errors = read.fields;
			error = read.general;
		} finally {
			saving = false;
			await refresh();
		}
	}

	async function destroy(row: T) {
		const ok = await confirmAction({
			title: `${$t('common.delete')} ${editTitle(row)}?`,
			message: removeMessage?.(row) ?? $t('ui.cannotBeUndone'),
			action: $t('common.delete')
		});
		if (!ok) return;
		error = '';
		try {
			await remove?.(row);
			open = false;
			toast.success($t('ui.deleted'));
			await refresh();
		} catch (e) {
			if (!(await onremoveerror?.(row, e))) error = e instanceof Error ? e.message : String(e);
		}
	}

	/** For actions inside the panel that finish the job. */
	async function done() {
		open = false;
		await refresh();
	}
</script>

<PageHeader {title}>
	{#snippet actions()}
		{#if create}
			<button class="btn-primary" onclick={() => start(null)}>
				<Plus size={18} />{createLabel}
			</button>
		{/if}
	{/snippet}
</PageHeader>

{#if searchable || filters}
	<div class="mb-4 flex flex-wrap items-center gap-3">
		{#if searchable}
			<label class="relative block w-full sm:w-72">
				<span class="sr-only">{$t('common.search')}</span>
				<Search
					size={16}
					class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
				/>
				<input
					class="input !pl-9"
					type="search"
					placeholder={$t('common.search')}
					bind:value={search}
				/>
			</label>
		{/if}
		{@render filters?.()}
	</div>
{/if}

<div class="card overflow-hidden">
	{#if loading}
		<Skeleton />
	{:else if loadError}
		<Empty title={loadError}>
			<button class="btn-secondary" onclick={refresh}>{$t('common.retry')}</button>
		</Empty>
	{:else if rows.length === 0}
		<Empty {icon} title={query ? $t('common.noResults') : emptyText} />
	{:else}
		<DataTable {rows} {columns} {compact} bind:ordering onselect={start} />
	{/if}
</div>

{#if pages > 1}
	<nav class="mt-4 flex items-center justify-center gap-3 text-sm text-muted">
		<button
			class="btn-icon"
			disabled={page === 1}
			onclick={() => page--}
			aria-label={$t('pagination.previous')}
		>
			<ChevronLeft size={18} />
		</button>
		<span class="tabular-nums">{page} / {pages}</span>
		<button
			class="btn-icon"
			disabled={page === pages}
			onclick={() => page++}
			aria-label={$t('pagination.next')}
		>
			<ChevronRight size={18} />
		</button>
	</nav>
{/if}

<Sheet
	bind:open
	title={editing ? editTitle(editing) : createLabel}
	subtitle={editing ? (editSubtitle?.(editing) ?? '') : ''}
>
	{#if error}
		<p role="alert" class="mb-4 rounded-control bg-bad/10 px-3 py-2 text-sm text-bad">{error}</p>
	{/if}
	{#if editing && details}{@render details(editing)}{/if}
	<form id="resource-form" onsubmit={save} novalidate>
		<FormFields {fields} bind:values {errors} />
	</form>
	{#if editing}
		{@render extra?.(editing, done, refresh)}
		{#if remove && canRemove(editing)}
			<div class="mt-8 border-t border-line pt-4">
				<button class="btn-danger-plain -ml-2" onclick={() => editing && destroy(editing)}>
					{$t('common.delete')}
				</button>
			</div>
		{/if}
	{/if}
	{#snippet footer()}
		<button class="btn-secondary" onclick={() => (open = false)}>{$t('common.cancel')}</button>
		{#if !editing || (update && canUpdate(editing))}
			<button class="btn-primary" type="submit" form="resource-form" disabled={saving}>
				{saving ? $t('common.saving') : $t('common.save')}
			</button>
		{/if}
	{/snippet}
</Sheet>
