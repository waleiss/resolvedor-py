<script lang="ts">
import Router, { location } from 'svelte-spa-router';
import Home from './lib/Home.svelte';
import Practice from './lib/Practice.svelte';
import Navbar from './lib/Navbar.svelte';
import ViewResults from './lib/ViewResults.svelte';
import Metrics from './lib/Metrics.svelte';
import ProblemsBank from './lib/ProblemsBank.svelte';
import Evaluate from './lib/Evaluate.svelte';

const routes = {
  '/': Home,
  '/pratica': Practice,
  '/resultados': ViewResults,
  '/metricas': Metrics,
  '/problemas': ProblemsBank,
  '/avaliar': Evaluate
};

const isHome = $derived($location === '/' || $location === '');
</script>

<div class="min-h-screen flex flex-col">
  {#if !isHome}
    <Navbar />
  {/if}
  <div class="flex flex-col flex-1">
    <Router {routes} />
  </div>
</div>
