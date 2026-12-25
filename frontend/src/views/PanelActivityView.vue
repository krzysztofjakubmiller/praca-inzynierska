<script setup lang="ts">
import ActivityList from '@/components/panel/ActivityList.vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import { panelApi } from '@/panel/api'
import '@/assets/panel.css'
</script>

<template>
  <main class="panel">
    <PanelTabs />
    <section class="panel__card">
      <h2>Kto kiedy był w aplikacji</h2>
      <ActivityList :load="panelApi.activity" />
    </section>
  </main>
</template>
