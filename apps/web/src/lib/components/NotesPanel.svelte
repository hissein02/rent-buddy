<script lang="ts">
	import { Pencil, Trash2 } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Note, NoteCategory } from '$lib/api/types';
	import { currentUser } from '$lib/stores/auth';
	import { confirmAction } from '$lib/ui/confirm.svelte';
	import DateField from '$lib/ui/DateField.svelte';
	import Segmented from '$lib/ui/Segmented.svelte';
	import { formatDate, today } from '$lib/utils/format';

	/** Exactly one of the two. */
	let { property = null, lease = null }: { property?: number | null; lease?: number | null } =
		$props();

	const categories: NoteCategory[] = ['general', 'maintenance', 'contract'];

	let notes = $state<Note[]>([]);
	let composing = $state(false);
	let editingId = $state<number | null>(null);
	let date = $state(today());
	let category = $state<string>('general');
	let body = $state('');
	let shared = $state(false);
	let saving = $state(false);
	let error = $state('');

	const isStandard = $derived($currentUser?.role === 'standard');
	const query = $derived(property ? `property=${property}` : `lease=${lease}`);

	function reset() {
		composing = false;
		editingId = null;
		date = today();
		category = 'general';
		body = '';
		shared = false;
	}

	async function load(target: string) {
		try {
			notes = (await api.notes.list(`${target}&page_size=1000`)).results;
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
	}

	$effect(() => {
		load(query);
	});

	async function run(action: () => Promise<unknown>) {
		saving = true;
		error = '';
		try {
			await action();
			reset();
			await load(query);
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		} finally {
			saving = false;
		}
	}

	function save() {
		const data = { property, lease, date, category, body, shared_with_owner: shared };
		run(() => (editingId ? api.notes.update(editingId, data) : api.notes.create(data)));
	}

	function edit(note: Note) {
		editingId = note.id;
		date = note.date;
		category = note.category;
		body = note.body;
		shared = note.shared_with_owner;
		composing = true;
	}

	async function destroy(note: Note) {
		if (await confirmAction({ title: $t('common.confirmDelete'), action: $t('common.delete') }))
			run(() => api.notes.delete(note.id));
	}
</script>

<section class="mt-8">
	<div class="mb-2 flex items-center justify-between">
		<h3 class="text-[17px] font-semibold">{$t('notes.title')}</h3>
		{#if !composing}
			<button type="button" class="btn-plain" onclick={() => (composing = true)}
				>{$t('notes.add')}</button
			>
		{/if}
	</div>

	{#if composing}
		<div class="card mb-3 space-y-3 p-3">
			<Segmented
				bind:value={category}
				label={$t('notes.category')}
				options={categories.map((c) => ({ value: c, label: $t(`notes.categories.${c}`) }))}
			/>
			<textarea
				class="input"
				rows="3"
				bind:value={body}
				placeholder={$t('notes.placeholder')}
				aria-label={$t('notes.title')}
			></textarea>
			<DateField bind:value={date} label={$t('notes.date')} />
			{#if !isStandard}
				<label class="flex min-h-9 items-center gap-2 text-sm">
					<input type="checkbox" bind:checked={shared} />{$t('notes.share')}
				</label>
			{/if}
			<div class="flex justify-end gap-2">
				<button type="button" class="btn-secondary" onclick={reset}>{$t('common.cancel')}</button>
				<button
					type="button"
					class="btn-primary"
					onclick={save}
					disabled={saving || !body.trim() || !date}
				>
					{editingId ? $t('common.save') : $t('notes.add')}
				</button>
			</div>
		</div>
	{/if}

	{#if error}<p role="alert" class="mb-2 text-sm text-bad">{error}</p>{/if}

	<ul class="card rows overflow-hidden">
		{#each notes as note (note.id)}
			<li class="flex items-start gap-2 px-4 py-3">
				<div class="min-w-0 flex-1">
					<p class="whitespace-pre-wrap break-words">{note.body}</p>
					<p class="mt-1 text-[13px] text-muted">
						{formatDate(note.date)} · {$t(`notes.categories.${note.category}`)} · {note.author}
						{#if !isStandard && note.shared_with_owner}· {$t('notes.shared')}{/if}
					</p>
				</div>
				{#if note.can_edit}
					<button
						type="button"
						class="btn-icon"
						onclick={() => edit(note)}
						aria-label={$t('notes.edit')}><Pencil size={15} /></button
					>
					<button
						type="button"
						class="btn-icon"
						onclick={() => destroy(note)}
						aria-label={$t('common.delete')}><Trash2 size={15} /></button
					>
				{/if}
			</li>
		{:else}
			<li class="px-4 py-3 text-sm text-muted">{$t('notes.empty')}</li>
		{/each}
	</ul>
</section>
