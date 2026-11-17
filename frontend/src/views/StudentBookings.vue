<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const rows = ref([]), err = ref("");
async function load() { rows.value = await api("/student/bookings"); }
onMounted(load);
async function cancel(b) {
  err.value = "";
  if (!confirm("Cancel this booking?")) return;
  try { await api("/student/bookings/" + b.id + "/cancel", "PUT"); load(); } catch (e) { err.value = e.message; }
}
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>My Bookings & Examination History</h3>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>Exam</th><th>Course</th><th>Date</th><th>Time</th><th>Examiner</th><th>Status</th><th>Result</th><th>Feedback</th><th></th></tr></thead>
      <tbody><tr v-for="b in rows" :key="b.id">
        <td>{{ b.exam_name }}</td><td>{{ b.course }}</td><td>{{ b.date }}</td><td>{{ b.start_time }}-{{ b.end_time }}</td>
        <td>{{ b.examiner }}</td><td>{{ b.status }}</td>
        <td><span v-if="b.marks !== null">{{ b.marks }} / {{ b.max_marks }}</span></td><td>{{ b.remarks }}</td>
        <td><button v-if="b.status === 'Booked'" class="btn btn-sm btn-outline-danger" @click="cancel(b)">Cancel</button></td>
      </tr></tbody>
    </table></div>
  </div>
</template>