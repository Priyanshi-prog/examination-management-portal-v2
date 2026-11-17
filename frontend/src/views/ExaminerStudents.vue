<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const rows = ref([]), exams = ref([]), err = ref("");
const current = ref(null), scores = ref({}), remarks = ref("");
async function load() { rows.value = await api("/examiner/students"); }
onMounted(async () => { exams.value = await api("/examiner/examinations"); load(); });
const rubricsOf = (b) => (exams.value.find((e) => e.id === b.examination_id) || { rubrics: [] }).rubrics;
function open(b) { current.value = b; scores.value = {}; remarks.value = b.remarks || ""; err.value = ""; }
async function submit() {
  err.value = "";
  const list = rubricsOf(current.value).map((r) => ({ rubric_id: r.id, marks: scores.value[r.id] }));
  try {
    await api("/examiner/evaluate/" + current.value.id, "POST", { scores: list, remarks: remarks.value });
    current.value = null; load();
  } catch (e) { err.value = e.message; }
}
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>Booked Students</h3>
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>Student</th><th>Exam</th><th>Date</th><th>Time</th><th>Status</th><th>Marks</th><th></th></tr></thead>
      <tbody><tr v-for="b in rows" :key="b.id">
        <td>{{ b.student_name }}</td><td>{{ b.exam_name }}</td><td>{{ b.date }}</td><td>{{ b.start_time }}</td>
        <td>{{ b.status }}</td><td>{{ b.marks }}</td>
        <td><button class="btn btn-sm btn-primary" @click="open(b)">{{ b.status === "Completed" ? "Re-evaluate" : "Evaluate" }}</button></td>
      </tr></tbody>
    </table></div>

    <div v-if="current" class="card card-body mt-3">
      <h5>Evaluate {{ current.student_name }} - {{ current.exam_name }}</h5>
      <div v-if="err" class="alert alert-danger">{{ err }}</div>
      <div v-for="r in rubricsOf(current)" :key="r.id" class="row mb-2">
        <label class="col-md-4">{{ r.criterion_name }} (max {{ r.max_marks }})</label>
        <div class="col-md-3"><input v-model.number="scores[r.id]" type="number" min="0" :max="r.max_marks" class="form-control"></div>
      </div>
      <textarea v-model="remarks" class="form-control mb-2" placeholder="Remarks"></textarea>
      <div><button class="btn btn-success me-2" @click="submit">Submit marks</button>
        <button class="btn btn-link" @click="current = null">Cancel</button></div>
    </div>
  </div>
</template>