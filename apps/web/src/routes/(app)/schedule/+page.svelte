<script lang="ts">
	import { onMount } from 'svelte';
	import { CalendarDays, ChevronLeft, ChevronRight } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type {
		PaymentSchedule,
		Property,
		SchedulePeriod,
		ScheduleProperty,
		ScheduleUnit
	} from '$lib/api/types';
	import PaymentSheet, { type RentDue } from '$lib/components/PaymentSheet.svelte';
	import Badge from '$lib/ui/Badge.svelte';
	import Empty from '$lib/ui/Empty.svelte';
	import PageHeader from '$lib/ui/PageHeader.svelte';
	import Select from '$lib/ui/Select.svelte';
	import Skeleton from '$lib/ui/Skeleton.svelte';
	import { rentTone, toneClasses } from '$lib/ui/tones';
	import { formatNumber, formatCurrency, formatMonth, today } from '$lib/utils/format';

	const thisMonth = today().slice(0, 7);
	const index = (month: string) => Number(month.slice(0, 4)) * 12 + Number(month.slice(5)) - 1;
	const fromIndex = (i: number) => `${Math.floor(i / 12)}-${String((i % 12) + 1).padStart(2, '0')}`;

	// `month` drives the phone view; the desktop grid shows its half year.
	let month = $state(thisMonth);
	let property = $state('');
	let properties = $state.raw<Property[]>([]);
	let schedule = $state.raw<PaymentSchedule | null>(null);
	let error = $state('');
	let rent = $state.raw<RentDue | null>(null);

	const first = $derived(index(month) - (index(month) % 6));
	const months = $derived(Array.from({ length: 6 }, (_, i) => fromIndex(first + i)));

	let request = 0;
	async function load(start: number, only: string) {
		const mine = ++request;
		// The API takes its window relative to the current month.
		const now = index(thisMonth);
		const params = new URLSearchParams({
			months_back: String(now - start),
			months: String(start + 6 - now)
		});
		if (only) params.set('property', only);
		try {
			const result = await api.reports.schedule(params.toString());
			if (mine !== request) return;
			schedule = result;
			error = '';
		} catch (e) {
			if (mine === request) error = e instanceof Error ? e.message : String(e);
		}
	}
	$effect(() => {
		load(first, property);
	});
	const reload = () => load(first, property);

	onMount(async () => (properties = (await api.properties.list('page_size=1000')).results));

	const periodOf = (unit: ScheduleUnit, at: string) =>
		unit.periods.find((p) => p.month === at && p.status !== 'no_lease');

	/** Units with something due in the chosen month, for the phone list. */
	const groups = $derived(
		(schedule?.properties ?? [])
			.map((p) => ({
				...p,
				due: p.units.flatMap((unit) => {
					const period = periodOf(unit, month);
					return period ? [{ unit, period }] : [];
				})
			}))
			.filter((p) => p.due.length)
	);
	/** One total per currency, never added together. */
	const sum = (pick: (p: SchedulePeriod) => string | null) => {
		const totals = new Map<string, number>();
		for (const { unit, period } of groups.flatMap((g) => g.due)) {
			totals.set(unit.currency, (totals.get(unit.currency) ?? 0) + Number(pick(period) ?? 0));
		}
		return [...totals].map(([currency, total]) => formatCurrency(total, currency)).join(' · ');
	};

	function open(period: SchedulePeriod, unit: ScheduleUnit, prop: ScheduleProperty) {
		rent = {
			title: unit.tenant_name,
			subtitle: `${prop.name} · ${unit.unit_name}`,
			lease_id: unit.lease_id,
			period_start: period.period_start as string,
			invoice_id: period.invoice_id,
			amount: Number(period.amount),
			paid: Number(period.paid ?? 0),
			currency: unit.currency
		};
	}

	const move = (by: number) => (month = fromIndex(index(month) + by));
</script>

