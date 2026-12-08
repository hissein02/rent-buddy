<script lang="ts">
	import { untrack } from 'svelte';
	import { t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import { api, mediaUrl } from '$lib/api/client';
	import Logo from '$lib/components/Logo.svelte';
	import { brand } from '$lib/stores/auth';

	let name = $state(untrack(() => $brand?.display_name ?? ''));
	let error = $state('');
	let busy = $state(false);

	async function run(action: () => Promise<unknown>) {
		busy = true;
		error = '';
		try {
			await action();
			brand.set(await api.branding());
			toast.success($t('ui.saved'));
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		} finally {
			busy = false;
		}
	}

	function rename(event: SubmitEvent) {
		event.preventDefault();
		run(() => api.company.update({ display_name: name.trim() }));
	}

	function upload(event: Event) {
		const input = event.currentTarget as HTMLInputElement;
		const file = input.files?.[0];
		input.value = '';
		if (file) run(() => api.company.uploadLogo(file));
	}
</script>

<form class="mb-4 flex items-end gap-2" onsubmit={rename}>
	<div class="min-w-0 flex-1">
		<label class="label" for="app-name">{$t('settings.appName')}</label>
		<input id="app-name" class="input" bind:value={name} maxlength="100" />
	</div>
	<button class="btn-secondary" disabled={busy || !name.trim()}>{$t('common.save')}</button>
</form>

<span class="label">{$t('settings.logo')}</span>
<div class="flex flex-wrap items-center gap-3">
	<span class="flex h-14 items-center rounded-control border border-line px-2">
		{#if $brand?.logo_url}
			<img src={mediaUrl($brand.logo_url)} alt="" class="h-10 w-auto max-w-[8rem] object-contain" />
		{:else}
			<Logo brand={null} size="h-10" />
		{/if}
	</span>
	<label class="btn-secondary cursor-pointer">
		{$t('common.upload')}
		<input
			type="file"
			class="sr-only"
			accept="image/png,image/jpeg,image/svg+xml"
			onchange={upload}
			disabled={busy}
		/>
	</label>
	{#if $brand?.logo_url}
		<button
			type="button"
			class="btn-danger-plain"
			onclick={() => run(api.company.deleteLogo)}
			disabled={busy}>{$t('common.remove')}</button
		>
	{/if}
</div>
{#if error}<p role="alert" class="mt-2 text-[13px] text-bad">{error}</p>{/if}
