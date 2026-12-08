<script lang="ts">
	import { AlertDialog } from 'bits-ui';
	import { t } from 'svelte-i18n';
	import { answer, confirmState } from './confirm.svelte';
</script>

<AlertDialog.Root
	open={!!confirmState.request}
	onOpenChange={(open) => {
		if (!open) answer(false);
	}}
>
	<AlertDialog.Portal>
		<AlertDialog.Overlay class="fixed inset-0 z-[60] bg-[rgb(10_14_26/0.35)]" />
		<AlertDialog.Content
			class="fixed left-1/2 top-1/2 z-[70] w-[min(26rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 overflow-hidden rounded-card border border-line bg-raised shadow-overlay"
		>
			<div class="p-5">
				<AlertDialog.Title class="text-base font-semibold"
					>{confirmState.request?.title}</AlertDialog.Title
				>
				{#if confirmState.request?.message}
					<AlertDialog.Description class="mt-1.5 text-muted">
						{confirmState.request.message}
					</AlertDialog.Description>
				{/if}
			</div>
			<div class="flex justify-end gap-2 border-t border-line bg-subtle px-5 py-3">
				<AlertDialog.Cancel class="btn-secondary">{$t('common.cancel')}</AlertDialog.Cancel>
				<button class="btn-danger" onclick={() => answer(true)}
					>{confirmState.request?.action}</button
				>
			</div>
		</AlertDialog.Content>
	</AlertDialog.Portal>
</AlertDialog.Root>
