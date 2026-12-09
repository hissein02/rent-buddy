<script lang="ts">
	import type { Column, Compact } from '$lib/ui/table';
	import { onMount } from 'svelte';
	import { DoorOpen } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { api } from '$lib/api/client';
	import type { Property, Unit } from '$lib/api/types';
	import FilesPanel from '$lib/components/FilesPanel.svelte';
	import ResourcePage from '$lib/components/ResourcePage.svelte';
	import type { Field, Values } from '$lib/ui/forms';
	import Segmented from '$lib/ui/Segmented.svelte';
	import type { Tone } from '$lib/ui/tones';

	let properties = $state.raw<Property[]>([]);
	onMount(async () => (properties = (await api.properties.list('page_size=1000')).results));

	const types = ['apartment', 'studio', 'villa', 'office', 'shop', 'warehouse', 'parking', 'other'];
	const typeName = (u: Unit) => $t(`units.${u.unit_type}`);
	let active = $state('');
	const status = (u: Unit) =>
		$t(!u.is_active ? 'units.inactive' : u.is_occupied ? 'units.occupied' : 'units.vacant');
	const tone = (u: Unit): Tone => (!u.is_active ? 'warn' : u.is_occupied ? 'good' : 'neutral');

	const fields = $derived<Field[]>([
		{
			key: 'building',
			label: $t('units.property'),
			type: 'select',
			required: true,
			placeholder: $t('units.selectProperty'),
			options: properties.map((p) => ({ value: p.id, label: p.name }))
		},
		{ key: 'name', label: $t('units.unitName'), required: true },
		{
			key: 'unit_type',
			label: $t('common.type'),
			type: 'select',
			options: types.map((v) => ({ value: v, label: $t(`units.${v}`) }))
		},
		{ key: 'floor', label: $t('units.floor'), type: 'number', half: true },
		{ key: 'surface_area', label: $t('units.area'), type: 'number', decimals: true, half: true },
		{ key: 'is_active', label: $t('common.active'), type: 'toggle' },
		{ key: 'description', label: $t('common.description'), type: 'textarea' }
	]);

	const payload = (v: Values) => ({
		...v,
		floor: v.floor === '' ? null : Number(v.floor),
		surface_area: v.surface_area === '' ? null : Number(v.surface_area)
	});

	const columns = $derived<Column<Unit>[]>([
		{
			id: 'name',
			header: $t('common.name'),
			value: (u) => u.name,
			sort: 'name',
			attached: (u) => u.has_files
		},
		{
			id: 'property',
			header: $t('units.property'),
			value: (u) => u.property_name,
			sort: 'building__name'
		},
		{ id: 'type', header: $t('common.type'), value: typeName },
		{ id: 'status', header: $t('common.status'), value: status, tone }
	]);
	const compact = $derived<Compact<Unit>>({
		title: (u) => u.name,
		attached: (u) => u.has_files,
		subtitle: (u) => `${u.property_name} · ${typeName(u)}`,
		badge: (u) => ({ label: status(u), tone: tone(u) })
	});
</script>

<ResourcePage
	title={$t('units.title')}
	icon={DoorOpen}
	emptyText={$t('units.noUnits')}
	{columns}
	{compact}
	filter={active ? `is_active=${active}` : ''}
	load={(params) => api.units.list(params.toString())}
	createLabel={$t('units.addUnit')}
	createFields={fields}
	blank={() => ({
		building: '',
		name: '',
		unit_type: 'apartment',
		floor: '',
		surface_area: '',
		is_active: true,
		description: ''
	})}
	create={(v) => api.units.create(payload(v))}
	editTitle={(u) => u.name}
	editSubtitle={(u) => u.property_name}
	editFields={() => fields}
	toForm={(u) => ({
		...u,
		floor: u.floor ?? '',
		surface_area: u.surface_area ?? '',
		description: u.description ?? ''
	})}
	update={(u, v) => api.units.update(u.id, payload(v))}
	remove={(u) => api.units.delete(u.id)}
>
	{#snippet filters()}
		<Segmented
			tabs
			bind:value={active}
			label={$t('common.status')}
			options={[
				{ value: '', label: $t('common.all') },
				{ value: 'true', label: $t('common.active') },
				{ value: 'false', label: $t('common.inactive') }
			]}
		/>
	{/snippet}
	{#snippet extra(unit, _done, refresh)}
		{#key unit.id}<FilesPanel of="unit" id={unit.id} onchange={refresh} />{/key}
	{/snippet}
</ResourcePage>
