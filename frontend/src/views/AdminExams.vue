
<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";

const exams = ref([]);
const courses = ref([]);
const examiners = ref([]);

const q = ref("");
const err = ref("");
const success = ref("");
const loading = ref(false);

const types = ["Viva", "Practical", "Project Demo", "Assessment"];

const statuses = [
  "Draft",
  "Slot Creation",
  "Booking Open",
  "Closed",
  "Completed"
];

function blankForm() {
  return {
    id: null,
    course_id: "",
    name: "",
    exam_type: "Viva",
    duration_minutes: 30,
    max_marks: 100,
    instructions: "",
    slot_creation_start: "",
    slot_creation_end: "",
    booking_start: "",
    booking_end: "",
    status: "Draft",
    examiner_ids: []
  };
}

const form = ref(blankForm());

const rubricExam = ref(null);
const rubrics = ref([]);

const rb = ref({
  criterion_name: "",
  max_marks: 10,
  weightage: 0
});

// Load examinations
async function load() {
  loading.value = true;

  try {
    exams.value = await api(
      "/admin/examinations?q=" + encodeURIComponent(q.value)
    );
  } catch (e) {
    err.value = e.message || "Unable to load examinations.";
  } finally {
    loading.value = false;
  }
}

// Initial loading
onMounted(async () => {
  try {
    courses.value = await api("/admin/courses");

    examiners.value = (await api("/admin/examiners"))
      .filter((x) => x.status === "Approved");

    await load();
  } catch (e) {
    err.value = e.message || "Unable to load page data.";
  }
});

// Validate examination form
function validateForm() {
  const f = form.value;

  if (!f.course_id) {
    return "Please select a course.";
  }

  if (!f.name.trim()) {
    return "Please enter an examination name.";
  }

  if (!Number.isFinite(Number(f.duration_minutes)) ||
      Number(f.duration_minutes) <= 0) {
    return "Duration must be greater than zero.";
  }

  if (!Number.isFinite(Number(f.max_marks)) ||
      Number(f.max_marks) <= 0) {
    return "Maximum marks must be greater than zero.";
  }

  if (
    f.slot_creation_start &&
    f.slot_creation_end &&
    f.slot_creation_start > f.slot_creation_end
  ) {
    return "Slot creation end date cannot be before its start date.";
  }

  if (
    f.booking_start &&
    f.booking_end &&
    f.booking_start > f.booking_end
  ) {
    return "Booking end date cannot be before its start date.";
  }

  return "";
}

// Create or update examination
async function save() {
  err.value = "";
  success.value = "";

  const validationError = validateForm();

  if (validationError) {
    err.value = validationError;
    return;
  }

  try {
    const payload = {
      ...form.value,
      course_id: Number(form.value.course_id),
      duration_minutes: Number(form.value.duration_minutes),
      max_marks: Number(form.value.max_marks),
      examiner_ids: form.value.examiner_ids.map(Number)
    };

    if (form.value.id) {
      await api(
        "/admin/examinations/" + form.value.id,
        "PUT",
        payload
      );

      success.value = "Examination updated successfully.";
    } else {
      await api("/admin/examinations", "POST", payload);

      success.value = "Examination created successfully.";
    }

    form.value = blankForm();

    await load();

  } catch (e) {
    err.value = e.message || "Unable to save examination.";
  }
}

