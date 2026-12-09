<script lang="ts">
	import type { Column, Compact } from '$lib/ui/table';
	import { onMount } from 'svelte';
	import { FileText } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import { toast } from 'svelte-sonner';
	import { api } from '$lib/api/client';
	import type { Lease, Tenant, Unit } from '$lib/api/types';
	import FilesPanel from '$lib/components/FilesPanel.svelte';
	import LeaseActions from '$lib/components/LeaseActions.svelte';
	import NotesPanel from '$lib/components/NotesPanel.svelte';
	import ResourcePage from '$lib/components/ResourcePage.svelte';
	import { currentUser } from '$lib/stores/auth';
	import Badge from '$lib/ui/Badge.svelte';
	import { confirmAction } from '$lib/ui/confirm.svelte';
	import type { Field, Values } from '$lib/ui/forms';
	import Segmented from '$lib/ui/Segmented.svelte';
	import { leaseTone } from '$lib/ui/tones';
	import { CURRENCIES } from '$lib/utils/currencies';
	import { formatCurrency, formatDate, today } from '$lib/utils/format';

	let units = $state.raw<Unit[]>([]);
	let tenants = $state.raw<Tenant[]>([]);
	let allLeases = $state.raw<Lease[]>([]);
	let status = $state('active');

	async function loadOptions() {
		const [u, x, l] = await Promise.all([
			api.units.list('page_size=1000'),
			api.tenants.list('page_size=1000'),
			api.leases.list('page_size=1000')
		]);
		units = u.results;
		tenants = x.results;
		allLeases = l.results;
	}

	/** Leases of one unit, other than `except`, in start order. */
	function leasesOf(unit: unknown, except?: number) {
		return allLeases
			.filter((l) => String(l.unit) === String(unit) && l.id !== except)
			.sort((a, b) => a.start_date.localeCompare(b.start_date));
	}

	/**
	 * Dates a lease on this unit cannot use: those covered by another lease, and,
	 * for an end date, anything before the start or from the next lease onwards.
	 */
	function unavailable(unit: unknown, start?: string, except?: number) {
		const others = leasesOf(unit, except);
		const next = start ? others.find((l) => l.start_date > start) : undefined;
		return (date: string) =>
			(start !== undefined && date < start) ||
			(next !== undefined && date >= next.start_date) ||
			others.some((l) => l.start_date <= date && (!l.end_date || date <= l.end_date));
	}
	onMount(loadOptions);

	const statuses = ['active', 'future', 'expired', 'terminated'];
	// A lease that has not started yet is active in the data but shown as future.
	const phase = (l: Lease) =>
		l.status === 'active' && l.start_date > today() ? 'future' : l.status;
	const leaseFilter = (s: string) =>
		s === 'future'
			? 'status=active&upcoming=true'
			: s === 'active'
				? 'status=active&upcoming=false'
				: s
					? `status=${s}`
					: '';
	const statusName = (l: Lease) => $t(`status.lease.${phase(l)}`);
	const rent = (l: Lease) => formatCurrency(l.rent_unit_price, l.currency);

	const createFields = $derived<Field[]>([
		{
			key: 'show_all_units',
			label: $t('leases.showAllUnits'),
			hint: $t('leases.showAllUnitsHint'),
			type: 'toggle'
		},
		{
			key: 'unit',
			label: $t('leases.unit'),
			type: 'select',
			required: true,
			placeholder: $t('leases.selectUnit'),
			optionsFor: (v) =>
				units
					.filter((u) => u.is_active && (v.show_all_units || !u.is_occupied))
					.map((u) => ({ value: u.id, label: `${u.property_name} · ${u.name}` }))
		},
		{
			key: 'tenant',
			label: $t('leases.tenant'),
			type: 'select',
			required: true,
			placeholder: $t('leases.selectTenant'),
			options: tenants.map((x) => ({ value: x.id, label: x.display_name }))
		},
		{
			key: 'start_date',
			label: $t('leases.startDate'),
			type: 'date',
			required: true,
			half: true,
			hint: $t('rent.startDateHint'),
			unavailable: (v) => unavailable(v.unit)
		},
		{
			key: 'end_date',
			label: $t('leases.endDate'),
			type: 'date',
			half: true,
			hint: $t('leases.datesTakenHint'),
			unavailable: (v) => unavailable(v.unit, v.start_date || undefined)
		},
		{
			key: 'rent_unit_price',
			label: $t('leases.rentAmount'),
			type: 'number',
			required: true,
			half: true
		},
		{
			key: 'billing_interval_months',
			label: $t('ui.paidEvery'),
			type: 'select',
			half: true,
			options: [1, 3, 6, 12].map((n) => ({ value: n, label: $t(`rent.every.m${n}`) }))
		},
		{ key: 'currency', label: $t('common.currency'), type: 'select', options: CURRENCIES }
	]);

	const editFields = (l: Lease): Field[] => [
		{
			key: 'end_date',
			label: $t('leases.endDate'),
			type: 'date',
			half: true,
			unavailable: () => unavailable(l.unit, l.start_date, l.id)
		},
		{
			key: 'rent_unit_price',
			label: $t('leases.rentAmount'),
			type: 'number',
			required: true,
			half: true
		}
	];

	async function create(v: Values) {
		const { show_all_units: _, ...data } = v;
		const lease = await api.leases.create({ ...data, end_date: v.end_date || null });
		// Activate at once, so it shows up in the payment schedule.
		try {
			await api.leases.activate(lease.id);
		} catch (e) {
			toast.error(e instanceof Error ? e.message : String(e));
		}
		await loadOptions();
	}

	/** A plain delete is refused when money was recorded; admins may force it. */
	async function forceDelete(lease: Lease, error: unknown) {
		const blocked = (error as { data?: { blocked_by?: unknown } })?.data?.blocked_by;
		if (!blocked || $currentUser?.role !== 'admin') return false;
		const plan = await api.leases.deletionPreview(lease.id);
		const list = Object.entries(plan.will_delete)
			.map(
				([key, n]) =>
					`${n} ${$t(`entities.${key.replace(/ /g, '_')}_${n === 1 ? 'one' : 'other'}`)}`
			)
			.join(', ');
		const ok = await confirmAction({
			title: $t('leases.forceDeleteTitle'),
			message: `${$t('leases.forceDeleteIntro')} ${list}. ${$t('leases.forceDeleteWarning')}`,
			action: $t('leases.deleteEverything')
		});
		if (ok) {
			await api.leases.forceDelete(lease.id);
			location.reload();
		}
		return true;
	}

	const columns = $derived<Column<Lease>[]>([
		{
			id: 'tenant',
			header: $t('leases.tenant'),
			value: (l) => l.tenant_name,
			attached: (l) => l.has_files
		},
		{ id: 'unit', header: $t('leases.unit'), value: (l) => l.unit_name },
		{
			id: 'start',
			header: $t('leases.startDate'),
			value: (l) => formatDate(l.start_date),
			sort: 'start_date',
			nowrap: true
		},
		{
			id: 'end',
			header: $t('leases.endDate'),
			value: (l) => formatDate(l.end_date),
			sort: 'end_date',
			nowrap: true
		},
		{
			id: 'rent',
			header: $t('leases.rentAmount'),
			value: rent,
			sort: 'rent_unit_price',
			align: 'right',
			nowrap: true
		},
		{
			id: 'status',
			header: $t('common.status'),
			value: statusName,
			tone: (l) => leaseTone[phase(l)]
		}
	]);
	const compact = $derived<Compact<Lease>>({
		title: (l) => l.tenant_name,
		attached: (l) => l.has_files,
		subtitle: (l) => l.unit_name,
		trailing: rent,
		badge: (l) => ({ label: statusName(l), tone: leaseTone[phase(l)] })
	});
