import type { Config } from 'tailwindcss';

const token = (name: string) => `rgb(var(--${name}) / <alpha-value>)`;

export default {
	content: ['./src/**/*.{html,js,svelte,ts}'],
	theme: {
		extend: {
			colors: {
				canvas: token('canvas'),
				surface: token('surface'),
				raised: token('raised'),
				subtle: token('subtle'),
				fill: token('fill'),
				line: token('line'),
				ink: token('ink'),
				muted: token('muted'),
				accent: token('accent'),
				brand: token('brand'),
				'on-brand': token('on-brand'),
				sun: token('sun'),
				coral: token('coral'),
				'on-coral': token('on-coral'),
				chart: token('chart'),
				good: token('good'),
				warn: token('warn'),
				bad: token('bad')
			},
			fontFamily: {
				sans: ['"Inter Variable"', 'system-ui', 'sans-serif']
			},
			borderRadius: { card: '8px', control: '6px' },
			boxShadow: {
				// A hairline of depth, then a soft wide one: lifted without floating.
				card: '0 1px 1px rgb(0 0 0 / 0.03), 0 3px 6px rgb(18 42 66 / 0.04)',
				button: '0 1px 1px rgb(18 42 66 / 0.08), 0 2px 5px rgb(18 42 66 / 0.06)',
				overlay: '0 15px 35px rgb(48 49 61 / 0.18), 0 5px 15px rgb(0 0 0 / 0.1)'
			}
		}
	},
	plugins: []
} satisfies Config;
