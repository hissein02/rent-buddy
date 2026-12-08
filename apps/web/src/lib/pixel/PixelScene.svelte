<script lang="ts">
	import PixelSprite from './PixelSprite.svelte';
	import { bird, butterfly, cloud, flower, frog, grass, house, smoke, tree } from './sprites';

	// Positions along the ground, as a share of the width.
	const flowers = [19, 33, 64, 93];
	const tufts = [2, 14, 27, 39, 50, 57, 70, 86];
</script>

<div class="scene" aria-hidden="true">
	<div class="cloud cloud-1"><PixelSprite sprite={cloud} /></div>
	<div class="cloud cloud-2"><PixelSprite sprite={cloud} /></div>
	<div class="cloud cloud-3"><PixelSprite sprite={cloud} /></div>
	<div class="bird"><PixelSprite sprite={bird} seconds={0.6} /></div>

	<div class="butterfly butterfly-1"><PixelSprite sprite={butterfly} seconds={0.35} /></div>
	<div class="butterfly butterfly-2"><PixelSprite sprite={butterfly} seconds={0.45} /></div>

	<div class="ground">
		{#each tufts as left}
			<div class="planted" style="left: {left}%"><PixelSprite sprite={grass} /></div>
		{/each}
		{#each flowers as left, i}
			<div class="planted" style="left: {left}%">
				<PixelSprite sprite={flower} seconds={1.6 + i * 0.3} />
			</div>
		{/each}
		<div class="planted big tree-left"><PixelSprite sprite={tree} seconds={2.4} /></div>
		<div class="planted tree-small"><PixelSprite sprite={tree} seconds={3.1} /></div>
		<div class="planted big home">
			<div class="chimney"><PixelSprite sprite={smoke} seconds={1.8} /></div>
			<PixelSprite sprite={house} />
		</div>
		<div class="planted frog"><PixelSprite sprite={frog} seconds={2} pose="hop" /></div>
	</div>
</div>

<style>
	.scene {
		--px: 3px;
		/* The ground line's thickness, whatever size a sprite's own pixels are. */
		--edge: 3px;
		--pixel-outline: #1b1b1b;
		--pixel-dark-green: #0c5e30;
		--pixel-light-green: #7fd3a4;
		--pixel-dark-grey: #55535a;
		--pixel-grey: #999799;
		--pixel-light-grey: #d3d1d3;
		--pixel-white: #ffffff;
		position: fixed;
		inset: 0;
		overflow: hidden;
		pointer-events: none;
	}
	:global(:root[data-theme='dark']) .scene {
		--pixel-outline: #050505;
		--pixel-dark-green: #0b4a27;
		--pixel-light-green: #4fae7c;
		--pixel-dark-grey: #6d6a70;
		--pixel-grey: #8d8a8e;
		--pixel-light-grey: #5e5b60;
		--pixel-white: #a9a7ab;
	}
	@media (min-width: 640px) {
		.scene {
			--px: 5px;
			--edge: 5px;
		}
	}

	/* The strip everything stands on. */
	.ground {
		position: absolute;
		inset: auto 0 0;
		height: calc(var(--px) * 7);
		border-top: var(--edge) solid var(--pixel-dark-green);
		background:
			repeating-linear-gradient(
					90deg,
					var(--pixel-dark-green) 0 var(--px),
					transparent var(--px) calc(var(--px) * 9)
				)
				0 calc(var(--px) * 2) / 100% var(--px) no-repeat,
			rgb(var(--brand));
	}
	.planted {
		position: absolute;
		bottom: 100%;
		margin-bottom: var(--edge);
	}
	.big {
		--px: 4px;
	}
	@media (min-width: 640px) {
		.big {
			--px: 8px;
		}
	}
	.tree-left {
		left: 3%;
	}
	.tree-small {
		left: 74%;
	}
	.home {
		right: 4%;
	}
	.chimney {
		position: absolute;
		bottom: 100%;
		left: calc(var(--px) * 9);
	}
	.frog {
		left: 22%;
		animation: leap 12s step-end infinite;
	}
	/* Six hops of two seconds, three to the right and three back. Each one lands
	   where it ends, in step with the sprite's own airborne frame. */
	@keyframes leap {
		0% {
			transform: translate(calc(var(--px) * 0), calc(var(--px) * 0));
		}
		11.67% {
			transform: translate(calc(var(--px) * 1.7), calc(var(--px) * -5));
		}
		12.67% {
			transform: translate(calc(var(--px) * 3.3), calc(var(--px) * -8));
		}
		13.67% {
			transform: translate(calc(var(--px) * 5), calc(var(--px) * -9));
		}
		14.67% {
			transform: translate(calc(var(--px) * 6.7), calc(var(--px) * -8));
		}
		15.67% {
			transform: translate(calc(var(--px) * 8.3), calc(var(--px) * -5));
		}
		16.67% {
			transform: translate(calc(var(--px) * 10), calc(var(--px) * 0));
		}
		28.33% {
			transform: translate(calc(var(--px) * 11.7), calc(var(--px) * -5));
		}
		29.33% {
			transform: translate(calc(var(--px) * 13.3), calc(var(--px) * -8));
		}
		30.33% {
			transform: translate(calc(var(--px) * 15), calc(var(--px) * -9));
		}
		31.33% {
			transform: translate(calc(var(--px) * 16.7), calc(var(--px) * -8));
		}
		32.33% {
			transform: translate(calc(var(--px) * 18.3), calc(var(--px) * -5));
		}
		33.33% {
			transform: translate(calc(var(--px) * 20), calc(var(--px) * 0));
		}
		45% {
			transform: translate(calc(var(--px) * 21.7), calc(var(--px) * -5));
		}
		46% {
			transform: translate(calc(var(--px) * 23.3), calc(var(--px) * -8));
		}
		47% {
			transform: translate(calc(var(--px) * 25), calc(var(--px) * -9));
		}
		48% {
			transform: translate(calc(var(--px) * 26.7), calc(var(--px) * -8));
		}
		49% {
			transform: translate(calc(var(--px) * 28.3), calc(var(--px) * -5));
		}
		50% {
			transform: translate(calc(var(--px) * 30), calc(var(--px) * 0));
		}
		61.67% {
			transform: translate(calc(var(--px) * 28.3), calc(var(--px) * -5));
		}
		62.67% {
			transform: translate(calc(var(--px) * 26.7), calc(var(--px) * -8));
		}
		63.67% {
			transform: translate(calc(var(--px) * 25), calc(var(--px) * -9));
		}
		64.67% {
			transform: translate(calc(var(--px) * 23.3), calc(var(--px) * -8));
		}
		65.67% {
			transform: translate(calc(var(--px) * 21.7), calc(var(--px) * -5));
		}
		66.67% {
			transform: translate(calc(var(--px) * 20), calc(var(--px) * 0));
		}
		78.33% {
			transform: translate(calc(var(--px) * 18.3), calc(var(--px) * -5));
		}
		79.33% {
			transform: translate(calc(var(--px) * 16.7), calc(var(--px) * -8));
		}
		80.33% {
			transform: translate(calc(var(--px) * 15), calc(var(--px) * -9));
		}
		81.33% {
			transform: translate(calc(var(--px) * 13.3), calc(var(--px) * -8));
		}
		82.33% {
			transform: translate(calc(var(--px) * 11.7), calc(var(--px) * -5));
		}
		83.33% {
			transform: translate(calc(var(--px) * 10), calc(var(--px) * 0));
		}
		95% {
			transform: translate(calc(var(--px) * 8.3), calc(var(--px) * -5));
		}
		96% {
			transform: translate(calc(var(--px) * 6.7), calc(var(--px) * -8));
		}
		97% {
			transform: translate(calc(var(--px) * 5), calc(var(--px) * -9));
		}
		98% {
			transform: translate(calc(var(--px) * 3.3), calc(var(--px) * -8));
		}
		99% {
			transform: translate(calc(var(--px) * 1.7), calc(var(--px) * -5));
		}
		100% {
			transform: translate(calc(var(--px) * 0), calc(var(--px) * 0));
		}
	}

	.cloud {
		position: absolute;
		animation: drift linear infinite;
	}
	.cloud-1 {
		top: 7%;
		animation-duration: 70s;
		animation-timing-function: steps(500);
		animation-delay: -12s;
	}
	.cloud-2 {
		top: 11%;
		--px: 2px;
		animation-duration: 95s;
		animation-timing-function: steps(600);
		animation-delay: -60s;
	}
	.cloud-3 {
		top: 2%;
		--px: 4px;
		animation-duration: 120s;
		animation-timing-function: steps(700);
		animation-delay: -95s;
	}
	@keyframes drift {
		from {
			left: -15%;
		}
		to {
			left: 105%;
		}
	}

	.bird {
		position: absolute;
		top: 5%;
		animation: fly 24s steps(220) infinite;
		animation-delay: -6s;
	}
	@keyframes fly {
		0% {
			left: 105%;
			margin-top: 0;
		}
		50% {
			margin-top: 2vh;
		}
		100% {
			left: -10%;
			margin-top: -1vh;
		}
	}

	.butterfly {
		position: absolute;
	}
	.butterfly-1 {
		left: 12%;
		top: 46%;
		animation: flutter 11s steps(40) infinite;
	}
	.butterfly-2 {
		right: 13%;
		top: 33%;
		animation: flutter 14s steps(48) infinite reverse;
	}
	@keyframes flutter {
		0%,
		100% {
			transform: translate(0, 0);
		}
		20% {
			transform: translate(5vw, -6vh);
		}
		40% {
			transform: translate(8vw, 2vh);
		}
		60% {
			transform: translate(2vw, 7vh);
		}
		80% {
			transform: translate(-4vw, 1vh);
		}
	}

	@media (max-width: 639px) {
		.tree-small {
			display: none;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.scene :global(*) {
			animation: none !important;
		}
		.bird {
			left: 78%;
		}
		.cloud-1 {
			left: 12%;
		}
		.cloud-2 {
			left: 72%;
		}
		.cloud-3 {
			left: 44%;
		}
	}
</style>
