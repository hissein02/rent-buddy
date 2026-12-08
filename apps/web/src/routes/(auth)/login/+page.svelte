<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { Eye, EyeOff } from '@lucide/svelte';
	import { locale, t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import Logo from '$lib/components/Logo.svelte';
	import PixelScene from '$lib/pixel/PixelScene.svelte';
	import { setLocale } from '$lib/i18n';
	import { applyPreferences, startPage } from '$lib/preferences';
	import { setUser } from '$lib/stores/auth';

	let username = $state('');
	let password = $state('');
	let remember = $state(false);
	let reveal = $state(false);
	let capsLock = $state(false);
	let loading = $state(false);
	let error = $state('');
	let brand = $state<{ display_name: string; logo_url: string | null } | null>(null);

	onMount(async () => {
		// A new installation has no account to sign in with yet.
		api.setupStatus().then(
			(status) => {
				if (status.needed) goto('/setup');
			},
			() => {}
		);
		try {
			brand = await api.branding();
		} catch {
			// Branding is decorative; the form stays usable without it.
		}
	});

	const trackCapsLock = (e: KeyboardEvent) =>
		(capsLock = e.getModifierState?.('CapsLock') ?? false);

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		if (!username || !password || loading) return;
		loading = true;
		error = '';
		try {
			await api.login(username, password, remember);
			const user = await api.me();
			setUser(user);
			applyPreferences(user);
			goto(startPage());
		} catch (e) {
			// Deliberately non-specific: never reveal whether the account exists.
			if ((e as { status?: number }).status === 401) error = $t('login.wrongCredentials');
			else error = e instanceof Error && e.message ? e.message : $t('login.error');
		} finally {
			loading = false;
		}
	}

	const name = $derived(brand?.display_name || $t('login.appName'));
</script>

<svelte:head><title>{name}</title></svelte:head>

<PixelScene />

<main class="relative flex min-h-dvh flex-col items-center justify-center px-4 py-10">
	<div class="w-full max-w-[25rem]">
		<div class="mb-5 flex justify-center">
			<Logo {brand} size={brand?.logo_url ? 'h-10' : 'h-20'} />
		</div>

		<div class="pixel-card bg-surface px-6 py-7 sm:px-8">
			<h1 class="mb-5 text-xl font-semibold">{$t('login.signInTitle')}</h1>
			<form onsubmit={submit} class="space-y-4">
				<div>
					<label class="label" for="username">{$t('login.username')}</label>
					<input
						id="username"
						class="input !min-h-11 !text-base"
						bind:value={username}
						autocomplete="username"
						autocapitalize="none"
						spellcheck="false"
						required
					/>
				</div>
				<div>
					<label class="label" for="password">{$t('login.password')}</label>
					<div class="relative">
						<input
							id="password"
							class="input !min-h-11 !pr-12 !text-base"
							type={reveal ? 'text' : 'password'}
							value={password}
							oninput={(e) => (password = e.currentTarget.value)}
							onkeyup={trackCapsLock}
							autocomplete="current-password"
							required
						/>
						<button
							type="button"
							class="btn-icon absolute right-1 top-1/2 -translate-y-1/2"
							onclick={() => (reveal = !reveal)}
							aria-label={$t(reveal ? 'login.hidePassword' : 'login.showPassword')}
						>
							{#if reveal}<EyeOff size={16} />{:else}<Eye size={16} />{/if}
						</button>
					</div>
					{#if capsLock}<p class="mt-1 text-[13px] text-warn">{$t('login.capsLock')}</p>{/if}
				</div>
				{#if error}<p
						role="alert"
						class="rounded-control border border-bad/20 bg-bad/10 px-3 py-2 text-[13px] text-bad"
					>
						{error}
					</p>{/if}
				<label class="flex min-h-8 items-center gap-2 text-[13px]">
					<input type="checkbox" bind:checked={remember} />{$t('login.rememberMe')}
				</label>
				<button class="btn-primary !min-h-11 w-full !text-sm" disabled={loading}>
					{loading ? $t('login.signingIn') : $t('common.signIn')}
				</button>
			</form>
		</div>

		<button
			class="btn-plain mx-auto mt-6 flex"
			onclick={() => setLocale($locale === 'fr' ? 'en' : 'fr')}
		>
			{$locale === 'fr' ? 'English' : 'Français'}
		</button>
	</div>
</main>

<style>
	/* A frame made of hard offsets leaves the corner pixel out, like a game window. */
	.pixel-card {
		--edge: rgb(var(--ink));
		margin: 0 4px;
		box-shadow:
			0 -4px 0 var(--edge),
			0 4px 0 var(--edge),
			-4px 0 0 var(--edge),
			4px 0 0 var(--edge);
	}
	.pixel-card :global(.input) {
		border-width: 2px;
		border-radius: 0;
		box-shadow: none;
	}
	.pixel-card :global(.input:focus) {
		border-color: rgb(var(--brand));
		outline: 2px solid rgb(var(--brand));
		outline-offset: 0;
	}
	.pixel-card :global(.btn-primary),
	.pixel-card :global(.btn-icon),
	.pixel-card [role='alert'] {
		border-radius: 0;
	}
	/* The button sits on a darker step and drops onto it when pressed. */
	.pixel-card :global(.btn-primary) {
		box-shadow: inset 0 -4px 0 rgb(0 0 0 / 0.28);
	}
	.pixel-card :global(.btn-primary:active) {
		box-shadow: inset 0 4px 0 rgb(0 0 0 / 0.28);
	}
</style>
