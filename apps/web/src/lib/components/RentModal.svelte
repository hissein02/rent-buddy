<script lang="ts" context="module">
	export interface RentDue {
		title: string;
		lease_id?: number;
		period_start: string;
		invoice_id: number | null;
		amount: number;
		paid: number;
		currency: string;
	}
</script>

<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import { currentUser } from '$lib/stores/auth';
	import { formatCurrency, formatDate } from '$lib/utils/format';
	import Modal from './Modal.svelte';

	export let rent: RentDue | null = null;

	const dispatch = createEventDispatcher();
	const methods = ['cash', 'mobile_money', 'bank_transfer', 'check', 'other'];

	let amount = 0;
	let paymentDate = '';
	let method = 'cash';
	let saving = false;
	let error = '';

	$: if (rent) reset(rent);
	$: balance = rent ? rent.amount - rent.paid : 0;
	$: canWrite = !!$currentUser && $currentUser.role !== 'read_only';

	function reset(r: RentDue) {
		amount = r.amount - r.paid;
		paymentDate = new Date().toLocaleDateString('en-CA');
		error = '';
	}

	async function run(action: () => Promise<unknown>) {
		saving = true;
		error = '';
		try {
			await action();
			rent = null;
			dispatch('done');
		} catch (e) {
			error = e instanceof Error ? e.message : 'Error';
		} finally {
			saving = false;
		}
	}

	function markPaid() {
		if (!rent) return;
		const target = rent.invoice_id
			? { invoice_id: rent.invoice_id }
			: { lease_id: rent.lease_id, period_start: rent.period_start };
		run(() =>
			api.rent.markPaid({ ...target, amount, payment_date: paymentDate, payment_method: method })
		);
	}

	function undo() {
		const id = rent?.invoice_id;
		if (id && confirm($t('rent.undoConfirm'))) run(() => api.rent.undo(id));
	}
</script>

<Modal open={!!rent} title={rent?.title ?? ''} on:close={() => (rent = null)}>
	{#if rent}
		<dl class="grid grid-cols-2 gap-y-1 text-sm">
			<dt class="text-gray-500">{$t('rent.periodStart')}</dt>
			<dd class="text-right">{formatDate(rent.period_start)}</dd>
			<dt class="text-gray-500">{$t('rent.rent')}</dt>
			<dd class="text-right">{formatCurrency(rent.amount, rent.currency)}</dd>
			<dt class="text-gray-500">{$t('rent.received')}</dt>
			<dd class="text-right">{formatCurrency(rent.paid, rent.currency)}</dd>
		</dl>

		{#if balance > 0 && canWrite}
			<div class="mt-4 grid grid-cols-3 gap-2">
				<div>
					<label class="label" for="r-amount">{$t('rent.amount')}</label>
					<input id="r-amount" class="input" type="number" min="0" bind:value={amount} />
				</div>
				<div>
					<label class="label" for="r-date">{$t('rent.date')}</label>
					<input id="r-date" class="input" type="date" bind:value={paymentDate} />
				</div>
				<div>
					<label class="label" for="r-method">{$t('rent.method')}</label>
					<select id="r-method" class="input" bind:value={method}>
						{#each methods as m}<option value={m}>{$t(`rent.methods.${m}`)}</option>{/each}
					</select>
				</div>
			</div>
		{/if}
		{#if error}<p class="mt-3 text-sm text-red-600">{error}</p>{/if}
	{/if}

	<svelte:fragment slot="footer">
		<div class="flex justify-between gap-3">
			<div>
				{#if rent && rent.paid > 0 && canWrite}
					<button class="btn-danger-quiet" on:click={undo} disabled={saving}>{$t('rent.undo')}</button>
				{/if}
			</div>
			<div class="flex gap-3">
				<button class="btn-secondary" on:click={() => (rent = null)}>{$t('common.close')}</button>
				{#if balance > 0 && canWrite}
					<button class="btn-primary" on:click={markPaid} disabled={saving || !amount}>
						{$t('rent.markPaid')}
					</button>
				{/if}
			</div>
		</div>
	</svelte:fragment>
</Modal>
