<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue";
import { api, download } from "../api";
import NavBar from "../components/NavBar.vue";
const rows = ref([]), err = ref(""), exportMsg = ref(""), exportFile = ref("");
let timer = null;
async function load() { rows.value = await api("/student/bookings"); }
onMounted(load);
onBeforeUnmount(() => clearInterval(timer));
async function cancel(b) {
  err.value = "";
  if (!confirm("Cancel this booking?")) return;
  try { await api("/student/bookings/" + b.id + "/cancel", "PUT"); load(); } catch (e) { err.value = e.message; }
}
async function startExport() {
  err.value = ""; exportFile.value = ""; exportMsg.value = "Export started. You will be notified when it is ready...";
  try {
    const { task_id } = await api("/student/export", "POST");
    clearInterval(timer);
    timer = setInterval(async () => {
      const s = await api("/student/export/" + task_id);
      if (s.state === "done") {
        clearInterval(timer);
        exportFile.value = s.file;
        exportMsg.value = "Export complete! Your CSV is ready.";
      } else if (s.state === "failed") {
        clearInterval(timer);
        exportMsg.value = "";
        err.value = "Export failed. Please try again.";
      }
    }, 2000);
  } catch (e) { exportMsg.value = ""; err.value = e.message; }
}
async function getFile() {
  try { await download("/student/export/download/" + exportFile.value, exportFile.value); }
  catch (e) { err.value = e.message; }
}
</script>
<template>
  <NavBar />
  <div class="container">
    <div class="d-flex justify-content-between align-items-center mb-2">
      <h3>My Bookings & Examination History</h3>
      <button class="btn btn-outline-primary" @click="startExport">Export history (CSV)</button>
    </div>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <div v-if="exportMsg" class="alert alert-info">
      {{ exportMsg }}
      <button v-if="exportFile" class="btn btn-sm btn-success ms-2" @click="getFile">Download CSV</button>
    </div>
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