import { createRouter, createWebHistory } from "vue-router";
import { getToken, getUser } from "../api";

const routes = [
  { path: "/", redirect: "/login" },
  { path: "/login", component: () => import("../views/Login.vue") },
  { path: "/register", component: () => import("../views/Register.vue") },

  { path: "/admin", component: () => import("../views/AdminDashboard.vue"), meta: { role: "admin" } },
  { path: "/admin/courses", component: () => import("../views/AdminCourses.vue"), meta: { role: "admin" } },
  { path: "/admin/exams", component: () => import("../views/AdminExams.vue"), meta: { role: "admin" } },
  { path: "/admin/examiners", component: () => import("../views/AdminExaminers.vue"), meta: { role: "admin" } },
  { path: "/admin/bookings", component: () => import("../views/AdminBookings.vue"), meta: { role: "admin" } },

  { path: "/examiner", component: () => import("../views/ExaminerDashboard.vue"), meta: { role: "examiner" } },
  { path: "/examiner/slots", component: () => import("../views/ExaminerSlots.vue"), meta: { role: "examiner" } },
  { path: "/examiner/students", component: () => import("../views/ExaminerStudents.vue"), meta: { role: "examiner" } },

  { path: "/student", component: () => import("../views/StudentDashboard.vue"), meta: { role: "student" } },
  { path: "/student/exams", component: () => import("../views/StudentExams.vue"), meta: { role: "student" } },
  { path: "/student/bookings", component: () => import("../views/StudentBookings.vue"), meta: { role: "student" } },
  { path: "/student/profile", component: () => import("../views/StudentProfile.vue"), meta: { role: "student" } },
];

const router = createRouter({ history: createWebHistory(), routes });

router.beforeEach((to) => {
  const needed = to.meta.role;
  if (!needed) return true;
  const user = getUser();
  if (!getToken() || !user) return "/login";
  if (user.role !== needed) return "/" + user.role;
  return true;
});

export default router;