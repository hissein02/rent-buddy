<script lang="ts">
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Note, NoteCategory } from '$lib/api/types';
	import { currentUser } from '$lib/stores/auth';
	import { formatDate } from '$lib/utils/format';

	/** Exactly one of the two. */
	export let property: number | null = null;
	export let lease: number | null = null;

	const categories: NoteCategory[] = ['general', 'maintenance', 'contract'];
	const today = () => new Date().toLocaleDateString('en-CA');
	const blank = () => ({
		date: today(),
		category: 'general' as NoteCategory,
		body: '',
		shared_with_owner: false
	});

	let notes: Note[] = [];
	let form = blank();
	let editingId: number | null = null;
	let saving = false;
	let error = '';

	$: isOwner = $currentUser?.role === 'owner';
	$: canAdd = !!$currentUser && $currentUser.role !== 'read_only';
	$: target = property ? `property=${property}` : `lease=${lease}`;
	$: load(target);

	async function load(query: string) {
		editingId = null;
		form = blank();
		error = '';
		try {
			notes = (await api.notes.list(`${query}&page_size=1000`)).results;
		} catch (e) {
			error = e instanceof Error ? e.message : 'Error';
		}
	}

	async function run(action: () => Promise<unknown>) {
		saving = true;
		error = '';
		try {
			await action();
			await load(target);
		} catch (e) {
			error = e instanceof Error ? e.message : 'Error';
		} finally {
			saving = false;
		}
	}

	function save() {
		const data = { ...form, property, lease };
		run(() => (editingId ? api.notes.update(editingId, data) : api.notes.create(data)));
	}

	function edit(note: Note) {
		editingId = note.id;
		form = {
			date: note.date,
			category: note.category,
			body: note.body,
			shared_with_owner: note.shared_with_owner
		};
	}

	function remove(note: Note) {
		if (confirm($t('common.confirmDelete'))) run(() => api.notes.delete(note.id));
	}
</script>

<section class="mt-6 border-t border-gray-200 pt-4">
	<h3 class="mb-3 text-sm font-semibold text-gray-900">{$t('notes.title')}</h3>

	{#if canAdd}
		<div class="mb-4 space-y-2 bg-gray-50 p-3">
			<div class="grid grid-cols-2 gap-2">
				<input class="input" type="date" bind:value={form.date} aria-label={$t('notes.date')} />
				<select class="input" bind:value={form.category} aria-label={$t('notes.category')}>
					{#each categories as c}<option value={c}>{$t(`notes.categories.${c}`)}</option>{/each}
				</select>
			</div>
			<textarea class="input" rows="2" bind:value={form.body} placeholder={$t('notes.placeholder')}
			></textarea>
			<div class="flex items-center justify-between gap-2">
				{#if !isOwner}
					<label class="flex items-center gap-2 text-xs text-gray-600">
						<input type="checkbox" bind:checked={form.shared_with_owner} />
						{$t('notes.share')}
					</label>
				{:else}
					<span></span>
				{/if}
				<div class="flex gap-2">
					{#if editingId}
						<button class="btn-secondary btn-sm" on:click={() => load(target)}>
							{$t('common.cancel')}
						</button>
					{/if}
					<button class="btn-primary btn-sm" on:click={save} disabled={saving || !form.body.trim()}>
						{editingId ? $t('common.saveChanges') : $t('notes.add')}
					</button>
				</div>
			</div>
		</div>
	{/if}

	{#if error}<p class="mb-2 text-sm text-red-600">{error}</p>{/if}

	<ul class="space-y-2">
		{#each notes as note (note.id)}
			<li class="border border-gray-100 p-3">
				<div class="flex items-center justify-between gap-2 text-xs text-gray-500">
					<span>
						<strong class="text-gray-800">{formatDate(note.date)}</strong>
						· {$t(`notes.categories.${note.category}`)} · {note.author}
						{#if !isOwner && note.shared_with_owner}· {$t('notes.shared')}{/if}
					</span>
					{#if note.can_edit}
						<span class="flex gap-2">
							<button class="hover:underline" on:click={() => edit(note)}>{$t('notes.edit')}</button>
							<button class="text-red-700 hover:underline" on:click={() => remove(note)}>
								{$t('common.delete')}
							</button>
						</span>
					{/if}
				</div>
				<p class="mt-1 whitespace-pre-wrap text-sm text-gray-800">{note.body}</p>
			</li>
		{:else}
			<li class="text-sm text-gray-400">{$t('notes.empty')}</li>
		{/each}
	</ul>
</section>
