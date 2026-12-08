<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import {
		Banknote,
		Building2,
		CalendarDays,
		ChartColumn,
		DoorOpen,
		Ellipsis,
		FileText,
		ChevronsUpDown,
		LogOut,
		Settings,
		ShieldCheck,
		UserRound,
		Users
	} from '@lucide/svelte';
	import { DropdownMenu } from 'bits-ui';
	import { locale, t } from 'svelte-i18n';
	import { Toaster } from 'svelte-sonner';
	import { api } from '$lib/api/client';
	import Logo from '$lib/components/Logo.svelte';
	import { applyPreferences } from '$lib/preferences';
	import { numberStyle } from '$lib/utils/format';
	import { brand, currentUser, setUser } from '$lib/stores/auth';
	import ConfirmDialog from '$lib/ui/ConfirmDialog.svelte';
	import Sheet from '$lib/ui/Sheet.svelte';

	let { children }: { children: Snippet } = $props();

	let more = $state(false);

	onMount(async () => {
		try {
			const [user, company] = await Promise.all([api.me(), api.branding()]);
			setUser(user);
			applyPreferences(user);
			brand.set(company);
		} catch {
			goto('/login');
		}
	});

	async function logout() {
		try {
			await api.logout();
		} catch {
			// Signing out locally is what matters.
		}
		setUser(null);
		goto('/login');
	}

	const main = [
		{ href: '/dashboard', key: 'nav.dashboard', icon: ChartColumn },
		{ href: '/schedule', key: 'nav.schedule', icon: CalendarDays },
		{ href: '/payments', key: 'nav.payments', icon: Banknote }
	];
	const records = [
		{ href: '/properties', key: 'nav.properties', icon: Building2 },
		{ href: '/units', key: 'nav.units', icon: DoorOpen },
		{ href: '/tenants', key: 'nav.tenants', icon: Users },
		{ href: '/leases', key: 'nav.leases', icon: FileText },
		{ href: '/owners', key: 'nav.owners', icon: UserRound }
	];
	const isAdmin = $derived($currentUser?.role === 'admin');
	// The phone tab bar holds the daily screens; the records live behind "More".
	const tabs = main;

	const path = $derived(page.url.pathname);
	const name = $derived(
		[$currentUser?.first_name, $currentUser?.last_name].filter(Boolean).join(' ') ||
			$currentUser?.username ||
			''
	);
</script>

<aside
	class="fixed inset-y-0 left-0 hidden w-56 flex-col border-r border-line bg-surface px-3 py-4 lg:flex"
