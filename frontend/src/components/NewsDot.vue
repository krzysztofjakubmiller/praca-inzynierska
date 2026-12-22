<script setup lang="ts">
defineProps<{ label: string }>()
</script>

<template>
  <span class="news-dot" role="img" :aria-label="label"></span>
</template>

<style scoped>
.news-dot {
  flex: none;
  width: 0.6rem;
  height: 0.6rem;
  border-radius: 999px;
  background: var(--line-3);
  animation: news-dot 1.4s ease-in-out infinite alternate;
}

@keyframes news-dot {
  to {
    background: var(--line-6);
  }
}

@media (prefers-reduced-motion: reduce) {
  .news-dot {
    animation: none;
  }
}
</style>
