<script lang="ts">
	import { onMount } from 'svelte';
	import { CalendarDays, ChevronLeft, ChevronRight, Paperclip } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type {
		Owner,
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
	let owner = $state('');
	let property = $state('');
	let owners = $state.raw<Owner[]>([]);
	let properties = $state.raw<Property[]>([]);
	let schedule = $state.raw<PaymentSchedule | null>(null);
	let error = $state('');
	let rent = $state.raw<RentDue | null>(null);

	const first = $derived(index(month) - (index(month) % 6));
	const months = $derived(Array.from({ length: 6 }, (_, i) => fromIndex(first + i)));

	let request = 0;
	async function load(start: number, only: string, byOwner: string) {
		const mine = ++request;
		// The API takes its window relative to the current month.
		const now = index(thisMonth);
		const params = new URLSearchParams({
			months_back: String(now - start),
			months: String(start + 6 - now)
		});
		if (only) params.set('property', only);
		if (byOwner) params.set('owner', byOwner);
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
		load(first, property, owner);
	});
	const reload = () => load(first, property, owner);

	onMount(async () => {
		[properties, owners] = await Promise.all([
			api.properties.list('page_size=1000').then((r) => r.results),
			api.owners.list('page_size=1000').then((r) => r.results)
		]);
	});

	/** Properties offered in the filter: those of the chosen owner. */
	const shownProperties = $derived(
		owner ? properties.filter((p) => String(p.owner) === owner) : properties
	);
	// Switching owner drops a property that is not theirs.
	$effect(() => {
		if (property && !shownProperties.some((p) => String(p.id) === property)) property = '';
	});

	const periodsOf = (unit: ScheduleUnit, at: string) => unit.periods.filter((p) => p.month === at);

	/** Units with something due in the chosen month, for the phone list. */
	const groups = $derived(
		(schedule?.properties ?? [])
			.map((p) => ({
				...p,
				due: p.units.flatMap((unit) => periodsOf(unit, month).map((period) => ({ unit, period })))
			}))
			.filter((p) => p.due.length)
	);
	/** One total per currency, never added together. */
	const sum = (pick: (p: SchedulePeriod) => string | null) => {
		const totals = new Map<string, number>();
		for (const { period } of groups.flatMap((g) => g.due)) {
			totals.set(period.currency, (totals.get(period.currency) ?? 0) + Number(pick(period) ?? 0));
		}
		return [...totals].map(([currency, total]) => formatCurrency(total, currency)).join(' · ');
	};

	function open(period: SchedulePeriod, unit: ScheduleUnit, prop: ScheduleProperty) {
		rent = {
			title: period.tenant_name,
			subtitle: `${prop.name} · ${unit.unit_name}`,
			lease_id: period.lease_id,
			period_start: period.period_start,
			period_end: period.period_end,
			invoice_id: period.invoice_id,
			amount: Number(period.amount),
			paid: Number(period.paid ?? 0),
			currency: period.currency
		};
	}

	const move = (by: number) => (month = fromIndex(index(month) + by));
</script>

<PageHeader title={$t('schedule.title')}>
	{#snippet actions()}
		{#if owners.length > 1}
			<Select
				class="!w-52 max-w-full"
				bind:value={owner}
				label={$t('schedule.selectOwner')}
				options={[
					{ value: '', label: $t('schedule.selectOwner') },
					...owners.map((o) => ({ value: String(o.id), label: o.display_name }))
				]}
			/>
		{/if}
		{#if shownProperties.length > 1 || property}
			<Select
				class="!w-56 max-w-full"
				bind:value={property}
				label={$t('schedule.selectProperty')}
				options={[
					{ value: '', label: $t('schedule.selectProperty') },
					...shownProperties.map((p) => ({ value: String(p.id), label: p.name }))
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
	<!-- Large screens: six months side by side, one row per unit -->
	<div class="card hidden overflow-x-auto md:block">
		<table class="w-full table-fixed text-sm" style="min-width: 52rem">
			<thead>
				<tr class="border-b border-line bg-subtle text-xs text-muted">
					<th class="w-40 px-4 py-2 text-left font-semibold">{$t('schedule.unit')}</th>
					{#each months as m}
						<th class="px-1 py-2 font-semibold capitalize {m === thisMonth ? 'text-accent' : ''}"
							>{formatMonth(m)}</th
						>
					{/each}
				</tr>
			</thead>
			{#each schedule.properties as prop (prop.id)}
				<tbody>
					<tr class="border-b border-line bg-subtle/60">
						<th colspan={7} class="px-4 py-2 text-left text-[13px] font-semibold">{prop.name}</th>
					</tr>
					{#each prop.units as unit (unit.unit_id)}
						<tr class="border-b border-line last:border-b-0">
							<th class="px-4 py-3 text-left align-top font-medium">
								<span class="block truncate">{unit.unit_name}</span>
							</th>
							{#each months as m}
								<td class="p-1 align-top">
									<div class="flex flex-col gap-1">
										{#each periodsOf(unit, m) as period (period.lease_id)}
											<button
												class="w-full rounded-control border px-2 py-1.5 text-left transition hover:shadow-button hover:brightness-95 {toneClasses[
													rentTone[period.status]
												]}"
												onclick={() => open(period, unit, prop)}
												aria-label="{period.tenant_name}, {formatMonth(m, 'long')}: {$t(
													`rent.status.${period.status}`
												)}"
											>
												<span class="flex items-center justify-between gap-1">
													<span class="truncate text-xs font-semibold"
														>{$t(`rent.status.${period.status}`)}</span
													>
													{#if period.has_files}
														<Paperclip
															size={12}
															class="shrink-0 opacity-70"
															aria-label={$t('files.title')}
														/>
													{/if}
												</span>
												<span class="block text-xs tabular-nums"
													>{formatNumber(period.amount ?? 0)}</span
												>
												<span class="mt-0.5 block truncate text-[11px] opacity-70"
													>{period.tenant_name}</span
												>
											</button>
										{:else}
											<span class="block py-3 text-center text-line">–</span>
										{/each}
									</div>
								</td>
							{/each}
						</tr>
					{/each}
				</tbody>
			{/each}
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
				{#each prop.due as { unit, period } (period.lease_id)}
					<li>
						<button class="row" onclick={() => open(period, unit, prop)}>
							<span class="min-w-0 flex-1">
								<span class="block truncate font-medium">{unit.unit_name}</span>
								<span class="block truncate text-[13px] text-muted">
									{period.tenant_name}
									{#if period.has_files}
										<Paperclip size={12} class="ml-1 inline" aria-label={$t('files.title')} />
									{/if}
								</span>
							</span>
							<span class="flex shrink-0 flex-col items-end gap-1">
								<span class="text-sm tabular-nums"
									>{formatCurrency(period.amount ?? 0, period.currency)}</span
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
