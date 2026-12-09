<script lang="ts" module>
	export interface RentDue {
		title: string;
		subtitle: string;
		lease_id?: number;
		period_start: string;
		period_end: string;
		invoice_id: number | null;
		amount: number;
		paid: number;
		currency: string;
	}
</script>

<script lang="ts">
	import { t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import { api } from '$lib/api/client';
	import FilesPanel from '$lib/components/FilesPanel.svelte';
	import { confirmAction } from '$lib/ui/confirm.svelte';
	import DateField from '$lib/ui/DateField.svelte';
	import NumberField from '$lib/ui/NumberField.svelte';
	import Select from '$lib/ui/Select.svelte';
	import Sheet from '$lib/ui/Sheet.svelte';
	import { formatCurrency, formatDate, today } from '$lib/utils/format';

	let { rent = $bindable(null), ondone }: { rent?: RentDue | null; ondone: () => void } = $props();

	const methods = ['cash', 'mobile_money', 'bank_transfer', 'check', 'other'];

	let amount = $state('');
	let date = $state(today());
	let method = $state('cash');
	let notes = $state('');
	let pending = $state.raw<File[]>([]);
	let fileInput = $state<HTMLInputElement>();
	let saving = $state(false);
	let error = $state('');
	// Kept while the sheet animates out.
	let shown = $state.raw<RentDue | null>(null);

	const balance = $derived(shown ? shown.amount - shown.paid : 0);
	// Whether what is typed clears the rent, which the button then says.
	const settles = $derived(balance > 0 && Number(amount) >= balance);

	$effect(() => {
		if (!rent) return;
		shown = rent;
		amount = String(rent.amount - rent.paid);
		date = today();
		notes = '';
		pending = [];
		if (fileInput) fileInput.value = '';
		error = '';
	});

	async function run(action: () => Promise<unknown>, message: string) {
		saving = true;
		error = '';
		try {
			await action();
			rent = null;
			toast.success(message);
			ondone();
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		} finally {
			saving = false;
		}
	}

	function pay(event: SubmitEvent) {
		event.preventDefault();
		if (!shown || !(Number(amount) > 0)) return;
		const target = shown.invoice_id
			? { invoice_id: shown.invoice_id }
			: { lease_id: shown.lease_id, period_start: shown.period_start };
		run(async () => {
			const { invoice_id } = await api.rent.markPaid({
				...target,
				amount,
				payment_date: date,
				payment_method: method,
				notes: notes.trim()
			});
			// The payment is recorded either way; a refused file is reported, not fatal.
			for (const file of pending) {
				try {
					await api.attachments.upload(file, { invoice: invoice_id });
				} catch (e) {
					toast.error(`${file.name}: ${e instanceof Error ? e.message : String(e)}`);
				}
			}
		}, $t('ui.paymentRecorded'));
	}

	async function undo() {
		const id = shown?.invoice_id;
		if (!id) return;
		if (
			await confirmAction({
				title: $t('rent.undoConfirm'),
				message: $t('rent.undoMessage'),
				action: $t('rent.undo')
			})
		)
			run(() => api.rent.undo(id), $t('ui.paymentUndone'));
	}
</script>

<Sheet
	bind:open={
		() => !!rent,
		(open) => {
			if (!open) rent = null;
		}
	}
	title={shown?.title ?? ''}
	subtitle={shown?.subtitle ?? ''}
>
	{#if shown}
		<div class="mb-5 border-b border-line pb-4">
			<p class="text-[13px] text-muted">
				{balance > 0 ? $t('ui.leftToPay') : $t('rent.status.paid')}
			</p>
			<p class="text-[32px] font-bold leading-tight tracking-tight tabular-nums">
				{formatCurrency(balance > 0 ? balance : shown.paid, shown.currency)}
			</p>
			<p class="text-[13px] text-muted">
				{$t('rent.period')}
				{formatDate(shown.period_start)} – {formatDate(shown.period_end)}
				{#if shown.paid > 0 && balance > 0}
					· {formatCurrency(shown.paid, shown.currency)} {$t('rent.received').toLowerCase()}
				{/if}
			</p>
		</div>

		{#if balance > 0}
			<form id="payment-form" class="grid grid-cols-2 gap-3" onsubmit={pay}>
				<div class="col-span-2">
					<label class="label" for="pay-amount">{$t('rent.amount')}</label>
					<NumberField id="pay-amount" bind:value={amount} />
				</div>
				<div class="min-w-0">
					<label class="label" for="pay-date">{$t('rent.date')}</label>
					<DateField id="pay-date" bind:value={date} label={$t('rent.date')} />
				</div>
				<div class="min-w-0">
					<label class="label" for="pay-method">{$t('rent.method')}</label>
					<Select
						id="pay-method"
						bind:value={method}
						label={$t('rent.method')}
						options={methods.map((m) => ({ value: m, label: $t(`rent.methods.${m}`) }))}
					/>
				</div>
				<div class="col-span-2">
					<label class="label" for="pay-notes">
						{$t('common.notes')}
						<span class="font-normal text-muted">({$t('common.optional')})</span>
					</label>
					<textarea id="pay-notes" class="input" rows="2" maxlength="1000" bind:value={notes}
					></textarea>
				</div>
				<div class="col-span-2">
					<label class="label" for="pay-files">
						{$t('files.title')}
						<span class="font-normal text-muted">({$t('common.optional')})</span>
					</label>
					<input
						id="pay-files"
						bind:this={fileInput}
						type="file"
						multiple
						class="input !h-auto py-1.5"
						accept=".pdf,.png,.jpg,.jpeg,.webp,.heic,.heif,.doc,.docx,.xls,.xlsx,.csv,.txt"
						onchange={(e) => (pending = [...(e.currentTarget.files ?? [])])}
					/>
				</div>
			</form>
		{/if}
		{#if error}<p role="alert" class="mt-3 text-sm text-bad">{error}</p>{/if}
		{#if shown.invoice_id && shown.paid > 0}
			{#key shown.invoice_id}<FilesPanel
					of="invoice"
					id={shown.invoice_id}
					onchange={ondone}
				/>{/key}
		{/if}
		{#if shown.paid > 0}
			<button class="btn-danger-plain -ml-2 mt-6" onclick={undo} disabled={saving}>
				{$t('rent.undo')}
			</button>
		{/if}
	{/if}
	{#snippet footer()}
		<button class="btn-secondary" onclick={() => (rent = null)}>{$t('common.close')}</button>
		{#if balance > 0}
			<button
				class="btn-primary"
				type="submit"
				form="payment-form"
				disabled={saving || !(Number(amount) > 0) || !date}
			>
				<span class="flex flex-col items-center leading-tight">
					{$t('rent.record')}
					{#if settles}<span class="text-[11px] font-normal">{$t('rent.settles')}</span>{/if}
				</span>
			</button>
		{/if}
	{/snippet}
</Sheet>
