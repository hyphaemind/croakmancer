<script lang="ts">
	import CroakmancerGame from '../game/CroakmancerGame.svelte';
	import { createHarness, type HarnessOptions } from './harness';
	const props: HarnessOptions = $props();
	const { controller } = createHarness(props);
</script>

<CroakmancerGame {controller} production={false} />
