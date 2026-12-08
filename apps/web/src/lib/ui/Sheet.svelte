<script lang="ts">
	import { Dialog } from 'bits-ui';
	import { X } from '@lucide/svelte';
	import { t } from 'svelte-i18n';
	import type { Snippet } from 'svelte';

	/** A panel from the right on large screens, from the bottom on phones. */
	let {
		open = $bindable(false),
		title,
		subtitle = '',
		children,
		footer
	}: {
		open?: boolean;
		title: string;
		subtitle?: string;
		children: Snippet;
		footer?: Snippet;
	} = $props();
</script>

<Dialog.Root bind:open>
	<Dialog.Portal>
		<Dialog.Overlay class="sheet-overlay fixed inset-0 z-40 bg-[rgb(10_14_26/0.35)]" />
		<Dialog.Content
			class="sheet fixed inset-x-0 bottom-0 z-50 flex max-h-[92dvh] flex-col rounded-t-xl bg-surface shadow-overlay outline-none
				sm:inset-y-0 sm:left-auto sm:right-0 sm:max-h-none sm:w-[440px] sm:rounded-none sm:border-l sm:border-line"
		>
			<header class="flex items-start gap-3 border-b border-line px-5 py-3.5">
				<div class="min-w-0 flex-1">
					<Dialog.Title class="text-base font-semibold">{title}</Dialog.Title>
					{#if subtitle}
						<Dialog.Description class="text-[13px] text-muted">{subtitle}</Dialog.Description>
					{/if}
				</div>
				<Dialog.Close class="btn-icon -mr-2" aria-label={$t('common.close')}>
					<X size={18} />
				</Dialog.Close>
			</header>
			<div class="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 py-5">
				{@render children()}
			</div>
			{#if footer}
				<footer
					class="flex items-center justify-end gap-2 border-t border-line bg-subtle px-5 py-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]"
				>
					{@render footer()}
				</footer>
			{/if}
		</Dialog.Content>
	</Dialog.Portal>
</Dialog.Root>

<style>
	:global(.sheet[data-state='open']) {
		animation: rise 0.24s ease-out;
	}
	:global(.sheet-overlay[data-state='open']) {
		animation: fade 0.2s ease-out;
	}
	@keyframes -global-rise {
		from {
			transform: translateY(100%);
		}
	}
	@keyframes -global-fade {
		from {
			opacity: 0;
		}
	}
	@media (min-width: 640px) {
		:global(.sheet[data-state='open']) {
			animation-name: slide;
		}
	}
	@keyframes -global-slide {
		from {
			transform: translateX(calc(100% + 1rem));
		}
	}
	@media (prefers-reduced-motion: reduce) {
		:global(.sheet[data-state='open']) {
			animation: fade 0.15s;
		}
	}
</style>