<PageHeader title={$t('schedule.title')}>
	{#snippet actions()}
		{#if properties.length > 1}
			<Select
				class="!w-56"
				bind:value={property}
				label={$t('schedule.selectProperty')}
				options={[
					{ value: '', label: $t('schedule.selectProperty') },
					...properties.map((p) => ({ value: String(p.id), label: p.name }))
				]}
			/>
		{/if}
	{/snippet}
</PageHeader>

{#snippet stepper(label: string, step: number)}
	<div class="flex items-center gap-1">
		<button class="btn-icon" onclick={() => move(-step)} aria-label={$t('schedule.prevPeriod')}
			><ChevronLeft size={20} /></button
		>
		<p class="min-w-40 text-center font-semibold capitalize">{label}</p>
		<button class="btn-icon" onclick={() => move(step)} aria-label={$t('schedule.nextPeriod')}
			><ChevronRight size={20} /></button
		>
		{#if month !== thisMonth}
			<button class="btn-plain" onclick={() => (month = thisMonth)}>{$t('ui.today')}</button>
		{/if}
	</div>
{/snippet}

<div class="mb-4 hidden md:block">
	{@render stepper(
		`${formatMonth(months[0])} – ${formatMonth(months[5])} ${months[0].slice(0, 4)}`,
		6
	)}
</div>
<div class="mb-4 flex justify-center md:hidden">
	{@render stepper(formatMonth(month, 'long'), 1)}
</div>

{#if error}
	<div class="card">
		<Empty title={error}
			><button class="btn-secondary" onclick={reload}>{$t('common.retry')}</button></Empty
		>
	</div>
{:else if !schedule}
	<div class="card"><Skeleton /></div>
{:else if schedule.properties.length === 0}
	<div class="card">
		<Empty icon={CalendarDays} title={$t('overview.noSchedule')}>
			<a class="btn-primary" href="/leases">{$t('leases.addLease')}</a>
		</Empty>
	</div>
{:else}
	<!-- Large screens: six months side by side -->
	<div class="card hidden overflow-x-auto md:block">
		<table class="w-full table-fixed text-sm" style="min-width: 44rem">
			<thead>
				<tr class="border-b border-line bg-subtle text-xs text-muted">
					<th class="w-52 px-4 py-2 text-left font-semibold">{$t('schedule.unit')}</th>
					{#each months as m}
						<th class="px-1 py-2 font-semibold capitalize {m === thisMonth ? 'text-accent' : ''}"
							>{formatMonth(m)}</th
						>
					{/each}
				</tr>
			</thead>
			<tbody>
				{#each schedule.properties as prop (prop.id)}
					<tr class="border-t border-line">
						<th colspan={7} class="px-4 pb-1 pt-3 text-left text-[13px] font-semibold"
							>{prop.name}</th
						>
					</tr>
					{#each prop.units as unit (unit.lease_id)}
						<tr>
							<th class="px-4 py-1.5 text-left font-normal">
								<span class="block truncate font-medium">{unit.tenant_name}</span>
								<span class="block truncate text-[13px] text-muted">{unit.unit_name}</span>
							</th>
							{#each months as m}
								{@const period = periodOf(unit, m)}
								<td class="p-1 text-center">
									{#if period}
										<button
											class="w-full rounded border px-1 py-1 transition hover:shadow-button hover:brightness-95 {toneClasses[
												rentTone[period.status]
											]}"
											onclick={() => open(period, unit, prop)}
											aria-label="{unit.tenant_name}, {formatMonth(m, 'long')}: {$t(
												`rent.status.${period.status}`
											)}"
										>
											<span class="block truncate text-xs font-semibold"
												>{$t(`rent.status.${period.status}`)}</span
											>
											<span class="block text-xs tabular-nums opacity-80"
												>{formatNumber(period.amount ?? 0)}</span
											>
										</button>
									{:else}
										<span class="text-line">–</span>
									{/if}
								</td>
							{/each}
						</tr>
					{/each}
				{/each}
			</tbody>
		</table>
	</div>

	<!-- Phones: one month at a time -->
	<div class="md:hidden">
		{#if groups.length}
			<div class="card mb-5 grid grid-cols-2 divide-x divide-line">
				<p class="p-3">
					<span class="block text-[13px] text-muted">{$t('rent.received')}</span>
					<span class="text-lg font-semibold tabular-nums">{sum((p) => p.paid)}</span>
				</p>
				<p class="p-3">
					<span class="block text-[13px] text-muted">{$t('overview.due')}</span>
					<span class="text-lg font-semibold tabular-nums">{sum((p) => p.amount)}</span>
				</p>
			</div>
		{/if}
		{#each groups as prop (prop.id)}
			<h2 class="section-title !mb-2 px-1">{prop.name}</h2>
			<ul class="card rows mb-5 overflow-hidden">
				{#each prop.due as { unit, period } (unit.lease_id)}
					<li>
						<button class="row" onclick={() => open(period, unit, prop)}>
							<span class="min-w-0 flex-1">
								<span class="block truncate font-medium">{unit.tenant_name}</span>
								<span class="block truncate text-[13px] text-muted">{unit.unit_name}</span>
							</span>
							<span class="flex shrink-0 flex-col items-end gap-1">
								<span class="text-sm tabular-nums"
									>{formatCurrency(period.amount ?? 0, unit.currency)}</span
								>
								<Badge label={$t(`rent.status.${period.status}`)} tone={rentTone[period.status]} />
							</span>
							<ChevronRight size={16} class="shrink-0 text-muted/60" />
						</button>
					</li>
				{/each}
			</ul>
		{:else}
			<div class="card"><Empty icon={CalendarDays} title={$t('overview.nothingThisMonth')} /></div>
		{/each}
	</div>
{/if}

<PaymentSheet bind:rent ondone={reload} />
