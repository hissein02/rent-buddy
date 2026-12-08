<script lang="ts">
	import type { Sprite } from './sprites';

	/** Draws a sprite and flips through its frames, one hard step at a time. */
	let {
		sprite,
		seconds = 0.8,
		pose = 'cycle'
	}: {
		sprite: Sprite;
		/** Duration of one full loop through the frames. */
		seconds?: number;
		/** "hop" holds the first frame and shows the second only while in the air. */
		pose?: 'cycle' | 'hop';
	} = $props();

	const width = $derived(sprite[0][0].length);
	const height = $derived(sprite[0].length);

	// One path per colour; runs of the same pixel become a single rectangle.
	function paths(frame: string[]) {
		const byColour: Record<string, string> = {};
		frame.forEach((row, y) => {
			for (let x = 0; x < row.length;) {
				const colour = row[x];
				let run = 1;
				while (row[x + run] === colour) run++;
				if (colour !== '.')
					byColour[colour] = (byColour[colour] ?? '') + `M${x} ${y}h${run}v1h-${run}z`;
				x += run;
			}
		});
		return Object.entries(byColour);
	}
</script>

<svg
	viewBox="0 0 {width} {height}"
	style="width: calc(var(--px) * {width}); height: calc(var(--px) * {height})"
	shape-rendering="crispEdges"
>
	{#each sprite as frame, i}
		<g
			class={sprite.length === 1 ? '' : pose === 'hop' ? `hop-${i}` : `frames-${sprite.length}`}
			style={sprite.length === 1
				? undefined
				: `animation-duration: ${seconds}s; animation-delay: ${pose === 'hop' ? 0 : (-seconds * (sprite.length - i)) / sprite.length}s`}
		>
			{#each paths(frame) as [colour, d]}
				<path {d} class="px-{colour}" />
			{/each}
		</g>
	{/each}
</svg>

<style>
	svg {
		display: block;
		overflow: visible;
	}
	.px-G {
		fill: rgb(var(--brand));
	}
	.px-g {
		fill: var(--pixel-dark-green);
	}
	.px-l {
		fill: var(--pixel-light-green);
	}
	.px-k {
		fill: var(--pixel-outline);
	}
	.px-d {
		fill: var(--pixel-dark-grey);
	}
	.px-m {
		fill: var(--pixel-grey);
	}
	.px-s {
		fill: var(--pixel-light-grey);
	}
	.px-w {
		fill: var(--pixel-white);
	}

	.frames-2 {
		animation: first-half step-end infinite;
	}
	.frames-3 {
		animation: first-third step-end infinite;
	}
	.hop-0 {
		animation: grounded step-end infinite;
	}
	.hop-1 {
		animation: airborne step-end infinite;
	}
	@keyframes first-half {
		0% {
			opacity: 1;
		}
		50% {
			opacity: 0;
		}
	}
	@keyframes first-third {
		0% {
			opacity: 1;
		}
		33.33% {
			opacity: 0;
		}
	}
	@keyframes grounded {
		0% {
			opacity: 1;
		}
		70% {
			opacity: 0;
		}
	}
	@keyframes airborne {
		0% {
			opacity: 0;
		}
		70% {
			opacity: 1;
		}
	}

	/* A still picture for people who ask for less motion. */
	@media (prefers-reduced-motion: reduce) {
		g {
			animation: none !important;
		}
		g:not(:first-of-type) {
			display: none;
		}
	}
</style>
