<template>
  <div class="auth-container">
    <div class="auth-card">
      <h2 class="text-center mb-2">Create Account</h2>
      <p class="text-center text-muted mb-4">
        Register as a student
      </p>

      <form @submit.prevent="register">
        <div class="mb-3">
          <label for="name" class="form-label">Full Name</label>
          <input id="name" v-model="name" type="text" class="form-control" placeholder="Enter your full name"
            required />
        </div>

        <div class="mb-3">
          <label for="register-email" class="form-label">
            Email Address
          </label>
          <input id="register-email" v-model="email" type="email" class="form-control" placeholder="Enter your email"
            required />
        </div>

        <div class="mb-3">
          <label for="roll-number" class="form-label">Roll Number</label>
          <input id="roll-number" v-model="roll_number" type="text" class="form-control"
            placeholder="Enter your roll number" required />
        </div>

        <div class="mb-3">
          <label for="department" class="form-label">Department</label>
          <input id="department" v-model="department" type="text" class="form-control"
            placeholder="Enter your department" required />
        </div>

        <div class="mb-3">
          <label class="form-label">Password</label>

          <div class="input-group">
            <input :type="showPassword ? 'text' : 'password'" class="form-control" v-model="password" minlength="8"
              placeholder="Create a password" required>

            <button type="button" class="btn btn-outline-secondary" @click="showPassword = !showPassword">
              <i :class="showPassword ? 'bi bi-eye-slash' : 'bi bi-eye'"></i>
            </button>
          </div>
        </div>

        <p v-if="message" class="text-success">{{ message }}</p>
        <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>

        <button type="submit" class="btn btn-primary w-100" :disabled="loading">
          {{ loading ? "Creating account..." : "Register" }}
        </button>
      </form>

      <p class="text-center mt-4 mb-0">
        Already have an account?
        <button class="auth-link" @click="$emit('show-login')">
          Login
        </button>
      </p>
    </div>
  </div>
</template>

<script>
export default {
  name: "Register",

  emits: ["show-login"],

  data() {
    return {
      name: "",
      email: "",
      roll_number: "",
      department: "",
      password: "",
      message: "",
      errorMessage: "",
      loading: false,
      showPassword: false
    };
  },

  methods: {
    async register() {
      this.message = "";
      this.errorMessage = "";
      this.loading = true;

      try {
        const response = await fetch("http://127.0.0.1:5000/api/register", {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            name: this.name,
            email: this.email,
            roll_number: this.roll_number,
            department: this.department,
            password: this.password
          })
        });

        const data = await response.json();



        if (!response.ok) {
          this.errorMessage = data.message || "Registration failed";
          return;
        }
        this.message = data.message || "Registration successful";

        setTimeout(() => {
          this.$emit("show-login");
        }, 1000);

        this.name = "";
        this.email = "";
        this.roll_number = "";
        this.department = "";
        this.password = "";
      } catch (error) {
        this.errorMessage = "Unable to connect to the server.";
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>