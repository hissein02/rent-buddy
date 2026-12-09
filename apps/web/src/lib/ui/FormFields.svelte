<script lang="ts">
	import DateField from './DateField.svelte';
	import type { Field, FieldErrors, Values } from './forms';
	import NumberField from './NumberField.svelte';
	import Select from './Select.svelte';

	let {
		fields,
		values = $bindable(),
		errors = {},
		prefix = 'f'
	}: { fields: Field[]; values: Values; errors?: FieldErrors; prefix?: string } = $props();
</script>

<div class="grid grid-cols-2 gap-x-3 gap-y-4">
	{#each fields.filter((f) => !f.show || f.show(values)) as field (field.key)}
		{@const id = `${prefix}-${field.key}`}
		<div class={field.half ? 'col-span-1 min-w-0' : 'col-span-2 min-w-0'}>
			{#if field.type === 'toggle'}
				<label class="flex min-h-11 cursor-pointer items-center justify-between gap-3 sm:min-h-8">
					<span class="font-medium">
						{field.label}
						{#if field.hint}<span class="block text-[13px] font-normal text-muted"
								>{field.hint}</span
							>{/if}
					</span>
					<input
						{id}
						type="checkbox"
						class="switch"
						role="switch"
						bind:checked={values[field.key]}
					/>
				</label>
			{:else if field.type === 'checklist'}
				<fieldset>
					<legend class="label">{field.label}</legend>
					<div class="card rows overflow-hidden">
						{#each field.options ?? [] as option}
							<label
								class="flex min-h-11 items-center gap-3 px-4 py-2 {option.disabled
									? 'opacity-40'
									: 'cursor-pointer'}"
							>
								<input
									type="checkbox"
									value={option.value}
									bind:group={values[field.key]}
									disabled={option.disabled}
								/>
								{option.label}
							</label>
						{/each}
					</div>
				</fieldset>
			{:else}
				<label class="label" for={id}>{field.label}</label>
				{#if field.type === 'select'}
					<Select
						{id}
						bind:value={values[field.key]}
						options={field.optionsFor?.(values) ?? field.options ?? []}
						label={field.label}
						placeholder={field.placeholder}
						invalid={!!errors[field.key]}
					/>
				{:else if field.type === 'date'}
					<DateField
						{id}
						bind:value={values[field.key]}
						label={field.label}
						clearable={!field.required}
						unavailable={field.unavailable?.(values)}
						invalid={!!errors[field.key]}
					/>
				{:else if field.type === 'number'}
					<NumberField
						{id}
						bind:value={values[field.key]}
						invalid={!!errors[field.key]}
						decimals={field.decimals}
					/>
				{:else if field.type === 'textarea'}
					<textarea
						{id}
						class="input"
						rows="3"
						bind:value={values[field.key]}
						placeholder={field.placeholder}
					></textarea>
				{:else}
					<input
						{id}
						class="input"
						type={field.type ?? 'text'}
						autocomplete={field.type === 'password' ? 'new-password' : 'off'}
						value={values[field.key] ?? ''}
						oninput={(e) => (values[field.key] = e.currentTarget.value)}
						required={field.required}
						minlength={field.minlength}
						placeholder={field.placeholder}
						aria-invalid={!!errors[field.key]}
					/>
				{/if}
			{/if}
			{#if errors[field.key]}
				<p class="mt-1 text-[13px] text-bad">{errors[field.key]}</p>
			{:else if field.hint && field.type !== 'toggle'}
				<p class="mt-1 text-[13px] text-muted">{field.hint}</p>
			{/if}
		</div>
	{/each}
</div>

<style>
	.switch {
		appearance: none;
		width: 34px;
		height: 20px;
		border-radius: 999px;
		background: rgb(var(--fill));
		position: relative;
		flex-shrink: 0;
		cursor: pointer;
		transition: background 0.15s;
	}
	.switch::after {
		content: '';
		position: absolute;
		top: 2px;
		left: 2px;
		width: 16px;
		height: 16px;
		border-radius: 999px;
		background: #fff;
		box-shadow: 0 1px 3px rgb(0 0 0 / 0.3);
		transition: transform 0.15s;
	}
	.switch:checked {
		width: 34px;
		height: 20px;
		background: rgb(var(--chart));
	}
	.switch:checked::after {
		transform: translateX(14px);
	}
</style>
