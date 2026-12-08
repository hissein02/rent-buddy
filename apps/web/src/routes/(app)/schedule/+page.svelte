<script lang="ts">
	import { onMount } from 'svelte';
	import { locale, t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import { toIntlLocale } from '$lib/i18n';
	import type {
		PaymentSchedule,
		Property,
		SchedulePeriod,
		ScheduleProperty,
		ScheduleUnit
	} from '$lib/api/types';
	import { formatCurrency } from '$lib/utils/format';
	import Spinner from '$lib/components/Spinner.svelte';
	import RentModal, { type RentDue } from '$lib/components/RentModal.svelte';

	const now = new Date();
	let year = now.getFullYear();
	let half: 0 | 1 = now.getMonth() < 6 ? 0 : 1;
	let propertyFilter = '';
	let propertyOptions: Property[] = [];
	let schedule: PaymentSchedule | null = null;
	let loading = true;
	let error = '';
	let selected: RentDue | null = null;

	$: months = Array.from(
		{ length: 6 },
		(_, i) => `${year}-${String(half * 6 + i + 1).padStart(2, '0')}`
	);
	const currentMonth = now.toLocaleDateString('en-CA').slice(0, 7);

	const colors: Record<string, string> = {
		paid: 'border-green-300 bg-green-50 text-green-800',
		partially_paid: 'border-amber-300 bg-amber-50 text-amber-800',
		overdue: 'border-red-300 bg-red-50 text-red-800',
		issued: 'border-blue-300 bg-blue-50 text-blue-800',
		future: 'border-gray-200 bg-white text-gray-500'
	};

	function monthLabel(month: string, lang: string | null | undefined) {
		return new Date(`${month}-01T00:00:00`).toLocaleDateString(toIntlLocale(lang ?? 'en'), {
			month: 'short',
			year: 'numeric'
		});
	}

	async function load() {
		error = '';
		// The API takes its window relative to the current month.
		const first = year * 12 + half * 6;
		const today = now.getFullYear() * 12 + now.getMonth();
		const params = new URLSearchParams({
			months_back: String(today - first),
			months: String(first + 6 - today)
		});
		if (propertyFilter) params.set('property', propertyFilter);
		try {
			schedule = await api.reports.schedule(params.toString());
		} catch (e) {
			error = e instanceof Error ? e.message : 'Error';
		} finally {
			loading = false;
		}
	}

	function shift(step: -1 | 1) {
		const index = year * 2 + half + step;
		year = Math.floor(index / 2);
		half = (index % 2) as 0 | 1;
		load();
	}

	function open(period: SchedulePeriod, unit: ScheduleUnit, prop: ScheduleProperty) {
		selected = {
			title: `${prop.name} · ${unit.unit_name} · ${unit.tenant_name}`,
			lease_id: unit.lease_id,
			period_start: period.period_start as string,
			invoice_id: period.invoice_id,
			amount: Number(period.amount),
			paid: Number(period.paid ?? 0),
			currency: unit.currency
		};
	}

	onMount(async () => {
		load();
		try {
			propertyOptions = (await api.properties.list('page_size=1000')).results;
		} catch {}
	});
</script>

<svelte:head><title>{$t('schedule.title')} – RealEstate</title></svelte:head>

<div class="space-y-5">
	<div class="px-6 py-5" style="background: #031927">
		<h1 class="text-xl font-bold tracking-tight text-white">{$t('schedule.title')}</h1>
		<p class="mt-0.5 text-sm" style="color: #9dd1f1">{$t('rent.scheduleHint')}</p>
	</div>

	<div class="flex flex-wrap items-center gap-3">
		<div class="flex items-center gap-1">
			<button class="btn-secondary btn-sm" on:click={() => shift(-1)} title={$t('schedule.prevPeriod')}>&#9664;</button>
			<span class="min-w-[180px] text-center text-sm font-semibold">
				{monthLabel(months[0], $locale)} – {monthLabel(months[5], $locale)}
			</span>
			<button class="btn-secondary btn-sm" on:click={() => shift(1)} title={$t('schedule.nextPeriod')}>&#9654;</button>
		</div>
		<select class="input w-52" bind:value={propertyFilter} on:change={load}>
			<option value="">{$t('schedule.selectProperty')}</option>
			{#each propertyOptions as p}<option value={p.id}>{p.name}</option>{/each}
		</select>
	</div>

	{#if error}<div class="text-sm text-red-600">{error}</div>{/if}

	{#if loading}
		<div class="flex justify-center py-12"><Spinner /></div>
	{:else if schedule}
		<div class="overflow-x-auto border border-gray-100 bg-white">
			<table class="w-full text-sm">
				<thead>
					<tr style="background: #031927; color: #9dd1f1">
						<th class="min-w-[200px] px-4 py-3 text-left text-xs font-semibold uppercase">
							{$t('schedule.unit')} / {$t('schedule.tenant')}
						</th>
						{#each months as month}
							<th
								class="min-w-[110px] px-2 py-3 text-center text-xs font-semibold"
								style={month === currentMonth ? 'background: #c8e0f4; color: #031927' : ''}
							>{monthLabel(month, $locale)}</th>
						{/each}
					</tr>
				</thead>
				<tbody>
					{#each schedule.properties as prop}
						<tr style="background: #eff6ff">
							<td class="px-4 py-2 font-semibold" colspan={months.length + 1}>{prop.name}</td>
						</tr>
						{#each prop.units as unit}
							<tr class="border-t border-gray-100">
								<td class="px-4 py-2.5">
									<div class="font-medium text-gray-900">{unit.unit_name}</div>
									<div class="text-xs text-gray-500">{unit.tenant_name}</div>
								</td>
								{#each months as month}
									{@const period = unit.periods.find((p) => p.month === month)}
									<td class="px-1 py-2 text-center">
										{#if period && period.status !== 'no_lease'}
											<button
												class="w-full border px-1.5 py-1 text-xs font-medium hover:ring-2 {colors[period.status]}"
												on:click={() => open(period, unit, prop)}
											>
												<div>{$t(`rent.status.${period.status}`)}</div>
												<div class="text-[10px] opacity-75">
													{formatCurrency(period.amount ?? 0, unit.currency)}
												</div>
											</button>
										{:else}
											<span class="text-gray-300">–</span>
										{/if}
									</td>
								{/each}
							</tr>
						{/each}
					{:else}
						<tr>
							<td colspan={months.length + 1} class="px-4 py-12 text-center text-gray-500">
								{$t('schedule.noUnits')}
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{/if}
</div>

<RentModal bind:rent={selected} on:done={load} />
