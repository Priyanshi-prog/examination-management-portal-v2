import { createRouter, createWebHistory } from "vue-router";
import { getToken, getUser } from "../api";
import Login from "../views/Login.vue";
import Register from "../views/Register.vue";
import AdminDashboard from "../views/AdminDashboard.vue";
import ExaminerDashboard from "../views/ExaminerDashboard.vue";
import StudentDashboard from "../views/StudentDashboard.vue";

const routes = [
  { path: "/", redirect: "/login" },
  { path: "/login", component: Login },
  { path: "/register", component: Register },
  { path: "/admin", component: AdminDashboard, meta: { role: "admin" } },
  { path: "/examiner", component: ExaminerDashboard, meta: { role: "examiner" } },
  { path: "/student", component: StudentDashboard, meta: { role: "student" } },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

// Runs before every page change
router.beforeEach((to) => {
  const neededRole = to.meta.role;
  if (!neededRole) return true;               // public page (login/register)

  const user = getUser();
  if (!getToken() || !user) return "/login";  // not logged in
  if (user.role !== neededRole) return "/" + user.role; // wrong dashboard
  return true;
});

export default router;