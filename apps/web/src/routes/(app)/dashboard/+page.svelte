<script lang="ts">
	import { onMount } from 'svelte';
	import { ChevronRight } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { CurrencyAmount, DashboardKPI } from '$lib/api/types';
	import { currentUser } from '$lib/stores/auth';
	import PaymentSheet, { type RentDue } from '$lib/components/PaymentSheet.svelte';
	import YearCard from '$lib/components/YearCard.svelte';
	import Empty from '$lib/ui/Empty.svelte';
	import PageHeader from '$lib/ui/PageHeader.svelte';
	import Skeleton from '$lib/ui/Skeleton.svelte';
	import { formatCurrency, formatDate, lateness } from '$lib/utils/format';

	let data = $state.raw<DashboardKPI | null>(null);
	let error = $state('');
	let changes = $state(0);
	let rent = $state.raw<RentDue | null>(null);

	async function load() {
		try {
			data = await api.reports.dashboard();
			error = '';
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
	}
	onMount(load);

	const money = (rows: CurrencyAmount[]) =>
		rows.length
			? rows.map((r) => formatCurrency(r.amount, r.currency)).join(' · ')
			: formatCurrency(0, $currentUser?.default_currency ?? 'USD');

	// The progress bar follows the main currency of the month.
	const main = $derived(data?.expected_this_month[0]?.currency);
	const total = (rows: CurrencyAmount[]) =>
		Number(rows.find((r) => r.currency === main)?.amount ?? 0);
	const share = $derived(
		data && total(data.expected_this_month)
			? Math.floor((total(data.collected_this_month) / total(data.expected_this_month)) * 100)
			: 0
	);
	const occupancy = $derived(
		data?.total_units ? Math.floor((data.occupied_units / data.total_units) * 100) : 0
	);

	// How long the oldest unpaid rent has been late. Not a count of payments: one
	// payment can cover several months.
	function late(due: string) {
		const { unit, count } = lateness(due);
		return $t(`overview.late.${unit}`, { values: { count, date: formatDate(due) } });
	}

	// One line per tenant rather than one per unpaid month; oldest debt first.
	const debts = $derived.by(() => {
		const byLease = new Map<number, { rows: DashboardKPI['overdue']; balance: number }>();
		for (const row of data?.overdue ?? []) {
			const entry = byLease.get(row.lease_id) ?? { rows: [], balance: 0 };
			entry.rows.push(row);
			entry.balance += Number(row.balance);
			byLease.set(row.lease_id, entry);
		}
		return [...byLease.values()];
	});

	/** Payments go to the oldest unpaid month. */
	function pay(row: DashboardKPI['overdue'][number]) {
		rent = {
			title: row.tenant,
			subtitle: `${row.property} · ${row.unit}`,
			period_start: row.period_start,
			period_end: row.period_end,
			invoice_id: row.invoice_id,
			amount: Number(row.amount),
			paid: Number(row.paid),
			currency: row.currency
		};
	}
</script>

<PageHeader title={$t('nav.dashboard')} />

{#if error}
	<div class="card">
		<Empty title={error}
			><button class="btn-secondary" onclick={load}>{$t('common.retry')}</button></Empty
		>
	</div>
{:else if !data}
	<div class="card"><Skeleton rows={6} /></div>
{:else}
	{#snippet meter(value: number, label: string)}
		<div
			class="mt-3 h-1 overflow-hidden rounded-full bg-fill"
			role="progressbar"
			aria-valuenow={value}
			aria-valuemin="0"
			aria-valuemax="100"
			aria-label={label}
		>
			<div class="h-full rounded-full bg-chart" style="width: {value}%"></div>
		</div>
	{/snippet}

	<div class="card grid divide-y divide-line sm:grid-cols-3 sm:divide-x sm:divide-y-0">
		<section class="p-4">
			<h2 class="text-[13px] font-medium text-muted">{$t('rent.collectedThisMonth')}</h2>
			<p class="mt-1 text-2xl font-semibold tracking-tight tabular-nums">
				{money(data.collected_this_month)}
			</p>
			<p class="text-[13px] text-muted">{$t('rent.outOf')} {money(data.expected_this_month)}</p>
			{@render meter(share, $t('rent.collectedThisMonth'))}
		</section>
		<section class="p-4">
			<h2 class="text-[13px] font-medium text-muted">{$t('rent.status.overdue')}</h2>
			<p
				class="mt-1 text-2xl font-semibold tracking-tight tabular-nums {data.overdue.length
					? 'text-bad'
					: ''}"
			>
				{money(data.overdue_total)}
			</p>
			<p class="text-[13px] text-muted">
				{$t('overview.payments', { values: { count: data.overdue.length } })}
			</p>
		</section>
		<section class="p-4">
			<h2 class="text-[13px] font-medium text-muted">{$t('rent.occupancy')}</h2>
			<p class="mt-1 text-2xl font-semibold tracking-tight tabular-nums">
				{data.occupied_units}<span class="text-muted"> / {data.total_units}</span>
			</p>
			<p class="text-[13px] text-muted">
				{$t('overview.vacant', { values: { count: data.total_units - data.occupied_units } })}
			</p>
			{@render meter(occupancy, $t('rent.occupancy'))}
		</section>
	</div>

	<YearCard refresh={changes} />

	<div class="mt-6 grid gap-6 lg:grid-cols-2">
		<section class="min-w-0">
			<h2 class="section-title">{$t('rent.overdueList')}</h2>
			<ul class="card rows overflow-hidden">
				{#each debts as debt (debt.rows[0].lease_id)}
					{@const oldest = debt.rows[0]}
					<li>
						<button class="row" onclick={() => pay(oldest)}>
							<span class="min-w-0 flex-1">
								<span class="block truncate font-medium">{oldest.tenant}</span>
								<span class="block truncate text-[13px] text-muted"
									>{oldest.unit} · {oldest.property}</span
								>
							</span>
							<span class="shrink-0 text-right">
								<span class="block font-medium tabular-nums text-bad"
									>{formatCurrency(debt.balance, oldest.currency)}</span
								>
								<span class="block text-[13px] text-muted">{late(oldest.due_date)}</span>
							</span>
							<ChevronRight size={16} class="shrink-0 text-muted/60" />
						</button>
					</li>
				{:else}
					<li class="px-5 py-4 text-muted">{$t('rent.nothingOverdue')}</li>
				{/each}
			</ul>
		</section>
		<section class="min-w-0">
			<h2 class="section-title">{$t('rent.endingSoon')}</h2>
			<ul class="card rows overflow-hidden">
				{#each data.ending_soon as lease (lease.lease_id)}
					<li class="flex items-center gap-3 px-5 py-3">
						<span class="min-w-0 flex-1">
							<span class="block truncate font-medium">{lease.tenant}</span>
							<span class="block truncate text-[13px] text-muted"
								>{lease.unit} · {lease.property}</span
							>
						</span>
						<span class="shrink-0 text-sm text-muted">{formatDate(lease.end_date)}</span>
					</li>
				{:else}
					<li class="px-5 py-4 text-muted">{$t('overview.noneEnding')}</li>
				{/each}
			</ul>
		</section>
	</div>
{/if}

<PaymentSheet
	bind:rent
	ondone={() => {
		changes++;
		load();
	}}
/>
