<script lang="ts">
	import { parseDate, today, getLocalTimeZone, type DateValue } from '@internationalized/date';
	import { DatePicker } from 'bits-ui';
	import {
		CalendarDays,
		ChevronLeft,
		ChevronRight,
		ChevronsLeft,
		ChevronsRight
	} from '@lucide/svelte';
	import { locale, t } from 'svelte-i18n';

	/** Type the date or pick it. `value` is YYYY-MM-DD, or '' when empty. */
	let {
		value = $bindable(),
		label,
		id,
		clearable = false,
		invalid = false,
		unavailable
	}: {
		value: string;
		label: string;
		id?: string;
		clearable?: boolean;
		invalid?: boolean;
		/** Dates that are greyed out and cannot be picked. */
		unavailable?: (date: string) => boolean;
	} = $props();

	let open = $state(false);
	const now = today(getLocalTimeZone());
	const parsed = $derived(value ? parseDate(value) : undefined);
	// The month on screen, which may differ from the chosen date.
	let shown = $state<DateValue>(now);
	$effect(() => {
		if (parsed) shown = parsed;
	});

	const intl = $derived($locale === 'fr' ? 'fr-FR' : 'en-GB');

	function pick(date: DateValue | undefined) {
		value = date ? date.toString() : '';
	}
</script>

<DatePicker.Root
	bind:open
	bind:placeholder={shown}
	value={parsed}
	onValueChange={pick}
	locale={intl}
	weekStartsOn={1}
	isDateUnavailable={unavailable ? (date) => unavailable(date.toString()) : undefined}
	weekdayFormat="short"
	granularity="day"
	fixedWeeks
	closeOnDateSelect
>
	<DatePicker.Input
		{id}
		aria-label={label}
		aria-invalid={invalid}
		class="input flex items-center gap-0.5 !pr-1"
	>
		{#snippet children({ segments })}
			{#each segments as segment, i (segment.part + i)}
				{#if segment.part === 'literal'}
					<DatePicker.Segment part="literal" class="text-muted">{segment.value}</DatePicker.Segment>
				{:else}
					<DatePicker.Segment
						part={segment.part}
						class="rounded px-0.5 tabular-nums outline-none focus:bg-brand focus:text-on-brand data-[placeholder]:text-muted"
					>
						{segment.value}
					</DatePicker.Segment>
				{/if}
			{/each}
			<DatePicker.Trigger
				class="btn-icon !h-9 !w-9 ml-auto sm:!h-7 sm:!w-7"
				aria-label={$t('date.openCalendar')}
			>
				<CalendarDays size={16} />
			</DatePicker.Trigger>
		{/snippet}
	</DatePicker.Input>

	<DatePicker.Portal>
		<DatePicker.Content sideOffset={4} class="popover w-[19rem] max-w-[calc(100vw-1.5rem)] p-3">
			<DatePicker.Calendar>
				{#snippet children({ months, weekdays })}
					<DatePicker.Header class="mb-2 flex items-center">
						<button
							type="button"
							class="btn-icon !h-9 !w-8"
							onclick={() => (shown = shown.subtract({ years: 1 }))}
							aria-label={$t('overview.previousYear')}
						>
							<ChevronsLeft size={15} />
						</button>
						<DatePicker.PrevButton class="btn-icon !h-9 !w-8" aria-label={$t('date.previousMonth')}
							><ChevronLeft size={15} /></DatePicker.PrevButton
						>
						<DatePicker.Heading class="flex-1 text-center font-semibold capitalize" />
						<DatePicker.NextButton class="btn-icon !h-9 !w-8" aria-label={$t('date.nextMonth')}
							><ChevronRight size={15} /></DatePicker.NextButton
						>
						<button
							type="button"
							class="btn-icon !h-9 !w-8"
							onclick={() => (shown = shown.add({ years: 1 }))}
							aria-label={$t('overview.nextYear')}
						>
							<ChevronsRight size={15} />
						</button>
					</DatePicker.Header>
					{#each months as month (month.value.toString())}
						<DatePicker.Grid class="w-full border-collapse">
							<DatePicker.GridHead>
								<DatePicker.GridRow class="grid grid-cols-7">
									{#each weekdays as day}
										<DatePicker.HeadCell
											class="py-1 text-center text-xs font-medium capitalize text-muted"
											>{day.slice(0, 2)}</DatePicker.HeadCell
										>
									{/each}
								</DatePicker.GridRow>
							</DatePicker.GridHead>
							<DatePicker.GridBody>
								{#each month.weeks as week}
									<DatePicker.GridRow class="grid grid-cols-7">
										{#each week as date}
											<DatePicker.Cell {date} month={month.value} class="flex justify-center py-px">
												<DatePicker.Day
													class="flex h-9 w-9 cursor-pointer items-center justify-center rounded-control tabular-nums outline-none hover:bg-fill focus-visible:ring-2 focus-visible:ring-accent data-[outside-month]:text-muted/50 data-[unavailable]:cursor-not-allowed data-[unavailable]:bg-fill/60 data-[unavailable]:text-muted/40 data-[unavailable]:line-through data-[unavailable]:hover:bg-fill/60 data-[selected]:bg-brand data-[selected]:font-semibold data-[selected]:text-on-brand data-[today]:font-bold data-[today]:text-accent data-[selected]:data-[today]:text-on-brand"
												/>
											</DatePicker.Cell>
										{/each}
									</DatePicker.GridRow>
								{/each}
							</DatePicker.GridBody>
						</DatePicker.Grid>
					{/each}
				{/snippet}
			</DatePicker.Calendar>
			<div class="mt-2 flex justify-between border-t border-line pt-2">
				<button
					type="button"
					class="btn-plain"
					onclick={() => {
						pick(now);
						open = false;
					}}>{$t('ui.today')}</button
				>
				{#if clearable && value}
					<button
						type="button"
						class="btn-plain !text-muted"
						onclick={() => {
							pick(undefined);
							open = false;
						}}>{$t('common.clear')}</button
					>
				{/if}
			</div>
		</DatePicker.Content>
	</DatePicker.Portal>
</DatePicker.Root>
