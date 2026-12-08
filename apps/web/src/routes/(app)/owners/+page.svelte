<script lang="ts">
	import type { Column, Compact } from '$lib/ui/table';
	import { UserRound } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Owner } from '$lib/api/types';
	import OwnerAccess from '$lib/components/OwnerAccess.svelte';
	import ResourcePage from '$lib/components/ResourcePage.svelte';
	import { currentUser } from '$lib/stores/auth';
	import type { Field } from '$lib/ui/forms';

	const isAdmin = $derived($currentUser?.role === 'admin');

	const fields = $derived<Field[]>([
		{ key: 'is_company', label: $t('owners.isCompany'), type: 'toggle' },
		{
			key: 'company_name',
			label: $t('owners.companyName'),
			required: true,
			show: (v) => v.is_company
		},
		{ key: 'first_name', label: $t('owners.firstName'), half: true, show: (v) => !v.is_company },
		{ key: 'last_name', label: $t('owners.lastName'), half: true, show: (v) => !v.is_company },
		{ key: 'email', label: $t('common.email'), type: 'email' },
		{ key: 'phone', label: $t('common.phone'), type: 'tel' },
		{ key: 'address', label: $t('common.address'), type: 'textarea' },
		...(isAdmin ? [{ key: 'notes', label: $t('common.notes'), type: 'textarea' } as Field] : [])
	]);

	const type = (o: Owner) => $t(o.is_company ? 'common.company' : 'common.individual');

	const columns = $derived<Column<Owner>[]>([
		{ id: 'name', header: $t('common.name'), value: (o) => o.display_name, sort: 'last_name' },
		{ id: 'email', header: $t('common.email'), value: (o) => o.email || '–' },
		{ id: 'phone', header: $t('common.phone'), value: (o) => o.phone || '–' },
		{ id: 'type', header: $t('common.type'), value: type }
	]);
	const compact = $derived<Compact<Owner>>({
		title: (o) => o.display_name,
		subtitle: (o) => o.phone || o.email || type(o)
	});
</script>

<ResourcePage
	title={$t('owners.title')}
	icon={UserRound}
	emptyText={$t('owners.noOwners')}
	{columns}
	{compact}
	load={(params) => api.owners.list(params.toString())}
	createLabel={$t('owners.addOwner')}
	createFields={fields}
	blank={() => ({
		is_company: false,
		company_name: '',
		first_name: '',
		last_name: '',
		email: '',
		phone: '',
		address: ''
	})}
	create={(v) => api.owners.create(v)}
	editTitle={(o) => o.display_name}
	editFields={() => fields}
	toForm={(o) => ({ ...o, notes: o.notes ?? '' })}
	update={(o, v) => api.owners.update(o.id, v)}
	remove={(o) => api.owners.delete(o.id)}
	canRemove={() => isAdmin}
>
	{#snippet extra(owner)}
		{#if isAdmin}
			{#key owner.id}<OwnerAccess {owner} />{/key}
		{/if}
	{/snippet}
</ResourcePage>
