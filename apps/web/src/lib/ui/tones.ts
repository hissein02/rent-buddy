export type Tone = 'neutral' | 'good' | 'warn' | 'bad' | 'accent';

export const toneClasses: Record<Tone, string> = {
	neutral: 'bg-subtle text-muted border-line',
	good: 'bg-brand/10 text-good border-brand/30',
	warn: 'bg-sun/25 text-warn border-sun',
	bad: 'bg-coral/15 text-bad border-coral/40',
	accent: 'bg-fill text-ink border-line'
};

export const leaseTone: Record<string, Tone> = {
	draft: 'neutral',
	active: 'good',
	future: 'accent',
	expired: 'warn',
	terminated: 'neutral'
};

/** Status of one rent period. Every use shows the word too, never colour alone. */
export const rentTone: Record<string, Tone> = {
	paid: 'good',
	partially_paid: 'warn',
	overdue: 'bad',
	issued: 'accent',
	future: 'neutral'
};
