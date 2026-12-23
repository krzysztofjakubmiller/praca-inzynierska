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
  background: #ffbe2e;
  animation: news-dot 1.4s ease-in-out infinite alternate;
}

@keyframes news-dot {
  to {
    background: #f5861f;
  }
}

@media (prefers-reduced-motion: reduce) {
  .news-dot {
    animation: none;
  }
}
</style>
