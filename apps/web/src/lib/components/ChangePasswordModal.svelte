<script lang="ts">
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import Modal from './Modal.svelte';

	export let open = false;

	let current = '';
	let next = '';
	let repeat = '';
	let saving = false;
	let error = '';
	let done = false;

	$: mismatch = repeat !== '' && next !== repeat;

	function close() {
		open = false;
		current = next = repeat = error = '';
		done = false;
	}

	async function save() {
		if (next.length < 8 || next !== repeat || !current) return;
		saving = true;
		error = '';
		try {
			await api.changePassword(current, next);
			done = true;
		} catch (e) {
			error = e instanceof Error ? e.message : $t('common.somethingWentWrong');
		} finally {
			saving = false;
		}
	}
</script>

<Modal {open} title={$t('password.title')} on:close={close}>
	{#if done}
		<p class="text-sm text-green-800">{$t('password.done')}</p>
	{:else}
		<form id="password-form" class="space-y-3" on:submit|preventDefault={save}>
			<div>
				<label class="label" for="pw-current">{$t('password.current')}</label>
				<input id="pw-current" class="input" type="password" autocomplete="current-password" bind:value={current} required />
			</div>
			<div>
				<label class="label" for="pw-new">{$t('password.new')}</label>
				<input id="pw-new" class="input" type="password" autocomplete="new-password" bind:value={next} minlength="8" required />
				<p class="mt-1 text-xs text-gray-500">{$t('users.minimumChars')}</p>
			</div>
			<div>
				<label class="label" for="pw-repeat">{$t('password.repeat')}</label>
				<input id="pw-repeat" class="input" type="password" autocomplete="new-password" bind:value={repeat} required />
				{#if mismatch}<p class="mt-1 text-xs text-red-600">{$t('users.passwordMismatch')}</p>{/if}
			</div>
			{#if error}<p role="alert" class="text-sm text-red-600">{error}</p>{/if}
		</form>
	{/if}
	<svelte:fragment slot="footer">
		<div class="flex justify-end gap-3">
			<button class="btn-secondary" on:click={close}>{$t('common.close')}</button>
			{#if !done}
				<button class="btn-primary" type="submit" form="password-form" disabled={saving || next.length < 8 || next !== repeat || !current}>
					{saving ? $t('common.saving') : $t('password.title')}
				</button>
			{/if}
		</div>
	</svelte:fragment>
</Modal>
