<script lang="ts">
	import { Download, Eye, Trash2 } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Attachment } from '$lib/api/types';
	import FilePreview from '$lib/components/FilePreview.svelte';
	import { confirmAction } from '$lib/ui/confirm.svelte';
	import { formatDate, formatSize } from '$lib/utils/format';

	/**
	 * What the files are kept with. A rent period shows the files of the payments
	 * made towards it, the same ones the Payments page shows.
	 */
	let {
		of,
		id,
		onchange
	}: {
		of: 'lease' | 'payment' | 'invoice' | 'tenant' | 'property' | 'unit';
		id: number;
		/** Called after a file was added or removed, so lists can update their paperclip. */
		onchange?: () => void;
	} = $props();

	const query = $derived(`${of}=${id}`);

	let files = $state<Attachment[]>([]);
	let busy = $state(false);
	let error = $state('');
	let input: HTMLInputElement;
	let previewing = $state.raw<Attachment | null>(null);

	async function load(target: string) {
		try {
			files = (await api.attachments.list(`${target}&page_size=1000`)).results;
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
	}
	$effect(() => {
		load(query);
	});

	async function run(action: () => Promise<unknown>) {
		busy = true;
		error = '';
		try {
			await action();
			await load(query);
			onchange?.();
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		} finally {
			busy = false;
		}
	}

	function add() {
		const picked = [...(input.files ?? [])];
		input.value = '';
		run(async () => {
			for (const file of picked) await api.attachments.upload(file, { [of]: id });
		});
	}

	async function download(file: Attachment) {
		error = '';
		try {
			const url = URL.createObjectURL(await api.attachments.download(file.id));
			const link = document.createElement('a');
			link.href = url;
			link.download = file.name;
			link.click();
			URL.revokeObjectURL(url);
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
	}

	async function destroy(file: Attachment) {
		if (await confirmAction({ title: $t('files.deleteTitle'), action: $t('common.delete') }))
			run(() => api.attachments.delete(file.id));
	}
</script>

<section class="mt-8">
	<div class="mb-2 flex items-center justify-between">
		<h3 class="text-[17px] font-semibold">{$t('files.title')}</h3>
		<button type="button" class="btn-plain" disabled={busy} onclick={() => input.click()}
			>{$t('files.add')}</button
		>
		<input
			bind:this={input}
			type="file"
			multiple
			class="hidden"
			accept=".pdf,.png,.jpg,.jpeg,.webp,.heic,.heif,.doc,.docx,.xls,.xlsx,.csv,.txt"
			onchange={add}
		/>
	</div>

	{#if error}<p role="alert" class="mb-2 text-sm text-bad">{error}</p>{/if}

	<ul class="card rows overflow-hidden">
		{#each files as file (file.id)}
			<li class="flex items-center gap-2 px-4 py-3">
				<div class="min-w-0 flex-1">
					<p class="truncate">{file.name}</p>
					<p class="text-[13px] text-muted">
						{formatSize(file.size)} · {formatDate(file.created_at.slice(0, 10))} · {file.author}
					</p>
				</div>
				{#if file.previewable}
					<button
						type="button"
						class="btn-icon"
						onclick={() => (previewing = file)}
						aria-label="{$t('files.view')} {file.name}"><Eye size={15} /></button
					>
				{/if}
				<button
					type="button"
					class="btn-icon"
					onclick={() => download(file)}
					aria-label="{$t('files.download')} {file.name}"><Download size={15} /></button
				>
				{#if file.can_delete}
					<button
						type="button"
						class="btn-icon"
						onclick={() => destroy(file)}
						aria-label="{$t('common.delete')} {file.name}"><Trash2 size={15} /></button
					>
				{/if}
			</li>
		{:else}
			<li class="px-4 py-3 text-sm text-muted">{$t('files.empty')}</li>
		{/each}
	</ul>
	<p class="mt-1.5 text-[13px] text-muted">{$t('files.hint')}</p>
</section>

<FilePreview bind:file={previewing} ondownload={download} />
