<script lang="ts">
	import { untrack } from 'svelte';
	import { locale, t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import type { Preferences } from '$lib/api/types';
	import { api } from '$lib/api/client';
	import BrandingSettings from '$lib/components/BrandingSettings.svelte';
	import PasswordSheet from '$lib/components/PasswordSheet.svelte';
	import SettingsSection from '$lib/components/SettingsSection.svelte';
	import { savePreferences } from '$lib/preferences';
	import { CURRENCIES } from '$lib/utils/currencies';
	import { groupNumber } from '$lib/utils/numberInput';
	import { brand, currentUser, setUser } from '$lib/stores/auth';
	import { readErrors, type Field, type FieldErrors, type Values } from '$lib/ui/forms';
	import FormFields from '$lib/ui/FormFields.svelte';
	import PageHeader from '$lib/ui/PageHeader.svelte';
	import Segmented from '$lib/ui/Segmented.svelte';

	let profile = $state<Values>(
		untrack(() => ({
			first_name: $currentUser?.first_name ?? '',
			last_name: $currentUser?.last_name ?? '',
			email: $currentUser?.email ?? ''
		}))
	);
	let errors = $state<FieldErrors>({});
	let password = $state(false);

	const fields = $derived<Field[]>([
		{ key: 'first_name', label: $t('users.firstName'), half: true },
		{ key: 'last_name', label: $t('users.lastName'), half: true },
		{ key: 'email', label: $t('common.email'), type: 'email' }
	]);

	async function saveProfile(event: SubmitEvent) {
		event.preventDefault();
		errors = {};
		try {
			setUser(await api.updateMe($state.snapshot(profile)));
			toast.success($t('ui.saved'));
		} catch (e) {
			const read = readErrors(e, fields);
			errors = read.fields;
			if (read.general) toast.error(read.general);
		}
	}

	/** Each choice is saved to the account as soon as it is made. */
	async function choose(changes: Partial<Preferences>) {
		try {
			await savePreferences(changes);
		} catch (e) {
			toast.error(e instanceof Error ? e.message : String(e));
		}
	}
</script>

<PageHeader title={$t('nav.settings')} />

<div class="max-w-4xl">
	<SettingsSection
		title={$t('settings.profile')}
		hint="{$currentUser?.username} · {$t(`status.role.${$currentUser?.role}`)}"
	>
		<form onsubmit={saveProfile}>
			<FormFields {fields} bind:values={profile} {errors} prefix="me" />
			<div class="mt-4 flex justify-end">
				<button class="btn-primary">{$t('common.save')}</button>
			</div>
		</form>
	</SettingsSection>

	<SettingsSection title={$t('settings.display')} hint={$t('settings.displayHint')}>
		<div class="space-y-4">
			<div>
				<p class="label">{$t('settings.theme')}</p>
				<Segmented
					bind:value={
						() => $currentUser?.theme ?? 'light',
						(v) => choose({ theme: v as Preferences['theme'] })
					}
					label={$t('settings.theme')}
					options={['light', 'dark', 'system'].map((v) => ({
						value: v,
						label: $t(`settings.themes.${v}`)
					}))}
				/>
			</div>
			<div>
				<p class="label">{$t('settings.language')}</p>
				<Segmented
					bind:value={
						() => $locale ?? 'en', (v) => choose({ language: v as Preferences['language'] })
					}
					label={$t('settings.language')}
					options={[
						{ value: 'en', label: 'English' },
						{ value: 'fr', label: 'Français' }
					]}
				/>
			</div>
			<div>
				<p class="label">{$t('settings.numbers')}</p>
				<Segmented
					bind:value={
						() => $currentUser?.number_format ?? 'us',
						(v) => choose({ number_format: v as Preferences['number_format'] })
					}
					label={$t('settings.numbers')}
					options={(['us', 'fr'] as const).map((v) => ({
						value: v,
						label: `${$t(`settings.numberStyles.${v}`)} · ${groupNumber('1234567.89', v)}`
					}))}
				/>
			</div>
			<div>
				<p class="label">{$t('settings.currency')}</p>
				<Segmented
					bind:value={
						() => $currentUser?.default_currency ?? 'USD',
						(v) => choose({ default_currency: v as Preferences['default_currency'] })
					}
					label={$t('settings.currency')}
					options={CURRENCIES.map((c) => ({
						value: c.value,
						label: c.value === 'XAF' ? 'FCFA' : c.value
					}))}
				/>
				<p class="mt-1 text-[13px] text-muted">{$t('settings.currencyHint')}</p>
			</div>
			<div>
				<p class="label">{$t('settings.startPage')}</p>
				<Segmented
					bind:value={
						() => $currentUser?.start_page ?? 'dashboard',
						(v) => choose({ start_page: v as Preferences['start_page'] })
					}
					label={$t('settings.startPage')}
					options={[
						{ value: 'dashboard', label: $t('nav.dashboard') },
						{ value: 'schedule', label: $t('nav.schedule') }
					]}
				/>
			</div>
		</div>
	</SettingsSection>

	<SettingsSection title={$t('settings.security')} hint={$t('settings.securityHint')}>
		<button class="btn-secondary" onclick={() => (password = true)}>{$t('password.title')}</button>
	</SettingsSection>

	{#if $currentUser?.role === 'admin' && $brand}
		<SettingsSection title={$t('settings.organisation')} hint={$t('settings.organisationHint')}>
			<BrandingSettings />
		</SettingsSection>
	{/if}
</div>

<PasswordSheet bind:open={password} />