// Edit examination
function edit(e) {
  form.value = {
    ...e,

    course_id: e.course_id,
    duration_minutes: Number(e.duration_minutes),
    max_marks: Number(e.max_marks),

    instructions: e.instructions || "",

    slot_creation_start: e.slot_creation_start || "",
    slot_creation_end: e.slot_creation_end || "",

    booking_start: e.booking_start || "",
    booking_end: e.booking_end || "",

    examiner_ids: (e.examiners || []).map((x) => x.id)
  };

  err.value = "";
  success.value = "";
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// Cancel editing
function cancelEdit() {
  form.value = blankForm();
  err.value = "";
  success.value = "";
}

// Delete examination
async function remove(e) {
  if (!confirm("Are you sure you want to delete " + e.name + "?")) {
    return;
  }

  err.value = "";
  success.value = "";

  try {
    await api("/admin/examinations/" + e.id, "DELETE");

    success.value = "Examination deleted successfully.";

    await load();

  } catch (x) {
    err.value = x.message || "Unable to delete examination.";
  }
}

// Publish or unpublish results
async function publish(e) {
  err.value = "";
  success.value = "";

  try {
    await api(
      "/admin/examinations/" + e.id + "/publish",
      "PUT",
      { publish: !e.results_published }
    );

    success.value = e.results_published
      ? "Results unpublished."
      : "Results published.";

    await load();

  } catch (x) {
    err.value = x.message || "Unable to update publication status.";
  }
}

// Open examination rubrics
async function openRubrics(e) {
  err.value = "";
  rubricExam.value = e;

  try {
    const result = await api("/admin/examinations/" + e.id);

    rubrics.value = result.rubrics || [];

  } catch (x) {
    err.value = x.message || "Unable to load rubrics.";
  }
}

// Add rubric
async function addRubric() {
  err.value = "";
  success.value = "";

  if (!rb.value.criterion_name.trim()) {
    err.value = "Please enter a criterion name.";
    return;
  }

  if (Number(rb.value.max_marks) <= 0) {
    err.value = "Maximum marks must be greater than zero.";
    return;
  }

  if (
    Number(rb.value.weightage) < 0 ||
    Number(rb.value.weightage) > 100
  ) {
    err.value = "Weightage must be between 0 and 100.";
    return;
  }

  try {
    await api(
      "/admin/examinations/" + rubricExam.value.id + "/rubrics",
      "POST",
      {
        ...rb.value,
        max_marks: Number(rb.value.max_marks),
        weightage: Number(rb.value.weightage)
      }
    );

    rb.value = {
      criterion_name: "",
      max_marks: 10,
      weightage: 0
    };

    success.value = "Rubric added successfully.";

    await openRubrics(rubricExam.value);

  } catch (e) {
    err.value = e.message || "Unable to add rubric.";
  }
}

// Delete rubric
async function delRubric(r) {
  if (!confirm("Remove this rubric criterion?")) return;

  err.value = "";

  try {
    await api("/admin/rubrics/" + r.id, "DELETE");

    success.value = "Rubric removed successfully.";

    await openRubrics(rubricExam.value);

  } catch (e) {
    err.value = e.message || "Unable to remove rubric.";
  }
}
</script>

<template>
  <NavBar />

  <div class="container py-4">

    <!-- Page heading -->
    <div class="mb-4">
      <h2 class="fw-bold">Examination Management</h2>
      <p class="text-muted mb-0">
        Create examinations, configure scheduling, assign examiners
        and manage evaluation rubrics.
      </p>
    </div>

    <!-- Alerts -->
    <div v-if="err" class="alert alert-danger alert-dismissible">
      {{ err }}
      <button
        type="button"
        class="btn-close"
        @click="err = ''"
      ></button>
    </div>

    <div v-if="success" class="alert alert-success alert-dismissible">
      {{ success }}
      <button
        type="button"
        class="btn-close"
        @click="success = ''"
      ></button>
    </div>

    <!-- Create / Edit Examination -->
    <div class="card shadow-sm mb-4">
      <div class="card-body">

        <div class="mb-4">
          <h4 class="fw-bold mb-1">
            {{ form.id ? "Edit Examination" : "Create Examination" }}
          </h4>

          <p class="text-muted small mb-0">
            Enter the examination details and scheduling information.
          </p>
        </div>

        <!-- Basic details -->
        <h6 class="fw-bold text-primary mb-3">
          1. Examination Details
        </h6>

        <div class="row g-3">

          <div class="col-md-4">
            <label class="form-label fw-semibold">
              Course <span class="text-danger">*</span>
            </label>

            <select
              v-model="form.course_id"
              class="form-select"
              :disabled="!!form.id"
            >
              <option value="" disabled>Select a course</option>

              <option
                v-for="c in courses"
                :key="c.id"
                :value="c.id"
              >
                {{ c.code }} - {{ c.name }}
              </option>
            </select>
          </div>

          <div class="col-md-4">
            <label class="form-label fw-semibold">
              Examination name <span class="text-danger">*</span>
            </label>

            <input
              v-model="form.name"
              class="form-control"
              placeholder="e.g. MAD2 Project Viva"
            />
          </div>

          <div class="col-md-4">
            <label class="form-label fw-semibold">
              Examination type
            </label>

            <select v-model="form.exam_type" class="form-select">
              <option v-for="t in types" :key="t" :value="t">
                {{ t }}
              </option>
            </select>
          </div>

          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Duration (minutes) <span class="text-danger">*</span>
            </label>

            <input
              v-model.number="form.duration_minutes"
              type="number"
              min="1"
              class="form-control"
              placeholder="Enter duration in minutes"
            />

            <div class="form-text">
              Expected duration of each examination session.
            </div>
          </div>

          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Maximum marks <span class="text-danger">*</span>
            </label>

            <input
              v-model.number="form.max_marks"
              type="number"
              min="1"
              class="form-control"
              placeholder="Enter maximum marks"
            />

            <div class="form-text">
              Highest possible score for this examination.
            </div>
          </div>

        </div>

        <hr class="my-4" />

        <!-- Scheduling -->
        <h6 class="fw-bold text-primary mb-3">
          2. Scheduling & Booking Period
        </h6>

        <div class="row g-3">

          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Slot creation start date
            </label>

            <input
              v-model="form.slot_creation_start"
              type="date"
              class="form-control"
            />

            <div class="form-text">
              First date on which examiners can create slots.
            </div>
          </div>

          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Slot creation end date
            </label>

            <input
              v-model="form.slot_creation_end"
              type="date"
              class="form-control"
            />

            <div class="form-text">
              Last date for creating examination slots.
            </div>
          </div>

          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Student booking start date
            </label>

            <input
              v-model="form.booking_start"
              type="date"
              class="form-control"
            />

            <div class="form-text">
              Date from which students can book slots.
            </div>
          </div>

          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Student booking end date
            </label>

            <input
              v-model="form.booking_end"
              type="date"
              class="form-control"
            />

            <div class="form-text">
              Last date on which students can book slots.
            </div>
          </div>

        </div>

        <hr class="my-4" />

        <!-- Other settings -->
        <h6 class="fw-bold text-primary mb-3">
          3. Other Settings
        </h6>

        <div class="row g-3">

          <div class="col-md-4">
            <label class="form-label fw-semibold">
              Examination status
            </label>

            <select v-model="form.status" class="form-select">
              <option v-for="s in statuses" :key="s" :value="s">
                {{ s }}
              </option>
            </select>
          </div>

          <div class="col-md-8">
            <label class="form-label fw-semibold">
              Student instructions
            </label>

            <textarea
              v-model="form.instructions"
              class="form-control"
              rows="2"
              placeholder="e.g. Carry your laptop and college ID."
            ></textarea>
          </div>

        </div>

        <hr class="my-4" />

        <!-- Examiners -->
        <h6 class="fw-bold text-primary mb-3">
          4. Assign Examiners
        </h6>

        <p class="text-muted small">
          Select the approved examiners who will conduct this examination.
        </p>

        <div
          v-if="examiners.length === 0"
          class="alert alert-warning"
        >
          No approved examiners are currently available.
        </div>

        <div v-else class="row g-2">

          <div
            v-for="x in examiners"
            :key="x.id"
            class="col-md-4 col-sm-6"
          >
            <label
              class="border rounded p-2 w-100 d-flex align-items-center gap-2"
              style="cursor: pointer"
            >
              <input
                type="checkbox"
                class="form-check-input mt-0"
                :value="x.id"
                v-model="form.examiner_ids"
              />

              {{ x.name }}
            </label>
          </div>

        </div>

        <hr class="my-4" />

        <!-- Actions -->
        <div class="d-flex flex-wrap gap-2">

          <button
            class="btn btn-primary px-4"
            @click="save"
          >
            {{ form.id ? "Update Examination" : "Create Examination" }}
          </button>

          <button
            v-if="form.id"
            class="btn btn-outline-secondary"
            @click="cancelEdit"
          >
            Cancel Editing
          </button>

        </div>

      </div>
    </div>

    <!-- Examination list -->
    <div class="card shadow-sm">
      <div class="card-body">

        <div class="mb-3">
          <h4 class="fw-bold mb-1">All Examinations</h4>
          <p class="text-muted small mb-0">
            View and manage examinations, results and evaluation rubrics.
          </p>
        </div>

        <div class="mb-3">
          <label class="form-label fw-semibold">
            Search examinations
          </label>

          <input
            v-model="q"
            @input="load"
            class="form-control"
            placeholder="Search by examination name or ID..."
          />
        </div>

        <div v-if="exams.length === 0" class="alert alert-info">
          No examinations found.
        </div>

        <div v-else class="table-responsive">

          <table class="table table-hover align-middle">

            <thead class="table-light">
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Course</th>
                <th>Type</th>
                <th>Duration</th>
                <th>Maximum marks</th>
                <th>Status</th>
                <th>Examiners</th>
                <th>Results</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>

              <tr v-for="e in exams" :key="e.id">

                <td>{{ e.id }}</td>

                <td class="fw-semibold">
                  {{ e.name }}
                </td>

                <td>{{ e.course_name }}</td>

                <td>{{ e.exam_type }}</td>

                <td>{{ e.duration_minutes }} min</td>

                <td>{{ e.max_marks }}</td>

                <td>
                  <span
                    class="badge"
                    :class="{
                      'bg-success': e.status === 'Booking Open',
                      'bg-secondary': e.status === 'Closed',
                      'bg-primary': e.status === 'Completed',
                      'bg-warning text-dark': e.status === 'Draft' || e.status === 'Slot Creation'
                    }"
                  >
                    {{ e.status }}
                  </span>
                </td>

                <td>
                  {{ (e.slot_examiners || []).map((x) => x.name).join(", ") || "None" }}
                </td>

                <td>
                  <button
                    class="btn btn-sm"
                    :class="e.results_published
                      ? 'btn-success'
                      : 'btn-outline-secondary'"
                    @click="publish(e)"
                  >
                    {{ e.results_published ? "Published" : "Publish" }}
                  </button>
                </td>

                <td>
                  <div class="d-flex flex-wrap gap-1">

                    <button
                      class="btn btn-sm btn-outline-primary"
                      @click="edit(e)"
                    >
                      Edit
                    </button>

                    <button
                      class="btn btn-sm btn-outline-info"
                      @click="openRubrics(e)"
                    >
                      Rubrics
                    </button>

                    <button
                      class="btn btn-sm btn-outline-danger"
                      @click="remove(e)"
                    >
                      Delete
                    </button>

                  </div>
                </td>

              </tr>

            </tbody>
          </table>

        </div>

      </div>
    </div>

    <!-- Rubric management -->
    <div
      v-if="rubricExam"
      class="card shadow-sm mt-4"
    >
      <div class="card-body">

        <div class="d-flex justify-content-between align-items-center mb-3">

          <div>
            <h4 class="fw-bold mb-1">Evaluation Rubrics</h4>

            <p class="text-muted small mb-0">
              Examination: {{ rubricExam.name }}
            </p>
          </div>

          <button
            class="btn btn-outline-secondary btn-sm"
            @click="rubricExam = null"
          >
            Close
          </button>

        </div>

        <div v-if="rubrics.length === 0" class="alert alert-info">
          No evaluation criteria have been added yet.
        </div>

        <div v-else class="table-responsive">

          <table class="table table-hover align-middle">

            <thead class="table-light">
              <tr>
                <th>Criterion</th>
                <th>Maximum marks</th>
                <th>Weightage (%)</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>

              <tr v-for="r in rubrics" :key="r.id">

                <td>{{ r.criterion_name }}</td>

                <td>{{ r.max_marks }}</td>

                <td>{{ r.weightage }}%</td>

                <td>
                  <button
                    class="btn btn-sm btn-outline-danger"
                    @click="delRubric(r)"
                  >
                    Remove
                  </button>
                </td>

              </tr>

            </tbody>

          </table>

        </div>

        <hr class="my-4" />

        <h6 class="fw-bold mb-3">Add Evaluation Criterion</h6>

        <div class="row g-3">

          <div class="col-md-5">
            <label class="form-label fw-semibold">
              Criterion name
            </label>

            <input
              v-model="rb.criterion_name"
              class="form-control"
              placeholder="e.g. Code Understanding"
            />
          </div>

          <div class="col-md-3">
            <label class="form-label fw-semibold">
              Maximum marks
            </label>

            <input
              v-model.number="rb.max_marks"
              type="number"
              min="1"
              class="form-control"
            />
          </div>

          <div class="col-md-2">
            <label class="form-label fw-semibold">
              Weightage (%)
            </label>

            <input
              v-model.number="rb.weightage"
              type="number"
              min="0"
              max="100"
              class="form-control"
            />
          </div>

          <div class="col-md-2 d-flex align-items-end">

            <button
              class="btn btn-success w-100"
              @click="addRubric"
            >
              Add Criterion
            </button>

          </div>

        </div>

      </div>
    </div>

  </div>
</template>
