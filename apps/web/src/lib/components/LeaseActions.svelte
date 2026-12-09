<script lang="ts">
	import { t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import { api } from '$lib/api/client';
	import type { Lease } from '$lib/api/types';
	import DateField from '$lib/ui/DateField.svelte';
	import { today } from '$lib/utils/format';

	let { lease, done }: { lease: Lease; done: () => Promise<void> } = $props();

	let ending = $state(false);
	let date = $state(today());
	let reason = $state('');
	let error = $state('');

	async function run(action: () => Promise<unknown>, message: string) {
		error = '';
		try {
			await action();
			toast.success(message);
			await done();
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
	}
</script>

{#if lease.status === 'draft'}
	<button
		type="button"
		class="btn-primary mt-4 w-full"
		onclick={() => run(() => api.leases.activate(lease.id), $t('leases.activated'))}
	>
		{$t('leases.activate')}
	</button>
{:else if lease.status === 'active'}
	{#if lease.end_date && lease.end_date <= today()}
		<p class="mt-4 text-sm text-muted">{$t('leases.reachedEnd')}</p>
		<button
			type="button"
			class="btn-primary mt-3 w-full"
			onclick={() => run(() => api.leases.expire(lease.id), $t('leases.expired'))}
		>
			{$t('leases.markExpired')}
		</button>
	{/if}
	{#if !ending}
		<button type="button" class="btn-secondary mt-4 w-full" onclick={() => (ending = true)}>
			{$t('ui.endLease')}
		</button>
	{:else}
		<div class="card mt-4 space-y-3 p-4">
			<div>
				<label class="label" for="end-date">{$t('leases.endDate')}</label>
				<DateField id="end-date" bind:value={date} label={$t('leases.endDate')} />
			</div>
			<div>
				<label class="label" for="end-reason">{$t('leases.terminateReason')}</label>
				<input id="end-reason" class="input" bind:value={reason} />
			</div>
			<div class="flex justify-end gap-2">
				<button type="button" class="btn-secondary" onclick={() => (ending = false)}
					>{$t('common.cancel')}</button
				>
				<button
					type="button"
					class="btn-danger"
					disabled={!reason.trim() || !date}
					onclick={() =>
						run(
							() =>
								api.leases.terminate(lease.id, { termination_date: date, reason: reason.trim() }),
							$t('leases.terminated')
						)}>{$t('ui.endLease')}</button
				>
			</div>
		</div>
	{/if}
{/if}
{#if error}<p role="alert" class="mt-2 text-sm text-bad">{error}</p>{/if}
