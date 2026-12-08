<script lang="ts">
	import type { Column, Compact } from '$lib/ui/table';
	import { onMount } from 'svelte';
	import { ShieldCheck } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Owner, User, UserCreatePayload } from '$lib/api/types';
	import PasswordReset from '$lib/components/PasswordReset.svelte';
	import ResourcePage from '$lib/components/ResourcePage.svelte';
	import { currentUser } from '$lib/stores/auth';
	import type { Field, Values } from '$lib/ui/forms';

	let owners = $state.raw<Owner[]>([]);
	const loadOwners = async () => (owners = (await api.owners.list('page_size=1000')).results);
	onMount(loadOwners);

	const isSelf = (u: User) => u.id === $currentUser?.id;
	const name = (u: User) => [u.first_name, u.last_name].filter(Boolean).join(' ') || '–';
	const role = (u: User) => $t(`status.role.${u.role}`);
	const activity = (u: User) => $t(u.is_active ? 'common.active' : 'common.inactive');
	const tone = (u: User) => (u.is_active ? 'good' : 'bad') as 'good' | 'bad';

	function fields(user: User | null): Field[] {
		const self = !!user && isSelf(user);
		return [
			{ key: 'username', label: $t('users.username'), required: true },
			{ key: 'first_name', label: $t('users.firstName'), half: true },
			{ key: 'last_name', label: $t('users.lastName'), half: true },
			{ key: 'email', label: $t('common.email'), type: 'email' },
			...(self
				? []
				: [
						{
							key: 'role',
							label: $t('users.role'),
							type: 'select',
							options: (['standard', 'admin'] as const).map((r) => ({
								value: r,
								label: $t(`status.role.${r}`)
							}))
						} as Field
					]),
			{
				key: 'owner_ids',
				label: $t('users.manages'),
				type: 'checklist',
				hint: $t('users.managesHint'),
				show: (v) => v.role === 'standard',
				options: owners.map((o) => {
					const taken = !!o.account_username && o.account_username !== user?.username;
					return {
						value: o.id,
						label: taken ? `${o.display_name} (${o.account_username})` : o.display_name,
						disabled: taken
					};
				})
			},
			...(user
				? self
					? []
					: [
							{
								key: 'is_active',
								label: $t('users.isActive'),
								type: 'toggle',
								hint: $t('users.inactiveHint')
							} as Field
						]
				: [
						{
							key: 'password',
							label: $t('users.password'),
							type: 'password',
							required: true,
							minlength: 8,
							hint: $t('users.minimumChars')
						} as Field
					])
		];
	}

	const payload = (v: Values) =>
		({ ...v, owner_ids: v.role === 'standard' ? v.owner_ids : [] }) as unknown as UserCreatePayload;

	const columns = $derived<Column<User>[]>([
		{ id: 'username', header: $t('users.username'), value: (u) => u.username },
		{ id: 'name', header: $t('common.name'), value: name },
		{ id: 'email', header: $t('common.email'), value: (u) => u.email || '–' },
		{ id: 'role', header: $t('users.role'), value: role },
		{ id: 'status', header: $t('common.status'), value: activity, tone }
	]);
	const compact = $derived<Compact<User>>({
		title: (u) => u.username,
		subtitle: role,
		badge: (u) => ({ label: activity(u), tone: tone(u) })
	});
</script>

<ResourcePage
	title={$t('nav.users')}
	icon={ShieldCheck}
	emptyText={$t('users.noUsers')}
	searchable={false}
	{columns}
	{compact}
	load={(params) => api.users.list(params.toString())}
	createLabel={$t('users.addUser')}
	createFields={fields(null)}
	blank={() => ({
		username: '',
		first_name: '',
		last_name: '',
		email: '',
		role: 'standard',
		owner_ids: [],
		password: ''
	})}
	create={async (v) => {
		await api.users.create(payload(v));
		await loadOwners();
	}}
	editTitle={(u) => u.username}
	editFields={fields}
	toForm={(u) => ({
		username: u.username,
		first_name: u.first_name,
		last_name: u.last_name,
		email: u.email,
		role: u.role,
		owner_ids: [...(u.owner_ids ?? [])],
		is_active: u.is_active
	})}
	update={async (u, v) => {
		await api.users.update(u.id, payload(v));
		await loadOwners();
	}}
	remove={(u) => api.users.delete(u.id)}
	canRemove={(u) => !isSelf(u)}
	removeMessage={(u) => $t('users.deleteConfirm', { values: { username: u.username } })}
>
	{#snippet extra(user)}
		{#if !isSelf(user)}
			{#key user.id}<PasswordReset userId={user.id} />{/key}
		{/if}
	{/snippet}
</ResourcePage>
