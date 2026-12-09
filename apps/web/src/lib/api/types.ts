export interface RecordedPayment {
	id: number;
	amount: string;
	currency: string;
	payment_date: string;
	payment_method: string;
	notes: string;
	tenant: string;
	unit: string;
	property: string;
	/** The rent periods the money was applied to, first and last day each. */
	periods: { start: string; end: string }[];
	has_files: boolean;
	/** Null when the amount cannot be edited. */
	max_amount: string | null;
	recorded_by: string;
	created_at: string;
}

export type Currency = 'USD' | 'EUR' | 'XAF';

export interface Preferences {
	language: '' | 'en' | 'fr';
	theme: 'light' | 'dark' | 'system';
	start_page: 'schedule' | 'dashboard';
	number_format: 'us' | 'fr';
	default_currency: Currency;
}

export interface Branding {
	display_name: string;
	logo_url: string | null;
}

export interface User extends Preferences {
	owner_ids?: number[];
	id: number;
	username: string;
	email: string;
	first_name: string;
	last_name: string;
	role: 'admin' | 'standard';
	is_active: boolean;
	date_joined: string;
}

export interface PaginatedResponse<T> {
	count: number;
	next: string | null;
	previous: string | null;
	results: T[];
}

export interface Owner {
	account_username?: string | null;
	id: number;
	first_name: string;
	last_name: string;
	company_name: string;
	is_company: boolean;
	email: string;
	phone: string;
	address: string;
	notes?: string;
	display_name: string;
	created_at: string;
}

export interface Property {
	id: number;
	has_files: boolean;
	name: string;
	property_type: string;
	owner: number;
	owner_name: string;
	address_line1: string;
	address_line2?: string;
	city: string;
	country: string;
	postal_code?: string;
	description?: string;
	full_address: string;
	unit_count: number;
	created_at: string;
}

export interface Unit {
	id: number;
	has_files: boolean;
	building: number;
	property_name: string;
	name: string;
	unit_type: string;
	floor: number | null;
	surface_area: string | null;
	description?: string;
	is_active: boolean;
	is_occupied: boolean;
	created_at: string;
}

export interface Tenant {
	id: number;
	has_files: boolean;
	first_name: string;
	last_name: string;
	company_name: string;
	is_company: boolean;
	email: string;
	phone: string;
	id_number?: string;
	address?: string;
	notes?: string;
	display_name: string;
	created_at: string;
}

export interface Lease {
	id: number;
	unit: number;
	unit_name: string;
	tenant: number;
	tenant_name: string;
	status: 'draft' | 'active' | 'expired' | 'terminated';
	has_files: boolean;
	start_date: string;
	end_date: string | null;
	rent_unit_price: string;
	currency: Currency;
	billing_interval_months: number;
	notes?: string;
	created_at: string;
}

export interface CurrencyAmount {
	currency: string;
	amount: string;
}

export interface YearlyRent {
	year: number;
	first_year: number;
	last_year: number;
	series: {
		currency: string;
		expected: string;
		collected: string;
		months: { month: string; expected: string; collected: string }[];
	}[];
}

export interface DashboardKPI {
	collected_this_month: CurrencyAmount[];
	expected_this_month: CurrencyAmount[];
	overdue_total: CurrencyAmount[];
	total_units: number;
	occupied_units: number;
	overdue: {
		invoice_id: number;
		lease_id: number;
		tenant: string;
		unit: string;
		property: string;
		due_date: string;
		period_start: string;
		period_end: string;
		balance: string;
		amount: string;
		paid: string;
		currency: string;
	}[];
	ending_soon: {
		lease_id: number;
		tenant: string;
		unit: string;
		property: string;
		end_date: string;
	}[];
}

// Payment Schedule types
export type PeriodStatus = 'paid' | 'partially_paid' | 'overdue' | 'issued' | 'future' | 'void';

export interface SchedulePeriod {
	month: string;
	status: PeriodStatus;
	amount: string | null;
	paid: string | null;
	invoice_id: number | null;
	has_files: boolean;
	period_start: string;
	period_end: string;
	lease_id: number;
	tenant_name: string;
	currency: string;
}

/** One unit; a month holds one period per lease that was running in it. */
export interface ScheduleUnit {
	unit_id: number;
	unit_name: string;
	periods: SchedulePeriod[];
}

export interface ScheduleProperty {
	id: number;
	name: string;
	units: ScheduleUnit[];
}

export interface PaymentSchedule {
	months: string[];
	properties: ScheduleProperty[];
}

// Invoice detail types (for generate endpoint)
// ── Settings ──
// ── User Management ──
export interface UserCreatePayload {
	owner_ids?: number[];
	username: string;
	email: string;
	first_name: string;
	last_name: string;
	role: User['role'];
	password: string;
}

export interface UserUpdatePayload {
	owner_ids?: number[];
	username?: string;
	email?: string;
	first_name?: string;
	last_name?: string;
	role?: User['role'];
	is_active?: boolean;
}

// ── Company Info ──
export type NoteCategory = 'general' | 'maintenance' | 'contract';

export interface Attachment {
	id: number;
	name: string;
	size: number;
	/** Only PDFs and images can be shown without downloading. */
	previewable: boolean;
	author: string;
	can_delete: boolean;
	created_at: string;
}

export interface Note {
	id: number;
	property: number | null;
	lease: number | null;
	date: string;
	category: NoteCategory;
	body: string;
	shared_with_owner: boolean;
	author: string;
	can_edit: boolean;
	created_at: string;
}
