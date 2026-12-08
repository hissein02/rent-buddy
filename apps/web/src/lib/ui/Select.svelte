<script lang="ts">
	import { Command, Popover, Select } from 'bits-ui';
	import { Check, ChevronsUpDown, Search } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import type { Option } from './forms';

	/** A plain menu for short lists; with a search box once scanning gets slow. */
	let {
		value = $bindable(),
		options,
		label,
		placeholder = '',
		id,
		invalid = false,
		class: extra = ''
	}: {
		value: string | number | undefined;
		options: Option[];
		/** Accessible name, also used when there is no visible label. */
		label: string;
		placeholder?: string;
		id?: string;
		invalid?: boolean;
		class?: string;
	} = $props();

	const SEARCH_FROM = 8;

	let open = $state(false);
	const selected = $derived(options.find((o) => String(o.value) === String(value ?? '')));

	// The library speaks strings; give back the option's own type.
	function choose(key: string) {
		const option = options.find((o) => String(o.value) === key);
		if (option) value = option.value;
		open = false;
	}

	const matches = (_value: string, search: string, keywords?: string[]) =>
		(keywords ?? []).join(' ').toLowerCase().includes(search.toLowerCase()) ? 1 : 0;
</script>

{#snippet face()}
	<span class="min-w-0 flex-1 truncate text-left {selected ? '' : 'text-muted'}"
		>{selected?.label ?? placeholder}</span
	>
	<ChevronsUpDown size={14} class="shrink-0 text-muted" />
{/snippet}

{#if options.length < SEARCH_FROM}
	<Select.Root type="single" bind:open value={String(value ?? '')} onValueChange={choose}>
		<Select.Trigger
			{id}
			aria-label={label}
			aria-invalid={invalid}
			class="input flex items-center gap-2 {extra}"
		>
			{@render face()}
		</Select.Trigger>
		<Select.Portal>
			<Select.Content sideOffset={4} class="popover w-[var(--bits-select-anchor-width)] min-w-40">
				<Select.Viewport class="max-h-72 overflow-y-auto p-1">
					{#each options as option (option.value)}
						<Select.Item
							value={String(option.value)}
							label={option.label}
							disabled={option.disabled}
							class="option"
						>
							{#snippet children({ selected })}
								<span class="min-w-0 flex-1 truncate">{option.label}</span>
								{#if selected}<Check size={15} class="shrink-0 text-accent" />{/if}
							{/snippet}
						</Select.Item>
					{/each}
				</Select.Viewport>
			</Select.Content>
		</Select.Portal>
	</Select.Root>
{:else}
	<Popover.Root bind:open>
		<Popover.Trigger
			{id}
			aria-label={label}
			aria-invalid={invalid}
			class="input flex items-center gap-2 {extra}"
		>
			{@render face()}
		</Popover.Trigger>
		<Popover.Portal>
			<Popover.Content sideOffset={4} class="popover w-[var(--bits-popover-anchor-width)] min-w-56">
				<Command.Root filter={matches} {label}>
					<div class="flex items-center gap-2 border-b border-line px-3">
						<Search size={15} class="shrink-0 text-muted" />
						<Command.Input
							class="min-h-11 w-full bg-transparent text-base outline-none sm:min-h-9 sm:text-sm"
							placeholder={$t('common.search')}
						/>
					</div>
					<Command.List class="max-h-64 overflow-y-auto p-1">
						<Command.Viewport>
							<Command.Empty class="px-2 py-3 text-muted">{$t('common.noResults')}</Command.Empty>
							{#each options as option (option.value)}
								<Command.Item
									value={String(option.value)}
									keywords={[option.label]}
									disabled={option.disabled}
									onSelect={() => choose(String(option.value))}
									class="option"
								>
									<span class="min-w-0 flex-1 truncate">{option.label}</span>
									{#if option === selected}<Check size={15} class="shrink-0 text-accent" />{/if}
								</Command.Item>
							{/each}
						</Command.Viewport>
					</Command.List>
				</Command.Root>
			</Popover.Content>
		</Popover.Portal>
	</Popover.Root>
{/if}