</script>

<ResourcePage
	title={$t('leases.title')}
	icon={FileText}
	emptyText={$t('leases.noLeases')}
	filter={leaseFilter(status)}
	{columns}
	{compact}
	load={(params) => api.leases.list(params.toString())}
	createLabel={$t('leases.addLease')}
	{createFields}
	blank={() => ({
		show_all_units: false,
		unit: '',
		tenant: '',
		start_date: '',
		end_date: '',
		rent_unit_price: '',
		billing_interval_months: 1,
		currency: $currentUser?.default_currency ?? 'USD'
	})}
	{create}
	editTitle={(l) => l.tenant_name}
	editSubtitle={(l) => l.unit_name}
	editFields={(l) => (l.status === 'terminated' ? [] : editFields(l))}
	toForm={(l) => ({ end_date: l.end_date ?? '', rent_unit_price: Number(l.rent_unit_price) })}
	update={(l, v) => api.leases.update(l.id, { ...v, end_date: v.end_date || null })}
	canUpdate={(l) => l.status !== 'terminated'}
	remove={(l) => api.leases.delete(l.id)}
	onremoveerror={forceDelete}
>
	{#snippet filters()}
		<Segmented
			tabs
			bind:value={status}
			label={$t('common.status')}
			options={[
				...statuses.map((s) => ({ value: s, label: $t(`status.lease.${s}`) })),
				{ value: '', label: $t('common.all') }
			]}
		/>
	{/snippet}
	{#snippet details(lease)}
		<dl class="card rows mb-4 text-sm">
			<div class="flex justify-between px-4 py-3">
				<dt class="text-muted">{$t('common.status')}</dt>
				<dd><Badge label={statusName(lease)} tone={leaseTone[phase(lease)]} /></dd>
			</div>
			<div class="flex justify-between px-4 py-3">
				<dt class="text-muted">{$t('leases.startDate')}</dt>
				<dd>{formatDate(lease.start_date)}</dd>
			</div>
			<div class="flex justify-between px-4 py-3">
				<dt class="text-muted">{$t('ui.paidEvery')}</dt>
				<dd>{$t(`rent.every.m${lease.billing_interval_months}`)}</dd>
			</div>
		</dl>
		{#if lease.notes}<p class="mb-4 whitespace-pre-wrap text-[13px] text-muted">
				{lease.notes}
			</p>{/if}
	{/snippet}
	{#snippet extra(lease, done)}
		{#key lease.id}
			<LeaseActions
				{lease}
				done={async () => {
					await done();
					await loadOptions();
				}}
			/>
			<FilesPanel of="lease" id={lease.id} />
			<NotesPanel lease={lease.id} />
		{/key}
	{/snippet}
</ResourcePage>
