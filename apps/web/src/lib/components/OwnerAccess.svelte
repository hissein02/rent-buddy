<script lang="ts">
	import { untrack } from 'svelte';
	import { t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import { api } from '$lib/api/client';
	import type { Owner } from '$lib/api/types';
	import { confirmAction } from '$lib/ui/confirm.svelte';

	let { owner }: { owner: Owner } = $props();

	let account = $state(untrack(() => owner.account_username ?? null));
	let username = $state(untrack(() => owner.account_username ?? ''));
	let password = $state('');
	let error = $state('');

	async function grant() {
		error = '';
		try {
			const saved = await api.owners.grantAccess(owner.id, { username, password });
			account = owner.account_username = saved.account_username ?? null;
			password = '';
			toast.success($t('access.saved'));
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
	}

	async function revoke() {
		if (!(await confirmAction({ title: $t('access.revokeConfirm'), action: $t('access.revoke') })))
			return;
		try {
			await api.owners.revokeAccess(owner.id);
			account = owner.account_username = null;
			username = password = '';
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
	}
</script>

<section class="mt-8">
	<h3 class="text-[17px] font-semibold">{$t('access.title')}</h3>
	<p class="mb-3 text-[13px] text-muted">{$t('access.hint')}</p>
	<div class="grid grid-cols-2 gap-3">
		<input
			class="input"
			bind:value={username}
			placeholder={$t('access.username')}
			aria-label={$t('access.username')}
			autocomplete="off"
		/>
		<input
			class="input"
			type="password"
			bind:value={password}
			placeholder={$t('access.password')}
			aria-label={$t('access.password')}
			autocomplete="new-password"
		/>
	</div>
	<div class="mt-3 flex flex-wrap gap-2">
		<button
			type="button"
			class="btn-secondary"
			onclick={grant}
			disabled={!username || password.length < 8}
		>
			{account ? $t('access.reset') : $t('access.give')}
		</button>
		{#if account}
			<button type="button" class="btn-danger-plain" onclick={revoke}>{$t('access.revoke')}</button>
		{/if}
	</div>
	{#if error}<p role="alert" class="mt-2 text-sm text-bad">{error}</p>{/if}
</section>
