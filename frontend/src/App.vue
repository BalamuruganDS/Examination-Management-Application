<template>
  <div v-if="logoutError" class="alert alert-danger mb-0" role="alert">
    {{ logoutError }}
  </div>

  <div v-if="checkingSession" class="text-center mt-5">
    Checking login...
  </div>

  <Login v-else-if="currentPage === 'login'" @show-register="currentPage = 'register'" @login-success="handleLogin($event, true)" />

  <Register v-else-if="currentPage === 'register'" @show-login="currentPage = 'login'" />

  <AdminDashboard v-if="currentPage === 'admin'" :user="currentUser" :token="accessToken" @logout="logout" />

  

<ExaminerDashboard
  v-else-if="currentPage === 'examiner'"
  :user="currentUser"
  :token="accessToken"
  @logout="logout"
/>

  <StudentDashboard
  v-else-if="currentPage === 'student'"
  :user="currentUser"
  :token="accessToken"
  @logout="logout"
/>

  <div class="toast-container position-fixed top-0 end-0 p-3" role="status">
    <div v-if="showAdminWelcome" class="toast show admin-welcome-toast">
      <div class="toast-body d-flex align-items-center justify-content-between gap-3">
        <strong>Welcome back, admin!</strong>
        <button type="button" class="btn-close" aria-label="Dismiss welcome message" @click="showAdminWelcome = false"></button>
      </div>
    </div>
  </div>
</template>

<script>
import Login from "./components/Login.vue";
import Register from "./components/Register.vue";
import AdminDashboard from "./views/AdminDashboard.vue";
import ExaminerDashboard from "./views/ExaminerDashboard.vue";
import StudentDashboard from "./views/StudentDashboard.vue";
export default {
  name: "App",

  components: {
    Login,
    Register,
    AdminDashboard,
     ExaminerDashboard,
     StudentDashboard
  },

  data() {
    return {
      currentPage: "login",
      currentUser: null,
      accessToken: null,
      checkingSession: true,
      showAdminWelcome: false,
      loggingOut: false,
      logoutError: ""
    };
  },

  async mounted() {
    await this.checkSession();
  },

  methods: {
    async checkSession() {
      const token = sessionStorage.getItem("access_token");

      if (!token) {
        this.checkingSession = false;
        return;
      }

      try {
        const response = await fetch("http://localhost:5000/api/me", {
          headers: {
            Authorization: `Bearer ${token}`
          }
        });

        if (!response.ok) {
          sessionStorage.removeItem("access_token");
          return;
        }

        const data = await response.json();

        this.accessToken = token;
        this.handleLogin({
          user: data.user,
          access_token: token
        });

      } catch (error) {
        console.error("Authentication check failed:", error);
      } finally {
        this.checkingSession = false;
      }
    },

    handleLogin(loginData, isNewLogin = false) {
      this.currentUser = loginData.user;
      this.accessToken = loginData.access_token;

      sessionStorage.setItem(
        "access_token",
        this.accessToken
      );

      if (this.currentUser.role === "Admin") {
        this.currentPage = "admin";
        this.showAdminWelcome = isNewLogin;
      } else if (this.currentUser.role === "Examiner") {
        this.currentPage = "examiner";
      } else if (this.currentUser.role === "Student") {
        this.currentPage = "student";
      } else {
        this.clearSession();
      }
    },

    clearSession() {
      sessionStorage.removeItem("access_token");
      this.currentUser = null;
      this.accessToken = null;
      this.showAdminWelcome = false;
      this.currentPage = "login";
    },

    async logout() {
      if (this.loggingOut) return;

      this.loggingOut = true;
      this.logoutError = "";
      try {
        if (this.accessToken) {
          const response = await fetch("http://localhost:5000/api/logout", {
            method: "POST",
            headers: {
              Authorization: `Bearer ${this.accessToken}`
            }
          });
          // A 401 means the token has expired or is otherwise no longer accepted.
          if (!response.ok && response.status !== 401) {
            throw new Error(`Logout failed with status ${response.status}`);
          }
        }
        this.clearSession();
      } catch (error) {
        console.error("Logout request failed:", error);
        this.logoutError = "Could not log out. Please try again.";
        window.scrollTo(0, 0);
      } finally {
        this.loggingOut = false;
      }
    }
  }
};
</script>
