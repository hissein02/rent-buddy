<script lang="ts">
	import { t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import { api } from '$lib/api/client';

	let { userId }: { userId: number } = $props();

	let password = $state('');
	let error = $state('');

	async function reset() {
		error = '';
		try {
			await api.users.setPassword(userId, password);
			password = '';
			toast.success($t('users.passwordUpdated'));
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
	}
</script>

<section class="mt-8">
	<label class="mb-2 block text-[17px] font-semibold" for="reset-password"
		>{$t('users.resetPassword')}</label
	>
	<div class="flex gap-2">
		<input
			id="reset-password"
			class="input"
			type="password"
			autocomplete="new-password"
			bind:value={password}
			placeholder={$t('users.minimumChars')}
		/>
		<button type="button" class="btn-secondary" onclick={reset} disabled={password.length < 8}
			>{$t('common.reset')}</button
		>
	</div>
	{#if error}<p role="alert" class="mt-2 text-sm text-bad">{error}</p>{/if}
</section>
