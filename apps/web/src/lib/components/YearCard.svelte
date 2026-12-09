<script lang="ts">
	import { ChevronLeft, ChevronRight } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { get } from 'svelte/store';
	import { api } from '$lib/api/client';
	import type { YearlyRent } from '$lib/api/types';
	import { currentUser } from '$lib/stores/auth';
	import RentChart from '$lib/components/RentChart.svelte';
	import Segmented from '$lib/ui/Segmented.svelte';
	import Skeleton from '$lib/ui/Skeleton.svelte';
	import { formatCurrency } from '$lib/utils/format';

	/** One calendar year of rent: the total, and the months it is made of. */
	let { refresh = 0, filter = '' }: { refresh?: number; filter?: string } = $props();

	const thisYear = new Date().getFullYear();

	let year = $state(thisYear);
	let data = $state.raw<YearlyRent | null>(null);
	let currency = $state<string>(get(currentUser)?.default_currency ?? 'USD');
	let loading = $state(false);
	let error = $state('');

	let request = 0;
	async function load(wanted: number) {
		const mine = ++request;
		loading = true;
		try {
			const params = new URLSearchParams(filter);
			params.set('year', String(wanted));
			const result = await api.reports.yearly(params.toString());
			if (mine !== request) return;
			data = result;
			if (!result.series.some((s) => s.currency === currency)) currency = result.series[0].currency;
			error = '';
		} catch (e) {
			if (mine === request) error = e instanceof Error ? e.message : String(e);
		}
		if (mine === request) loading = false;
	}

	$effect(() => {
		void [refresh, filter];
		load(year);
	});

	const series = $derived(data?.series.find((s) => s.currency === currency));
	const share = $derived(
		series && Number(series.expected)
			? Math.floor((Number(series.collected) / Number(series.expected)) * 100)
			: 0
	);
</script>

<section class="card mt-4 p-4 sm:p-5">
	<div class="flex flex-wrap items-start justify-between gap-3">
		<div class="min-w-0" aria-live="polite">
			<h2 class="text-[13px] font-medium text-muted">
				{data && data.year !== thisYear
					? $t('overview.collectedIn', { values: { year: String(data.year) } })
					: $t('overview.collectedThisYear')}
			</h2>
			{#if series}
				<p class="mt-1 text-3xl font-semibold tracking-tight tabular-nums">
					{formatCurrency(series.collected, series.currency)}
				</p>
				<p class="text-[13px] text-muted">
					{#if Number(series.expected)}
						{$t('overview.ofDue', {
							values: { amount: formatCurrency(series.expected, series.currency), share }
						})}
					{:else}
						{$t('overview.noRentThatYear')}
					{/if}
				</p>
			{/if}
		</div>

		<div class="flex flex-wrap items-center gap-2">
			{#if data && data.series.length > 1}
				<Segmented
					bind:value={currency}
					label={$t('common.currency')}
					options={data.series.map((s) => ({ value: s.currency, label: s.currency }))}
				/>
			{/if}
			<div
				class="flex items-center rounded-control border border-line bg-surface shadow-button"
				role="group"
				aria-label={$t('overview.year')}
			>
				<button
					class="btn-icon"
					onclick={() => year--}
					disabled={!data || year <= data.first_year}
					aria-label={$t('overview.previousYear')}
				>
					<ChevronLeft size={16} />
				</button>
				<span class="min-w-14 text-center font-semibold tabular-nums">{year}</span>
				<button
					class="btn-icon"
					onclick={() => year++}
					disabled={!data || year >= data.last_year}
					aria-label={$t('overview.nextYear')}
				>
					<ChevronRight size={16} />
				</button>
			</div>
		</div>
	</div>

	{#if error}
		<p role="alert" class="mt-4 text-bad">
			{error} <button class="btn-plain" onclick={() => load(year)}>{$t('common.retry')}</button>
		</p>
	{:else if series}
		<!-- The old bars stay, dimmed, until the next year arrives: no flash, no jump. -->
		<div class="mt-5 transition-opacity {loading ? 'opacity-50' : ''}">
			<RentChart months={series.months} currency={series.currency} />
		</div>
	{:else}
		<div class="mt-4"><Skeleton rows={4} /></div>
	{/if}
</section>
