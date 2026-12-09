<script lang="ts">
	import { Banknote } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { RecordedPayment } from '$lib/api/types';
	import FilesPanel from '$lib/components/FilesPanel.svelte';
	import ResourcePage from '$lib/components/ResourcePage.svelte';
	import type { Field, Values } from '$lib/ui/forms';
	import type { Column, Compact } from '$lib/ui/table';
	import { formatCurrency, formatDate, formatMonth } from '$lib/utils/format';

	const methods = ['cash', 'mobile_money', 'bank_transfer', 'check', 'other'];

	const amount = (p: RecordedPayment) => formatCurrency(p.amount, p.currency);
	const method = (p: RecordedPayment) => $t(`rent.methods.${p.payment_method}`);
	const months = (p: RecordedPayment) =>
		p.periods.map((period) => formatMonth(period.start.slice(0, 7), 'long')).join(', ') || '–';

	const columns = $derived<Column<RecordedPayment>[]>([
		{
			id: 'date',
			header: $t('rent.date'),
			value: (p) => formatDate(p.payment_date),
			sort: 'payment_date',
			nowrap: true
		},
		{
			id: 'tenant',
			header: $t('leases.tenant'),
			value: (p) => p.tenant,
			attached: (p) => p.has_files
		},
		{ id: 'unit', header: $t('leases.unit'), value: (p) => `${p.property} · ${p.unit}` },
		{ id: 'month', header: $t('payments.rentFor'), value: months },
		{ id: 'method', header: $t('rent.method'), value: method },
		{
			id: 'amount',
			header: $t('rent.amount'),
			value: amount,
			sort: 'amount',
			align: 'right',
			nowrap: true
		}
	]);
	const compact = $derived<Compact<RecordedPayment>>({
		title: (p) => p.tenant,
		attached: (p) => p.has_files,
		subtitle: (p) => `${formatDate(p.payment_date)} · ${p.unit} · ${method(p)}`,
		trailing: amount
	});

	const fields = (p: RecordedPayment): Field[] => [
		...(p.max_amount === null
			? []
			: [
					{
						key: 'amount',
						label: $t('rent.amount'),
						type: 'number',
						required: true,
						hint: $t('payments.upTo', {
							values: { amount: formatCurrency(p.max_amount, p.currency) }
						})
					} as Field
				]),
		{ key: 'payment_date', label: $t('rent.date'), type: 'date', required: true, half: true },
		{
			key: 'payment_method',
			label: $t('rent.method'),
			type: 'select',
			half: true,
			options: methods.map((m) => ({ value: m, label: $t(`rent.methods.${m}`) }))
		},
		{ key: 'notes', label: $t('common.notes'), type: 'textarea' }
	];

	const toForm = (p: RecordedPayment): Values => ({
		...(p.max_amount === null ? {} : { amount: Number(p.amount) }),
		payment_date: p.payment_date,
		payment_method: p.payment_method,
		notes: p.notes
	});
</script>

<ResourcePage
	title={$t('nav.payments')}
	icon={Banknote}
	emptyText={$t('payments.none')}
	{columns}
	{compact}
	load={(params) => api.recordedPayments.list(params.toString())}
	editTitle={amount}
	editSubtitle={(p) => `${p.tenant} · ${p.property} · ${p.unit}`}
	editFields={fields}
	{toForm}
	update={(p, v) => api.recordedPayments.update(p.id, v)}
	remove={(p) => api.recordedPayments.delete(p.id)}
	removeMessage={(p) => $t('payments.deleteMessage', { values: { month: months(p) } })}
>
	{#snippet details(payment)}
		<dl class="card rows mb-4">
			<div class="flex justify-between gap-3 px-4 py-2.5">
				<dt class="text-muted">{$t('payments.rentFor')}</dt>
				<dd class="text-right capitalize">{months(payment)}</dd>
			</div>
			<div class="flex justify-between gap-3 px-4 py-2.5">
				<dt class="text-muted">{$t('rent.period')}</dt>
				<dd class="text-right">
					{#each payment.periods as period (period.start)}
						<span class="block">{formatDate(period.start)} – {formatDate(period.end)}</span>
					{/each}
				</dd>
			</div>
			<div class="flex justify-between gap-3 px-4 py-2.5">
				<dt class="text-muted">{$t('payments.recordedBy')}</dt>
				<dd class="text-right">
					{payment.recorded_by} · {formatDate(payment.created_at.slice(0, 10))}
				</dd>
			</div>
		</dl>
	{/snippet}
	{#snippet extra(payment, _done, refresh)}
		{#key payment.id}<FilesPanel of="payment" id={payment.id} onchange={refresh} />{/key}
	{/snippet}
</ResourcePage>
