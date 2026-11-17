<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const exams = ref([]), courses = ref([]), examiners = ref([]), q = ref(""), err = ref("");
const types = ["Viva", "Practical", "Project Demo", "Assessment"];
const statuses = ["Draft", "Slot Creation", "Booking Open", "Closed", "Completed"];
const blank = { id: null, course_id: "", name: "", exam_type: "Viva", duration_minutes: 30, max_marks: 100,
  instructions: "", slot_creation_start: "", slot_creation_end: "", booking_start: "", booking_end: "",
  status: "Draft", examiner_ids: [] };
const form = ref({ ...blank });
const rubricExam = ref(null), rubrics = ref([]);
const rb = ref({ criterion_name: "", max_marks: 10, weightage: 0 });

async function load() { exams.value = await api("/admin/examinations?q=" + encodeURIComponent(q.value)); }
onMounted(async () => {
  courses.value = await api("/admin/courses");
  examiners.value = (await api("/admin/examiners")).filter((x) => x.status === "Approved");
  load();
});
async function save() {
  err.value = "";
  try {
    if (form.value.id) await api("/admin/examinations/" + form.value.id, "PUT", form.value);
    else await api("/admin/examinations", "POST", form.value);
    form.value = { ...blank, examiner_ids: [] }; load();
  } catch (e) { err.value = e.message; }
}
function edit(e) {
  form.value = { ...e, instructions: e.instructions || "",
    slot_creation_start: e.slot_creation_start || "", slot_creation_end: e.slot_creation_end || "",
    booking_start: e.booking_start || "", booking_end: e.booking_end || "",
    examiner_ids: e.examiners.map((x) => x.id) };
  window.scrollTo(0, 0);
}
async function remove(e) {
  if (!confirm("Delete " + e.name + "?")) return;
  try { await api("/admin/examinations/" + e.id, "DELETE"); load(); } catch (x) { err.value = x.message; }
}
async function publish(e) {
  await api("/admin/examinations/" + e.id + "/publish", "PUT", { publish: !e.results_published }); load();
}
async function openRubrics(e) {
  rubricExam.value = e;
  rubrics.value = (await api("/admin/examinations/" + e.id)).rubrics;
}
async function addRubric() {
  err.value = "";
  try {
    await api("/admin/examinations/" + rubricExam.value.id + "/rubrics", "POST", rb.value);
    rb.value = { criterion_name: "", max_marks: 10, weightage: 0 }; openRubrics(rubricExam.value);
  } catch (e) { err.value = e.message; }
}
async function delRubric(r) { await api("/admin/rubrics/" + r.id, "DELETE"); openRubrics(rubricExam.value); }
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>Examinations</h3>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <div class="card card-body mb-4">
      <div class="row g-2">
        <div class="col-md-3"><select v-model.number="form.course_id" class="form-select" :disabled="!!form.id">
          <option value="">Course...</option><option v-for="c in courses" :key="c.id" :value="c.id">{{ c.code }} - {{ c.name }}</option></select></div>
        <div class="col-md-3"><input v-model="form.name" class="form-control" placeholder="Examination name"></div>
        <div class="col-md-2"><select v-model="form.exam_type" class="form-select"><option v-for="t in types" :key="t">{{ t }}</option></select></div>
        <div class="col-md-2"><input v-model="form.duration_minutes" type="number" class="form-control" placeholder="Minutes"></div>
        <div class="col-md-2"><input v-model="form.max_marks" type="number" class="form-control" placeholder="Max marks"></div>
        <div class="col-md-3"><label class="small">Slot creation start</label><input v-model="form.slot_creation_start" type="date" class="form-control"></div>
        <div class="col-md-3"><label class="small">Slot creation end</label><input v-model="form.slot_creation_end" type="date" class="form-control"></div>
        <div class="col-md-3"><label class="small">Booking start</label><input v-model="form.booking_start" type="date" class="form-control"></div>
        <div class="col-md-3"><label class="small">Booking end</label><input v-model="form.booking_end" type="date" class="form-control"></div>
        <div class="col-md-3"><label class="small">Status</label><select v-model="form.status" class="form-select"><option v-for="s in statuses" :key="s">{{ s }}</option></select></div>
        <div class="col-md-9"><label class="small">Instructions</label><input v-model="form.instructions" class="form-control"></div>
        <div class="col-12"><span class="small me-2">Assigned examiners:</span>
          <label v-for="x in examiners" :key="x.id" class="me-3"><input type="checkbox" :value="x.id" v-model="form.examiner_ids"> {{ x.name }}</label></div>
        <div class="col-12"><button class="btn btn-primary" @click="save">{{ form.id ? "Update" : "Create" }} examination</button>
          <button v-if="form.id" class="btn btn-link" @click="form = { ...blank, examiner_ids: [] }">Cancel edit</button></div>
      </div>
    </div>

    <input v-model="q" @input="load" class="form-control mb-3" placeholder="Search by name or ID">
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>ID</th><th>Name</th><th>Course</th><th>Type</th><th>Status</th><th>Examiners</th><th>Results</th><th></th></tr></thead>
      <tbody><tr v-for="e in exams" :key="e.id">
        <td>{{ e.id }}</td><td>{{ e.name }}</td><td>{{ e.course_name }}</td><td>{{ e.exam_type }}</td><td>{{ e.status }}</td>
        <td>{{ e.examiners.map((x) => x.name).join(", ") }}</td>
        <td><button class="btn btn-sm" :class="e.results_published ? 'btn-success' : 'btn-outline-secondary'" @click="publish(e)">{{ e.results_published ? "Published" : "Publish" }}</button></td>
        <td class="text-nowrap"><button class="btn btn-sm btn-outline-primary me-1" @click="edit(e)">Edit</button>
          <button class="btn btn-sm btn-outline-info me-1" @click="openRubrics(e)">Rubrics</button>
          <button class="btn btn-sm btn-outline-danger" @click="remove(e)">Delete</button></td>
      </tr></tbody>
    </table></div>

    <div v-if="rubricExam" class="card card-body mt-3">
      <h5>Rubrics for {{ rubricExam.name }}</h5>
      <table class="table table-sm"><thead><tr><th>Criterion</th><th>Max marks</th><th>Weightage %</th><th></th></tr></thead>
        <tbody><tr v-for="r in rubrics" :key="r.id"><td>{{ r.criterion_name }}</td><td>{{ r.max_marks }}</td><td>{{ r.weightage }}</td>
          <td><button class="btn btn-sm btn-outline-danger" @click="delRubric(r)">Remove</button></td></tr></tbody></table>
      <div class="row g-2">
        <div class="col-md-5"><label class="small">Criterion name</label>
            <input v-model="rb.criterion_name" class="form-control" placeholder="e.g. Code Understanding"></div>
        <div class="col-md-2"><label class="small">Max marks</label>
            <input v-model="rb.max_marks" type="number" class="form-control"></div>
        <div class="col-md-2"><label class="small">Weightage %</label>
            <input v-model="rb.weightage" type="number" class="form-control"></div>
        <div class="col-md-3 d-flex align-items-end"><button class="btn btn-success w-100" @click="addRubric">Add criterion</button></div>
      </div>
    </div>
  </div>
</template>