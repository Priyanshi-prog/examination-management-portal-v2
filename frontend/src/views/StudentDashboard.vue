<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const stats = ref({}), upcoming = ref([]);
onMounted(async () => {
  stats.value = await api("/student/dashboard");
  upcoming.value = (await api("/student/bookings")).filter((b) => b.status === "Booked");
});
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>Student Dashboard</h3>
    <div class="row g-3 my-1">
      <div class="col-6 col-md-3"><div class="card text-center card-body"><h2>{{ stats.available_examinations }}</h2>Open for booking</div></div>
      <div class="col-6 col-md-3"><div class="card text-center card-body"><h2>{{ stats.upcoming }}</h2>Upcoming</div></div>
      <div class="col-6 col-md-3"><div class="card text-center card-body"><h2>{{ stats.completed }}</h2>Completed</div></div>
      <div class="col-6 col-md-3"><div class="card text-center card-body"><h2>{{ stats.published_results }}</h2>Results published</div></div>
    </div>
    <h5 class="mt-4">Upcoming examinations</h5>
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>Exam</th><th>Date</th><th>Time</th><th>Examiner</th></tr></thead>
      <tbody><tr v-for="b in upcoming" :key="b.id"><td>{{ b.exam_name }}</td><td>{{ b.date }}</td><td>{{ b.start_time }}-{{ b.end_time }}</td><td>{{ b.examiner }}</td></tr></tbody>
    </table></div>
  </div>
</template>