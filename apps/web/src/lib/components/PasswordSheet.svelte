<script lang="ts">
	import { t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import { api } from '$lib/api/client';
	import Sheet from '$lib/ui/Sheet.svelte';

	let { open = $bindable(false) }: { open?: boolean } = $props();

	let current = $state('');
	let next = $state('');
	let repeat = $state('');
	let saving = $state(false);
	let error = $state('');

	const valid = $derived(!!current && next.length >= 8 && next === repeat);

	$effect(() => {
		if (!open) current = next = repeat = error = '';
	});

	async function save(event: SubmitEvent) {
		event.preventDefault();
		if (!valid) return;
		saving = true;
		error = '';
		try {
			await api.changePassword(current, next);
			open = false;
			toast.success($t('password.done'));
		} catch (e) {
			error = e instanceof Error ? e.message : $t('common.somethingWentWrong');
		} finally {
			saving = false;
		}
	}
</script>

<Sheet bind:open title={$t('password.title')}>
	<form id="password-form" class="space-y-4" onsubmit={save}>
		<div>
			<label class="label" for="pw-current">{$t('password.current')}</label>
			<input
				id="pw-current"
				class="input"
				type="password"
				autocomplete="current-password"
				bind:value={current}
			/>
		</div>
		<div>
			<label class="label" for="pw-new">{$t('password.new')}</label>
			<input
				id="pw-new"
				class="input"
				type="password"
				autocomplete="new-password"
				bind:value={next}
			/>
			<p class="mt-1 text-[13px] text-muted">{$t('users.minimumChars')}</p>
		</div>
		<div>
			<label class="label" for="pw-repeat">{$t('password.repeat')}</label>
			<input
				id="pw-repeat"
				class="input"
				type="password"
				autocomplete="new-password"
				bind:value={repeat}
			/>
			{#if repeat && next !== repeat}<p class="mt-1 text-[13px] text-bad">
					{$t('users.passwordMismatch')}
				</p>{/if}
		</div>
		{#if error}<p role="alert" class="text-sm text-bad">{error}</p>{/if}
	</form>
	{#snippet footer()}
		<button class="btn-secondary" onclick={() => (open = false)}>{$t('common.cancel')}</button>
		<button class="btn-primary" type="submit" form="password-form" disabled={saving || !valid}
			>{$t('common.save')}</button
		>
	{/snippet}
</Sheet>
