<script lang="ts">
	import { onMount } from 'svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { CurrencyAmount, DashboardKPI } from '$lib/api/types';
	import { formatCurrency, formatDate } from '$lib/utils/format';
	import Spinner from '$lib/components/Spinner.svelte';
	import RentModal, { type RentDue } from '$lib/components/RentModal.svelte';

	let data: DashboardKPI | null = null;
	let error = '';
	let selected: RentDue | null = null;

	async function load() {
		try {
			data = await api.reports.dashboard();
		} catch (e) {
			error = e instanceof Error ? e.message : 'Error';
		}
	}

	function money(rows: CurrencyAmount[]) {
		return rows.length
			? rows.map((r) => formatCurrency(r.amount, r.currency)).join(' · ')
			: formatCurrency(0, 'XAF');
	}

	function open(row: DashboardKPI['overdue'][number]) {
		selected = {
			title: `${row.property} · ${row.unit} · ${row.tenant}`,
			period_start: row.due_date,
			invoice_id: row.invoice_id,
			amount: Number(row.amount),
			paid: Number(row.paid),
			currency: row.currency
		};
	}

	onMount(load);
</script>

<svelte:head><title>{$t('nav.dashboard')} – RealEstate</title></svelte:head>

<div class="space-y-5">
	<div class="px-6 py-5" style="background: #031927">
		<h1 class="text-xl font-bold tracking-tight text-white">{$t('nav.dashboard')}</h1>
	</div>

	{#if error}<div class="text-sm text-red-600">{error}</div>{/if}

	{#if !data}
		{#if !error}<div class="flex justify-center py-12"><Spinner /></div>{/if}
	{:else}
		<div class="grid gap-4 md:grid-cols-3">
			<div class="card p-4">
				<p class="text-xs font-semibold uppercase text-gray-500">{$t('rent.collectedThisMonth')}</p>
				<p class="mt-1 text-2xl font-bold">{money(data.collected_this_month)}</p>
				<p class="text-xs text-gray-500">{$t('rent.outOf')} {money(data.expected_this_month)}</p>
			</div>
			<div class="card p-4">
				<p class="text-xs font-semibold uppercase text-gray-500">{$t('rent.status.overdue')}</p>
				<p class="mt-1 text-2xl font-bold text-red-700">{money(data.overdue_total)}</p>
			</div>
			<div class="card p-4">
				<p class="text-xs font-semibold uppercase text-gray-500">{$t('rent.occupancy')}</p>
				<p class="mt-1 text-2xl font-bold">{data.occupied_units} / {data.total_units}</p>
			</div>
		</div>

		<div class="card">
			<h2 class="border-b border-gray-200 px-4 py-3 text-sm font-semibold">{$t('rent.overdueList')}</h2>
			<ul class="divide-y divide-gray-100">
				{#each data.overdue as row (row.invoice_id)}
					<li>
						<button class="flex w-full justify-between gap-3 px-4 py-2.5 text-left text-sm hover:bg-gray-50" on:click={() => open(row)}>
							<span>{row.property} · {row.unit} · {row.tenant}</span>
							<span class="whitespace-nowrap">
								{formatDate(row.due_date)} ·
								<strong class="text-red-700">{formatCurrency(row.balance, row.currency)}</strong>
							</span>
						</button>
					</li>
				{:else}
					<li class="px-4 py-3 text-sm text-gray-400">{$t('rent.nothingOverdue')}</li>
				{/each}
			</ul>
		</div>

		{#if data.ending_soon.length}
			<div class="card">
				<h2 class="border-b border-gray-200 px-4 py-3 text-sm font-semibold">{$t('rent.endingSoon')}</h2>
				<ul class="divide-y divide-gray-100">
					{#each data.ending_soon as lease (lease.lease_id)}
						<li class="flex justify-between gap-3 px-4 py-2.5 text-sm">
							<span>{lease.property} · {lease.unit} · {lease.tenant}</span>
							<span>{formatDate(lease.end_date)}</span>
						</li>
					{/each}
				</ul>
			</div>
		{/if}
	{/if}
</div>

<RentModal bind:rent={selected} on:done={load} />
