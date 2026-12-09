<script lang="ts">
	import type { Column, Compact } from '$lib/ui/table';
	import { onMount } from 'svelte';
	import { Building2 } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Owner, Property } from '$lib/api/types';
	import FilesPanel from '$lib/components/FilesPanel.svelte';
	import NotesPanel from '$lib/components/NotesPanel.svelte';
	import ResourcePage from '$lib/components/ResourcePage.svelte';
	import type { Field } from '$lib/ui/forms';

	let owners = $state.raw<Owner[]>([]);
	onMount(async () => (owners = (await api.owners.list('page_size=1000')).results));

	const types = ['residential', 'commercial', 'mixed', 'industrial', 'land'];
	const typeName = (p: Property) => $t(`properties.${p.property_type}`);

	const fields = $derived<Field[]>([
		{ key: 'name', label: $t('properties.propertyName'), required: true },
		{
			key: 'owner',
			label: $t('properties.owner'),
			type: 'select',
			required: true,
			placeholder: $t('properties.selectOwner'),
			options: owners.map((o) => ({ value: o.id, label: o.display_name }))
		},
		{
			key: 'property_type',
			label: $t('common.type'),
			type: 'select',
			options: types.map((v) => ({ value: v, label: $t(`properties.${v}`) }))
		},
		{ key: 'address_line1', label: $t('properties.addressLine1'), required: true },
		{ key: 'address_line2', label: $t('properties.addressLine2') },
		{ key: 'city', label: $t('properties.city'), half: true, required: true },
		{ key: 'country', label: $t('properties.country'), half: true },
		{ key: 'description', label: $t('common.description'), type: 'textarea' }
	]);

	const columns = $derived<Column<Property>[]>([
		{
			id: 'name',
			header: $t('common.name'),
			value: (p) => p.name,
			sort: 'name',
			attached: (p) => p.has_files
		},
		{ id: 'owner', header: $t('properties.owner'), value: (p) => p.owner_name },
		{ id: 'type', header: $t('common.type'), value: typeName },
		{ id: 'city', header: $t('properties.city'), value: (p) => p.city, sort: 'city' },
		{
			id: 'units',
			header: $t('properties.units'),
			value: (p) => String(p.unit_count),
			align: 'right'
		}
	]);
	const compact = $derived<Compact<Property>>({
		title: (p) => p.name,
		attached: (p) => p.has_files,
		subtitle: (p) => `${p.city} · ${p.owner_name}`,
		trailing: (p) => `${p.unit_count} ${$t('properties.units').toLowerCase()}`
	});
</script>

<ResourcePage
	title={$t('properties.title')}
	icon={Building2}
	emptyText={$t('properties.noProperties')}
	{columns}
	{compact}
	load={(params) => api.properties.list(params.toString())}
	createLabel={$t('properties.addProperty')}
	createFields={fields}
	blank={() => ({
		name: '',
		owner: '',
		property_type: 'residential',
		address_line1: '',
		address_line2: '',
		city: '',
		country: '',
		description: ''
	})}
	create={(v) => api.properties.create(v)}
	editTitle={(p) => p.name}
	editSubtitle={(p) => p.full_address}
	editFields={() => fields}
	toForm={(p) => ({ ...p, address_line2: p.address_line2 ?? '', description: p.description ?? '' })}
	update={(p, v) => api.properties.update(p.id, v)}
	remove={(p) => api.properties.delete(p.id)}
>
	{#snippet extra(property, _done, refresh)}
		{#key property.id}<FilesPanel of="property" id={property.id} onchange={refresh} />{/key}
		<NotesPanel property={property.id} />
	{/snippet}
</ResourcePage>
