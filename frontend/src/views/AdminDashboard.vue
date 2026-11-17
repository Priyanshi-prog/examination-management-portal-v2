<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const s = ref({ by_status: {} });
const cards = [
  ["courses", "Courses", "📚"], ["examinations", "Examinations", "📝"],
  ["examiners", "Examiners", "🧑‍🏫"], ["students", "Students", "🎓"],
  ["slots", "Examination Slots", "🕒"], ["bookings", "Bookings", "✅"],
];
onMounted(async () => { s.value = await api("/admin/stats"); });
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>Admin Dashboard</h3>
    <p class="text-muted">Overview of the whole examination system.</p>
    <div class="row g-3">
      <div v-for="c in cards" :key="c[0]" class="col-6 col-md-4">
        <div class="card stat-card text-center card-body">
          <div style="font-size: 1.6rem">{{ c[2] }}</div>
          <h2>{{ s[c[0]] }}</h2><div class="text-muted">{{ c[1] }}</div>
        </div>
      </div>
    </div>

    <h5 class="mt-4">Needs your attention</h5>
    <div class="row g-3">
      <div class="col-md-4"><div class="alert alert-warning mb-0">⏳ <b>{{ s.pending_evaluations }}</b> bookings waiting for evaluation</div></div>
      <div class="col-md-4"><div class="alert alert-info mb-0">📢 <b>{{ s.results_to_publish }}</b> closed exams with unpublished results</div></div>
      <div class="col-md-4"><div class="alert alert-secondary mb-0">🈵 <b>{{ s.full_slots }}</b> slots are full</div></div>
    </div>

    <h5 class="mt-4">Examinations by status</h5>
    <div class="d-flex flex-wrap gap-2">
      <span v-for="(n, st) in s.by_status" :key="st" class="badge bg-primary fs-6">{{ st }}: {{ n }}</span>
      <span v-if="!Object.keys(s.by_status).length" class="text-muted">No examinations yet.</span>
    </div>
  </div>
</template>