>
	<a href="/dashboard" class="flex min-w-0 items-center px-2 pb-5">
		<Logo brand={$brand} size="h-11" />
	</a>
	<nav class="space-y-4 overflow-y-auto">
		{#each [main, records] as group}
			<ul class="space-y-0.5">
				{#each group as item}
					{@const active = path.startsWith(item.href)}
					<li>
						<a
							href={item.href}
							aria-current={active ? 'page' : undefined}
							class="flex items-center gap-2.5 rounded-control px-2 py-1.5 font-medium transition-colors
								{active ? 'bg-fill text-accent' : 'text-muted hover:bg-fill/60 hover:text-ink'}"
						>
							<item.icon size={16} />
							{$t(item.key)}
						</a>
					</li>
				{/each}
			</ul>
		{/each}
	</nav>
	<div class="mt-auto border-t border-line pt-2">
		<DropdownMenu.Root>
			<DropdownMenu.Trigger
				class="flex w-full items-center gap-2 rounded-control px-2 py-1.5 text-left hover:bg-fill/60 data-[state=open]:bg-fill"
			>
				<span class="min-w-0 flex-1">
					<span class="block truncate font-medium">{name}</span>
					{#if $currentUser}<span class="block text-[13px] text-muted"
							>{$t(`status.role.${$currentUser.role}`)}</span
						>{/if}
				</span>
				<ChevronsUpDown size={14} class="shrink-0 text-muted" />
			</DropdownMenu.Trigger>
			<DropdownMenu.Portal>
				<DropdownMenu.Content
					side="top"
					align="start"
					sideOffset={6}
					class="z-50 w-[13rem] rounded-card border border-line bg-raised p-1 shadow-overlay"
				>
					{#if isAdmin}
						<DropdownMenu.Item class="menu-item" onSelect={() => goto('/users')}>
							<ShieldCheck size={15} class="text-muted" />{$t('nav.users')}
						</DropdownMenu.Item>
					{/if}
					<DropdownMenu.Item class="menu-item" onSelect={() => goto('/settings')}>
						<Settings size={15} class="text-muted" />{$t('nav.settings')}
					</DropdownMenu.Item>
					<DropdownMenu.Item class="menu-item" onSelect={logout}>
						<LogOut size={15} class="text-muted" />{$t('common.signOut')}
					</DropdownMenu.Item>
				</DropdownMenu.Content>
			</DropdownMenu.Portal>
		</DropdownMenu.Root>
	</div>
</aside>

<main
	class="px-4 pb-28 pt-[max(1.25rem,env(safe-area-inset-top))] sm:px-6 lg:ml-56 lg:px-8 lg:pb-12 lg:pt-7"
>
	<div class="mx-auto max-w-6xl">
		{#if $currentUser}
			<!-- Dates and amounts are formatted imperatively, so re-create when the style changes. -->
			{#key `${$locale} ${$numberStyle}`}{@render children()}{/key}
		{/if}
	</div>
</main>

<nav
	class="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] lg:hidden"
>
	<ul class="mx-auto flex max-w-lg">
		{#each tabs as item}
			{@const active = path.startsWith(item.href)}
			<li class="flex-1">
				<a
					href={item.href}
					aria-current={active ? 'page' : undefined}
					class="flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium {active
						? 'text-accent'
						: 'text-muted'}"
				>
					<item.icon size={20} />{$t(item.key)}
				</a>
			</li>
		{/each}
		<li class="flex-1">
			<button
				class="flex w-full flex-col items-center gap-0.5 py-2 text-[11px] font-medium
				{[...records, { href: '/users' }, { href: '/settings' }].some((i) => path.startsWith(i.href))
					? 'text-accent'
					: 'text-muted'}"
				onclick={() => (more = true)}
			>
				<Ellipsis size={20} />{$t('ui.more')}
			</button>
		</li>
	</ul>
</nav>

<Sheet bind:open={more} title={$t('ui.more')}>
	<ul class="card rows mb-5 overflow-hidden">
		{#each records as item}
			<li>
				<a class="row" href={item.href} onclick={() => (more = false)}>
					<item.icon size={18} class="text-muted" />{$t(item.key)}
				</a>
			</li>
		{/each}
	</ul>

	<p class="mb-2 px-1">
		<span class="block font-semibold">{name}</span>
		{#if $currentUser}<span class="text-[13px] text-muted"
				>{$t(`status.role.${$currentUser.role}`)}</span
			>{/if}
	</p>
	<ul class="card rows overflow-hidden">
		{#if isAdmin}
			<li>
				<a class="row" href="/users" onclick={() => (more = false)}>
					<ShieldCheck size={18} class="text-muted" />{$t('nav.users')}
				</a>
			</li>
		{/if}
		<li>
			<a class="row" href="/settings" onclick={() => (more = false)}>
				<Settings size={18} class="text-muted" />{$t('nav.settings')}
			</a>
		</li>
		<li>
			<button class="row" onclick={logout}>
				<LogOut size={18} class="text-muted" />{$t('common.signOut')}
			</button>
		</li>
	</ul>
</Sheet>

<ConfirmDialog />
<Toaster position="bottom-right" mobileOffset={{ bottom: 72 }} theme="light" />
