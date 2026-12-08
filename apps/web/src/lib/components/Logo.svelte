<script lang="ts">
	import { mediaUrl } from '$lib/api/client';
	import type { Branding } from '$lib/api/types';

	/**
	 * The organisation's uploaded logo with its name or, without one, the default
	 * wordmark in the version that suits the theme.
	 */
	let { brand, size = 'h-9' }: { brand: Branding | null; size?: string } = $props();
</script>

{#if brand?.logo_url}
	<span class="flex min-w-0 items-center gap-2">
		<img src={mediaUrl(brand.logo_url)} alt="" class="{size} w-auto max-w-[8rem] object-contain" />
		<span class="truncate font-semibold">{brand.display_name}</span>
	</span>
{:else}
	<!-- Dark lettering on light backgrounds, light lettering on dark ones. -->
	<img
		src="/brand/logo-dark.png"
		alt="Rent Buddy"
		width="640"
		height="267"
		class="logo-for-light {size} w-auto"
	/>
	<img
		src="/brand/logo-light.png"
		alt="Rent Buddy"
		width="640"
		height="267"
		class="logo-for-dark {size} w-auto"
	/>
{/if}
