<script lang="ts">
	import { BarController, BarElement, CategoryScale, Chart, LinearScale, Tooltip } from 'chart.js';
	import { t } from 'svelte-i18n';
	import { resolvedTheme } from '$lib/preferences';
	import { formatCompact, formatCurrency, formatMonth } from '$lib/utils/format';

	Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip);

	let {
		months,
		currency
	}: { months: { month: string; expected: string; collected: string }[]; currency: string } =
		$props();

	let canvas: HTMLCanvasElement;

	// Redrawn when the theme changes: a canvas does not pick up new CSS colours.
	// One bar per month: what came in, with the rest of what was due stacked on it.
	$effect(() => {
		void $resolvedTheme;
		const css = getComputedStyle(document.documentElement);
		Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
		const color = (name: string) =>
			`rgb(${css.getPropertyValue(`--${name}`).trim().split(' ').join(',')})`;
		const bar = {
			maxBarThickness: 44,
			categoryPercentage: 0.8,
			barPercentage: 0.9,
			borderColor: color('surface'),
			stack: 'rent'
		};

		const chart = new Chart(canvas, {
			type: 'bar',
			data: {
				labels: months.map((m) => formatMonth(m.month)),
				datasets: [
					{
						...bar,
						label: $t('overview.collected'),
						data: months.map((m) => Number(m.collected)),
						backgroundColor: color('chart'),
						borderRadius: 3
					},
					{
						...bar,
						label: $t('overview.outstanding'),
						data: months.map((m) => Number(m.expected) - Number(m.collected)),
						backgroundColor: color('fill'),
						borderRadius: 3,
						borderWidth: { bottom: 2 }
					}
				]
			},
			options: {
				maintainAspectRatio: false,
				interaction: { mode: 'index', intersect: false },
				animation: { duration: 300 },
				plugins: {
					tooltip: {
						backgroundColor: color('raised'),
						titleColor: color('ink'),
						bodyColor: color('ink'),
						borderColor: color('line'),
						borderWidth: 1,
						padding: 10,
						callbacks: {
							label: (c) => ` ${c.dataset.label}: ${formatCurrency(c.parsed.y ?? 0, currency)}`
						}
					}
				},
				scales: {
					x: {
						stacked: true,
						grid: { display: false },
						border: { color: color('line') },
						ticks: {
							color: color('muted'),
							maxRotation: 0,
							autoSkip: false,
							// Initials when twelve short names would not fit.
							callback(index) {
								const label = this.getLabelForValue(Number(index));
								return this.chart.width < 520 ? label.charAt(0).toUpperCase() : label;
							}
						}
					},
					y: {
						stacked: true,
						border: { display: false },
						grid: { color: color('line') },
						ticks: { color: color('muted'), maxTicksLimit: 5, callback: (v) => formatCompact(v) }
					}
				}
			}
		});
		return () => chart.destroy();
	});
</script>

<div class="mb-3 flex gap-4 text-[13px] text-muted">
	<span class="flex items-center gap-1.5"
		><i class="h-2.5 w-2.5 rounded-sm bg-chart"></i>{$t('overview.collected')}</span
	>
	<span class="flex items-center gap-1.5"
		><i class="h-2.5 w-2.5 rounded-sm bg-fill"></i>{$t('overview.outstanding')}</span
	>
</div>
<div class="h-60 sm:h-72">
	<canvas bind:this={canvas} aria-hidden="true"></canvas>
</div>

<table class="sr-only">
	<caption>{$t('overview.rentByMonth')}</caption>
	<thead>
		<tr
			><th>{$t('common.date')}</th><th>{$t('overview.collected')}</th><th
				>{$t('overview.outstanding')}</th
			></tr
		>
	</thead>
	<tbody>
		{#each months as m}
			<tr>
				<th>{formatMonth(m.month, 'long')}</th>
				<td>{formatCurrency(m.collected, currency)}</td>
				<td>{formatCurrency(Number(m.expected) - Number(m.collected), currency)}</td>
			</tr>
		{/each}
	</tbody>
</table>
