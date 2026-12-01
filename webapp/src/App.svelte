<script lang="ts">
import Router, { location, replace } from 'svelte-spa-router';
import { authStore } from './lib/authStore';
import Home from './lib/Home.svelte';
import Practice from './lib/Practice.svelte';
import Login from './lib/Login.svelte';
import Register from './lib/Register.svelte';
import Settings from './lib/Settings.svelte';
import Navbar from './lib/Navbar.svelte';
import Footer from './lib/Footer.svelte';
import ViewResults from './lib/ViewResults.svelte';
import Metrics from './lib/Metrics.svelte';
import ProblemsBank from './lib/ProblemsBank.svelte';
import Evaluate from './lib/Evaluate.svelte';

const routes = {
  '/': Home,
  '/login': Login,
  '/cadastro': Register,
  '/configuracoes': Settings,
  '/pratica': Practice,
  '/resultados': ViewResults,
  '/metricas': Metrics,
  '/problemas': ProblemsBank,
  '/avaliar': Evaluate
};

const isAuthRoute = $derived($location === '/login' || $location === '/cadastro');

const usesTutorLayout = $derived(
  $location === '/' ||
    $location === '' ||
    $location === '/pratica' ||
    $location === '/metricas' ||
    $location === '/configuracoes' ||
    isAuthRoute
);

$effect(() => {
  const user = $authStore;
  const authPage = isAuthRoute;

  if (!user && !authPage) {
    replace('/login');
  } else if (user && authPage) {
    replace('/');
  }
});
</script>

<div class="min-h-screen flex flex-col {usesTutorLayout ? 'tutor-surface bg-[#f8fafc]' : ''}">
  {#if !usesTutorLayout && $authStore}
    <Navbar />
  {/if}
  <div class="flex flex-col flex-1">
    {#if $authStore || isAuthRoute}
      <Router {routes} />
    {/if}
  </div>
  <Footer variant={usesTutorLayout ? 'tutor' : 'legacy'} />
</div>
