<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { locale, t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Branding } from '$lib/api/types';
	import Logo from '$lib/components/Logo.svelte';
	import { setLocale } from '$lib/i18n';
	import { applyPreferences, startPage } from '$lib/preferences';
	import { setUser } from '$lib/stores/auth';
	import FormFields from '$lib/ui/FormFields.svelte';
	import {
		missingRequired,
		readErrors,
		type Field,
		type FieldErrors,
		type Values
	} from '$lib/ui/forms';

	let brand = $state<Branding | null>(null);
	let ready = $state(false);
	let codeRequired = $state(false);
	let values = $state<Values>({
		first_name: '',
		last_name: '',
		username: '',
		email: '',
		password: '',
		repeat: '',
		code: ''
	});
	let errors = $state<FieldErrors>({});
	let error = $state('');
	let saving = $state(false);

	const fields = $derived<Field[]>([
		{ key: 'first_name', label: $t('users.firstName'), half: true },
		{ key: 'last_name', label: $t('users.lastName'), half: true },
		{ key: 'username', label: $t('users.username'), required: true },
		{ key: 'email', label: $t('common.email'), type: 'email' },
		{
			key: 'password',
			label: $t('users.password'),
			type: 'password',
			required: true,
			hint: $t('users.minimumChars')
		},
		{ key: 'repeat', label: $t('setup.repeat'), type: 'password', required: true },
		...(codeRequired
			? [
					{
						key: 'code',
						label: $t('setup.code'),
						required: true,
						hint: $t('setup.codeHint')
					} as Field
				]
			: [])
	]);

	onMount(async () => {
		try {
			const [status, branding] = await Promise.all([api.setupStatus(), api.branding()]);
			if (!status.needed) return goto('/login');
			codeRequired = status.code_required;
			brand = branding;
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
		}
		ready = true;
	});

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		error = '';
		errors = missingRequired(fields, values, $t('common.required'));
		if (!errors.repeat && values.password !== values.repeat)
			errors.repeat = $t('users.passwordMismatch');
		if (Object.keys(errors).length) return;
		saving = true;
		try {
			const { repeat, ...details } = $state.snapshot(values) as Values;
			await api.setup(details);
			// Keep the language chosen on this page for the new account.
			const user = await api.updateMe({ language: $locale === 'fr' ? 'fr' : 'en' });
			setUser(user);
			applyPreferences(user);
			goto(startPage());
		} catch (e) {
			const read = readErrors(e, fields);
			errors = read.fields;
			error = read.general;
		} finally {
			saving = false;
		}
	}
</script>

<svelte:head><title>{$t('setup.title')}</title></svelte:head>

<main class="flex min-h-dvh flex-col items-center justify-center px-4 py-10">
	<div class="w-full max-w-[27rem]">
		<div class="mb-5 flex justify-center">
			<Logo {brand} size={brand?.logo_url ? 'h-10' : 'h-20'} />
		</div>

		{#if ready}
			<div class="card px-6 py-7 !shadow-overlay sm:px-8">
				<h1 class="text-xl font-semibold">{$t('setup.title')}</h1>
				<p class="mb-5 mt-1 text-muted">{$t('setup.intro')}</p>
				<form onsubmit={submit} novalidate>
					<FormFields {fields} bind:values {errors} prefix="setup" />
					{#if error}
						<p
							role="alert"
							class="mt-4 rounded-control border border-bad/20 bg-bad/10 px-3 py-2 text-[13px] text-bad"
						>
							{error}
						</p>
					{/if}
					<button class="btn-primary mt-5 !min-h-11 w-full !text-sm" disabled={saving}>
						{saving ? $t('common.saving') : $t('setup.create')}
					</button>
				</form>
			</div>
		{/if}

		<button
			class="btn-plain mx-auto mt-6 flex"
			onclick={() => setLocale($locale === 'fr' ? 'en' : 'fr')}
		>
			{$locale === 'fr' ? 'English' : 'Français'}
		</button>
	</div>
</main>
