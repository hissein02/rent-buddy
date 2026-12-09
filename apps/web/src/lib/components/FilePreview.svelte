<script lang="ts">
	import { Dialog } from 'bits-ui';
	import { Download, X } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Attachment } from '$lib/api/types';

	/** Shows a PDF or an image without downloading it. */
	let {
		file = $bindable(null),
		ondownload
	}: { file?: Attachment | null; ondownload: (file: Attachment) => void } = $props();

	let url = $state('');
	let error = $state('');
	// Kept while the dialog animates out.
	let shown = $state.raw<Attachment | null>(null);
	const isPdf = $derived(shown?.name.toLowerCase().endsWith('.pdf') ?? false);

	$effect(() => {
		const current = file;
		if (!current) return;
		shown = current;
		error = '';
		let made = '';
		let stale = false;
		api.attachments
			.preview(current.id)
			.then((blob) => {
				if (stale) return;
				made = URL.createObjectURL(blob);
				url = made;
			})
			.catch((e) => {
				if (!stale) error = e instanceof Error ? e.message : String(e);
			});
		return () => {
			stale = true;
			url = '';
			if (made) URL.revokeObjectURL(made);
		};
	});
</script>

<Dialog.Root
	bind:open={
		() => !!file,
		(open) => {
			if (!open) file = null;
		}
	}
>
	<Dialog.Portal>
		<Dialog.Overlay class="fixed inset-0 z-[55] bg-[rgb(10_14_26/0.55)]" />
		<Dialog.Content
			class="fixed inset-3 z-[56] flex flex-col overflow-hidden rounded-card border border-line bg-raised shadow-overlay outline-none sm:inset-x-[10vw] sm:inset-y-6"
		>
			<header class="flex items-center gap-2 border-b border-line px-4 py-2.5">
				<Dialog.Title class="min-w-0 flex-1 truncate font-semibold">{shown?.name}</Dialog.Title>
				<Dialog.Description class="sr-only">{$t('files.preview')}</Dialog.Description>
				{#if shown}
					<button
						type="button"
						class="btn-icon"
						onclick={() => shown && ondownload(shown)}
						aria-label={$t('files.download')}><Download size={17} /></button
					>
				{/if}
				<Dialog.Close class="btn-icon" aria-label={$t('common.close')}><X size={18} /></Dialog.Close
				>
			</header>
			<div class="flex min-h-0 flex-1 items-center justify-center bg-subtle">
				{#if error}
					<p role="alert" class="px-4 text-sm text-bad">{error}</p>
				{:else if !url}
					<p class="text-sm text-muted">{$t('files.loading')}</p>
				{:else if isPdf}
					<iframe src={url} title={shown?.name} class="h-full w-full border-0"></iframe>
				{:else}
					<img src={url} alt={shown?.name} class="max-h-full max-w-full object-contain" />
				{/if}
			</div>
		</Dialog.Content>
	</Dialog.Portal>
</Dialog.Root>
