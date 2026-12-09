<script lang="ts">
	import type { Tenant } from '$lib/api/types';
	import type { Column, Compact } from '$lib/ui/table';
	import { Users } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import FilesPanel from '$lib/components/FilesPanel.svelte';
	import ResourcePage from '$lib/components/ResourcePage.svelte';
	import { currentUser } from '$lib/stores/auth';
	import type { Field } from '$lib/ui/forms';

	const fields = $derived<Field[]>([
		{ key: 'is_company', label: $t('tenants.isCompany'), type: 'toggle' },
		{
			key: 'company_name',
			label: $t('tenants.companyName'),
			required: true,
			show: (v) => v.is_company
		},
		{ key: 'first_name', label: $t('tenants.firstName'), half: true, show: (v) => !v.is_company },
		{ key: 'last_name', label: $t('tenants.lastName'), half: true, show: (v) => !v.is_company },
		{ key: 'email', label: $t('common.email'), type: 'email' },
		{ key: 'phone', label: $t('common.phone'), type: 'tel' },
		{ key: 'id_number', label: $t('tenants.idNumber') },
		{ key: 'address', label: $t('common.address'), type: 'textarea' },
		...($currentUser?.role === 'admin'
			? [{ key: 'notes', label: $t('common.notes'), type: 'textarea' } as Field]
			: [])
	]);

	const columns = $derived<Column<Tenant>[]>([
		{
			id: 'name',
			header: $t('common.name'),
			value: (x) => x.display_name,
			sort: 'last_name',
			attached: (x) => x.has_files
		},
		{ id: 'email', header: $t('common.email'), value: (x) => x.email || '–' },
		{ id: 'phone', header: $t('common.phone'), value: (x) => x.phone || '–' }
	]);
	const compact = $derived<Compact<Tenant>>({
		title: (x) => x.display_name,
		attached: (x) => x.has_files,
		subtitle: (x) => x.phone || x.email || '–'
	});
</script>

<ResourcePage
	title={$t('tenants.title')}
	icon={Users}
	emptyText={$t('tenants.noTenants')}
	{columns}
	{compact}
	load={(params) => api.tenants.list(params.toString())}
	createLabel={$t('tenants.addTenant')}
	createFields={fields}
	blank={() => ({
		is_company: false,
		company_name: '',
		first_name: '',
		last_name: '',
		email: '',
		phone: '',
		id_number: '',
		address: ''
	})}
	create={(v) => api.tenants.create(v)}
	editTitle={(x) => x.display_name}
	editFields={() => fields}
	toForm={(x) => ({
		...x,
		id_number: x.id_number ?? '',
		address: x.address ?? '',
		notes: x.notes ?? ''
	})}
	update={(x, v) => api.tenants.update(x.id, v)}
	remove={(x) => api.tenants.delete(x.id)}
>
	{#snippet extra(tenant, _done, refresh)}
		{#key tenant.id}<FilesPanel of="tenant" id={tenant.id} onchange={refresh} />{/key}
	{/snippet}
</ResourcePage>
