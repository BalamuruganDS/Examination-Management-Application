<template>
  <div class="examiner-layout">
    <aside class="examiner-sidebar">
      <div class="examiner-brand">
        <h4>EMP</h4>
        <small>Examination Portal</small>
      </div>

      <div class="examiner-menu">
        <p class="examiner-menu-heading">MAIN MENU</p>
        <button v-for="item in menuItems" :key="item.id" class="examiner-menu-item"
          :class="{ active: activeSection === item.id }" @click="openSection(item.id)">
          {{ item.label }}
        </button>
      </div>

      <div class="examiner-sidebar-footer">
        <button class="examiner-logout" @click="$emit('logout')">Logout</button>
      </div>
    </aside>

    <main class="examiner-main">
      <header class="examiner-header">
        <div>
          <h3>{{ currentTitle }}</h3>
          <p>Welcome, {{ profileForm.name || user.name }}</p>
        </div>
        <div class="examiner-user">
          <strong>{{ profileForm.name || user.name }}</strong>
          <small>Examiner</small>
        </div>
      </header>

      <div v-if="message.text" class="alert" :class="message.type" role="alert">
        {{ message.text }}
        <button type="button" class="btn-close float-end" @click="message.text = ''"></button>
      </div>

      <div v-if="loading" class="examiner-loading">Loading examiner workspace...</div>

      <template v-else>
        <!-- Dashboard -->
        <section v-if="activeSection === 'dashboard'">
          <h5 class="examiner-section-title">Overview</h5>
          <div class="row g-3 mb-4">
            <div class="col-sm-6 col-xl">
              <div class="examiner-stat-card">
                <span>Assigned Examinations</span>
                <strong>{{ summary.assigned_examinations }}</strong>
              </div>
            </div>
            <div class="col-sm-6 col-xl">
              <div class="examiner-stat-card">
                <span>My Slots</span>
                <strong>{{ summary.total_slots }}</strong>
              </div>
            </div>
            <div class="col-sm-6 col-xl">
              <div class="examiner-stat-card">
                <span>Booked Students</span>
                <strong>{{ summary.booked_students }}</strong>
              </div>
            </div>
            <div class="col-sm-6 col-xl">
              <div class="examiner-stat-card">
                <span>Pending Evaluations</span>
                <strong>{{ summary.pending_evaluations }}</strong>
              </div>
            </div>
            <div class="col-sm-6 col-xl">
              <div class="examiner-stat-card">
                <span>Completed Examinations</span>
                <strong>{{ summary.completed_examinations }}</strong>
              </div>
            </div>
          </div>

          <div class="examiner-panel">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h5>Upcoming Slots</h5>
              <button class="btn btn-sm btn-outline-primary" @click="openSection('slots')">
                View all slots
              </button>
            </div>
            <div v-if="upcomingSlots.length === 0" class="examiner-empty">
              No upcoming slots.
            </div>
            <div v-else class="table-responsive">
              <table class="table table-hover align-middle">
                <thead>
                  <tr>
                    <th>Examination</th>
                    <th>Date</th>
                    <th>Time</th>
                    <th>Students</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="slot in upcomingSlots" :key="slot.id">
                    <td>{{ slot.examination_name }}</td>
                    <td>{{ formatDate(slot.date) }}</td>
                    <td>{{ formatTime(slot.start_time) }} - {{ formatTime(slot.end_time) }}</td>
                    <td>{{ slot.booked_seats }} / {{ slot.maximum_student_capacity }}</td>
                    <td><span class="examiner-status" :class="statusClass(slot.status)">{{ slot.status }}</span></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- Assigned Examinations -->
        <section v-else-if="activeSection === 'examinations'">
          <div class="examiner-panel mt-4">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <div>
                <h5 class="mb-1">Examination List</h5>
                <p class="text-muted mb-0">
                  Overview of all examinations assigned to you.
                </p>
              </div>
              <span class="text-muted small">
                Total: {{ examinations.length }}
              </span>
            </div>

            <div v-if="examinations.length === 0" class="examiner-empty">
              No examinations available.
            </div>

            <div v-else class="table-responsive">
              <table class="table table-hover align-middle">
                <thead>
                  <tr>
                    <th>Examination</th>
                    <th>Course</th>
                    <th>Type</th>
                    <th>Date</th>
                    <th>Duration</th>
                    <th>Status</th>
                    <th>Slots</th>
                    <th>Booked Students</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  <tr v-for="exam in examinations" :key="exam.id">
                    <td>
                      <strong>{{ exam.examination_name }}</strong>
                      <small class="d-block text-muted">
                        {{ exam.course_code }}
                      </small>
                    </td>

                    <td>{{ exam.course_name }}</td>

                    <td>{{ exam.examination_type }}</td>

                    <td>
                      {{ exam.examination_date
                        ? formatDate(exam.examination_date)
                        : '-' }}
                    </td>

                    <td>{{ exam.duration }} min</td>

                    <td>
                      <span class="examiner-status" :class="statusClass(exam.examination_status)">
                        {{ exam.examination_status }}
                      </span>
                    </td>

                    <td>{{ exam.slot_count }}</td>

                    <td>{{ exam.booked_students }}</td>

                    <td class="text-nowrap">
                      <button v-if="exam.examination_status === 'Slot Creation'" class="btn btn-sm btn-primary"
                        :disabled="!exam.examination_date" @click="openCreateSlot(exam)">
                        Create Slot
                      </button>

                      <span v-else class="text-muted small">
                        -
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

        </section>
        <!-- My Slots -->
        <section v-else-if="activeSection === 'slots'">

          <!-- Section Heading -->
          <div class="examiner-section-heading">
            <div>
              <h5 class="examiner-section-title mb-1">My Slots</h5>
              <p class="text-muted mb-0">
                Manage active slots and view slot history.
              </p>
            </div>

            <button class="btn btn-primary" @click="showSlotModal = true; resetSlotForm()">
              + Create Slot
            </button>
          </div>

          <!-- Tab Switching -->
          <div class="slot-tabs mb-4">

            <button type="button" class="slot-tab" :class="{ active: activeSlotTab === 'active' }"
              @click="activeSlotTab = 'active'">
              Active Slots
            </button>

            <button type="button" class="slot-tab" :class="{ active: activeSlotTab === 'history' }"
              @click="activeSlotTab = 'history'">
              Slot History
            </button>

          </div>

          <!-- Active Slots Tab -->
          <div v-if="activeSlotTab === 'active'" class="examiner-panel">

            <div class="d-flex justify-content-between align-items-center mb-3">
              <h5 class="mb-0">Active Slots</h5>

              <span class="text-muted small">
                Total: {{ slots.length }}
              </span>
            </div>

            <div v-if="slots.length === 0" class="examiner-empty">
              No active slots available.
            </div>

            <div v-else class="table-responsive">
              <table class="table table-hover align-middle">

                <thead>
                  <tr>
                    <th>Examination</th>
                    <th>Date</th>
                    <th>Time</th>
                    <th>Capacity</th>
                    <th>Available</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>

                <tbody>
                  <tr v-for="slot in slots" :key="slot.id">

                    <td>{{ slot.examination_name }}</td>

                    <td>{{ formatDate(slot.date) }}</td>

                    <td>
                      {{ formatTime(slot.start_time) }} - {{ formatTime(slot.end_time) }}
                    </td>

                    <td>{{ slot.maximum_student_capacity }}</td>

                    <td>{{ slot.available_seats }}</td>

                    <td>
                      <span class="examiner-status" :class="statusClass(slot.status)">
                        {{ slot.status }}
                      </span>
                    </td>


                    <td class="text-nowrap">
                      <button type="button" class="btn btn-sm btn-slot-action me-2" :disabled="!canEditSlot(slot)"
                        @click="editSlot(slot)">
                        Edit
                      </button>

                      <button type="button" class="btn btn-sm btn-slot-action btn-slot-delete me-2"
                        :disabled="!canDeleteSlot(slot)" @click="deleteSlot(slot)">
                        Delete
                      </button>

                      <button type="button" class="btn btn-sm btn-slot-action" :disabled="!canCancelSlot(slot)"
                        @click="cancelSlot(slot)">
                        Cancel
                      </button>
                    </td>



                  </tr>
                </tbody>

              </table>
            </div>

          </div>

          <!-- Slot History Tab -->
          <div v-if="activeSlotTab === 'history'" class="examiner-panel">

            <div class="d-flex justify-content-between align-items-center mb-3">

              <div>
                <h5 class="mb-1">Slot History</h5>

                <p class="text-muted mb-0">
                  Completed and cancelled slots.
                </p>
              </div>

              <span class="text-muted small">
                Total: {{ completedSlotHistory.length }}
              </span>

            </div>

            <div v-if="completedSlotHistory.length === 0" class="examiner-empty">
              No slot history available.
            </div>

            <div v-else class="table-responsive">

              <table class="table table-hover align-middle">

                <thead>
                  <tr>
                    <th>Examination</th>
                    <th>Date</th>
                    <th>Time</th>
                    <th>Capacity</th>
                    <th>Booked Students</th>
                    <th>Status</th>
                  </tr>
                </thead>

                <tbody>
                  <tr v-for="slot in completedSlotHistory" :key="slot.id">

                    <td>{{ slot.examination_name }}</td>

                    <td>{{ formatDate(slot.date) }}</td>

                    <td>
                      {{ formatTime(slot.start_time) }} - {{ formatTime(slot.end_time) }}
                    </td>

                    <td>{{ slot.maximum_student_capacity }}</td>

                    <td>{{ slot.booked_seats }}</td>

                    <td>
                      <span class="examiner-status" :class="statusClass(slot.status)">
                        {{ slot.status }}
                      </span>
                    </td>

                  </tr>
                </tbody>

              </table>

            </div>

          </div>

        </section>


        <!-- Student Bookings -->
        <section v-else-if="activeSection === 'bookings'">
          <h5 class="examiner-section-title">Student Bookings</h5>
          <div class="examiner-panel">
            <div class="row mb-3">
              <div class="col-md-5">
                <input v-model="bookingSearch" class="form-control" placeholder="Search student or examination">
              </div>
              <div class="col-md-3">
                <select v-model="bookingStatusFilter" class="form-select">
                  <option value="">All statuses</option>
                  <option value="Booked">Booked</option>
                  <option value="Attended">Attended</option>
                  <option value="Absent">Absent</option>
                  <option value="Cancelled">Cancelled</option>
                </select>
              </div>
            </div>
            <div v-if="filteredBookings.length === 0" class="examiner-empty"> No student bookings found.</div>
            <div v-else class="table-responsive">
              <table class="table table-hover align-middle">
                <thead>
                  <tr>
                    <th>Student</th>
                    <th>Roll Number</th>
                    <th>Examination</th>
                    <th>Date & Time</th>
                    <th>Status</th>
                    <th>Evaluation Status</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="booking in filteredBookings" :key="booking.id">
                    <td>
                      <strong>{{ booking.student_name }}</strong>
                      <small class="d-block text-muted">{{ booking.student_email }}</small>
                    </td>
                    <td>{{ booking.roll_number || '-' }}</td>
                    <td>{{ booking.examination_name }}</td>
                    <td>{{ formatDate(booking.date) }}<small class="d-block text-muted">{{
                      formatTime(booking.start_time) }} - {{
                          booking.end_time }}</small></td>
                    <td>
                      <span class="examiner-status" :class="statusClass(booking.booking_status)">
                        {{ booking.booking_status }}
                      </span>
                    </td>

                    <td>
                      <span class="examiner-status" :class="statusClass(booking.evaluation_status)">
                        {{ booking.evaluation_status }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- Evaluation -->
        <section v-else-if="activeSection === 'evaluation'">
          <h5 class="examiner-section-title">Evaluation</h5>
          <div class="examiner-panel">
            <div v-if="pendingEvaluations.length === 0" class="examiner-empty">
              No pending evaluations.
            </div>
            <div v-else class="table-responsive">
              <table class="table table-hover align-middle">
                <thead>
                  <tr>
                    <th>Student</th>
                    <th>Examination</th>
                    <th>Date & Time</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="booking in pendingEvaluations" :key="booking.id">
                    <td>
                      <strong>{{ booking.student_name }}</strong>
                      <small class="d-block text-muted">{{ booking.roll_number }}</small>
                    </td>
                    <td>{{ booking.examination_name }}</td>
                    <td>{{ formatDate(booking.date) }} · {{ formatTime(booking.start_time) }}</td>
                    <td>
                      <button class="btn btn-sm btn-primary" @click="startEvaluation(booking)">
                        Evaluate
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- Evaluation History -->
        <section v-else-if="activeSection === 'history'">
          <h5 class="examiner-section-title">Evaluation History</h5>
          <div class="examiner-panel">
            <div v-if="evaluationHistory.length === 0" class="examiner-empty">
              No evaluations have been submitted yet.
            </div>
            <div v-else class="table-responsive">
              <table class="table table-hover align-middle">
                <thead>
                  <tr>
                    <th>Student</th>
                    <th>Examination</th>
                    <th>Date</th>
                    <th>Marks</th>
                    <th>Remarks</th>
                    <th>Evaluated On</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="item in evaluationHistory" :key="item.id">
                    <td>{{ item.student_name }}<small class="d-block text-muted">{{ item.roll_number }}</small></td>
                    <td>{{ item.examination_name }}</td>
                    <td>{{ formatDate(item.date) }}</td>
                    <td><strong>{{ item.total_marks }} / {{ item.maximum_marks }}</strong></td>
                    <td>{{ item.remarks || '-' }}</td>
                    <td>{{ formatDateTime(item.evaluation_date) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>


        <!-- Examiner Profile -->
        <section v-else-if="activeSection === 'profile'">
          <div class="examiner-panel mt-4">
            <div class="mb-4">
              <h5>My Profile</h5>
              <p class="text-muted mb-0">
                View and update your personal information.
              </p>
            </div>

            <form @submit.prevent="saveProfile">
              <div class="row g-3">

                <div class="col-md-6">
                  <label class="form-label">Full Name</label>
                  <input v-model.trim="profileForm.name" type="text" class="form-control" maxlength="100" required>
                </div>

                <div class="col-md-6">
                  <label class="form-label">Email Address</label>
                  <input :value="profileForm.email" type="email" class="form-control" disabled>
                  <small class="text-muted">Email cannot be changed.</small>
                </div>

                <div class="col-md-6">
                  <label class="form-label">Phone Number</label>
                  <input v-model.trim="profileForm.contact_details" type="tel" class="form-control" maxlength="100"
                    required>
                </div>

                <div class="col-md-6">
                  <label class="form-label">Department</label>
                  <input v-model.trim="profileForm.department" type="text" class="form-control" disabled>
                </div>

              </div>

              <div class="mt-4">
                <button type="submit" class="btn btn-primary" :disabled="saving">
                  {{ saving ? "Saving..." : "Save Changes" }}
                </button>
              </div>
            </form>
          </div>
        </section>

      </template>
    </main>

    <!-- Slot Modal -->
    <div v-if="showSlotModal" class="examination-modal-overlay" @click.self="showSlotModal = false">
      <div class="examination-modal">

        <!-- Modal Header -->
        <div class="d-flex justify-content-between align-items-center mb-4">
          <h5 class="mb-0">
            {{ editingSlot ? 'Edit Slot' : 'Create Examination Slot' }}
          </h5>

          <button type="button" class="btn-close" @click="showSlotModal = false"></button>
        </div>

        <form @submit.prevent="saveSlot">

          <div class="row g-3">

            <!-- Examination -->
            <div class="col-md-6">
              <label class="form-label">Examination</label>

              <select v-model="slotForm.examination_id" class="form-select" required :disabled="!!editingSlot">
                <option value="">Select examination</option>

                <option v-for="exam in examinations" :key="exam.id" :value="String(exam.id)">
                  {{ exam.examination_name }}
                </option>
              </select>
            </div>

            <!-- Examination Date -->
            <div class="col-md-6">
              <label class="form-label">Examination Date</label>

              <input class="form-control" :value="selectedExamDate" disabled>
            </div>

            <!-- Duration -->
            <div class="col-md-6">
              <label class="form-label">Duration</label>

              <input class="form-control" :value="selectedExam ? selectedExam.duration + ' minutes' : ''" disabled>
            </div>

            <!-- Examination Status -->
            <div class="col-md-6">
              <label class="form-label">Examination Status</label>

              <input class="form-control" :value="selectedExam ? selectedExam.examination_status : ''" disabled>
            </div>

            <!-- Slot Creation Start -->
            <div class="col-md-6">
              <label class="form-label">Slot Creation Start</label>

              <input class="form-control"
                :value="selectedExam ? formatScheduleDateTime(selectedExam.slot_creation_start) : ''" disabled>
            </div>

            <!-- Slot Creation End -->
            <div class="col-md-6">
              <label class="form-label">Slot Creation End</label>

              <input class="form-control"
                :value="selectedExam ? formatScheduleDateTime(selectedExam.slot_creation_end) : ''" disabled>
            </div>

            <!-- Booking Start -->
            <div class="col-md-6">
              <label class="form-label">Booking Start</label>

              <input class="form-control"
                :value="selectedExam ? formatScheduleDateTime(selectedExam.slot_booking_start) : ''" disabled>
            </div>

            <!-- Booking End -->
            <div class="col-md-6">
              <label class="form-label">Booking End</label>

              <input class="form-control"
                :value="selectedExam ? formatScheduleDateTime(selectedExam.slot_booking_end) : ''" disabled>
            </div>

            <!-- Slot Start Time -->
            <div class="col-md-6">
              <label class="form-label">Start Time</label>

              <input v-model="slotForm.start_time" type="time" class="form-control" required>
            </div>

            <!-- Slot End Time -->
            <div class="col-md-6">
              <label class="form-label">End Time</label>

              <input v-model="slotForm.end_time" type="time" class="form-control" required>
            </div>

            <!-- Maximum Student Capacity -->
            <div class="col-md-6">
              <label class="form-label">Maximum Student Capacity</label>

              <input v-model.number="slotForm.maximum_student_capacity" type="number" min="1" class="form-control"
                required>
            </div>

            <!-- Meeting Link -->
            <div class="col-md-6">
              <label class="form-label">Meeting Link (Optional)</label>

              <input v-model.trim="slotForm.meeting_link" type="url" class="form-control" placeholder="https://...">
            </div>

          </div>

          <!-- Error Message -->
          <div v-if="slotModalError" class="alert alert-danger mt-3 mb-0" role="alert">
            {{ slotModalError }}
          </div>

          <!-- Modal Footer -->
          <div class="d-flex justify-content-end gap-2 mt-4">

            <button type="button" class="btn btn-luxe-muted" @click="showSlotModal = false">
              Cancel
            </button>

            <button type="submit" class="btn btn-luxe-edit" :disabled="saving">
              {{ saving ? 'Saving...' : (editingSlot ? 'Update Slot' : 'Create Slot') }}
            </button>

          </div>

        </form>
      </div>
    </div>

    <!-- Evaluation Modal -->
    <div v-if="showEvaluationModal" class="examiner-modal-backdrop" @click.self="showEvaluationModal = false">
      <div class="examiner-modal examiner-evaluation-modal">
        <div class="d-flex justify-content-between align-items-center mb-3">
          <h5>Evaluate Student</h5>
          <button class="btn-close" @click="showEvaluationModal = false"></button>
        </div>
        <div v-if="selectedBooking" class="examiner-selected-student mb-3">
          <strong>{{ selectedBooking.student_name }}</strong>
          <span>{{ selectedBooking.examination_name }} · {{ formatDate(selectedBooking.date) }}</span>
        </div>
        <form @submit.prevent="submitEvaluation">
          <div v-for="criterion in evaluationCriteria" :key="criterion.rubric_id" class="mb-3">
            <label class="form-label d-flex justify-content-between">
              <span>{{ criterion.criterion_name }}</span>
              <strong>Max: {{ criterion.maximum_marks }}</strong>
            </label>
            <input v-model.number="criterion.marks_awarded" type="number" class="form-control" min="0"
              :max="criterion.maximum_marks" step="0.5" required>
            <small class="text-muted">{{ criterion.weightage }}% weightage</small>
          </div>
          <div class="mb-3">
            <label class="form-label">Remarks</label>
            <textarea v-model.trim="evaluationRemarks" class="form-control" rows="3"
              placeholder="Enter feedback for the student"></textarea>
          </div>
          <div class="d-flex justify-content-end gap-2">
            <button type="button" class="btn btn-outline-secondary" @click="showEvaluationModal = false">Cancel</button>
            <button type="submit" class="btn btn-primary" :disabled="saving">
              {{ saving ? 'Submitting...' : 'Submit Evaluation' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
const API_BASE = "http://localhost:5000/api/examiner";

export default {
  name: "ExaminerDashboard",

  props: {
    user: { type: Object, required: true },
    token: { type: String, required: true }
  },

  emits: ["logout"],

  data() {
    return {
      activeSection: "dashboard",
      loading: true,
      saving: false,
      message: { text: "", type: "alert-info" },
      menuItems: [
        { id: "dashboard", label: "Dashboard" },
        { id: "examinations", label: "Assigned Examinations" },
        { id: "slots", label: "My Slots" },
        { id: "bookings", label: "Student Bookings" },
        { id: "evaluation", label: "Evaluation" },
        { id: "history", label: "Evaluation History" },
        { id: "profile", label: "My Profile" },
      ],
      summary: {
        assigned_examinations: 0,
        total_slots: 0,
        booked_students: 0,
        pending_evaluations: 0,
        completed_examinations: 0
      },
      upcomingSlots: [],
      examinations: [],
      examinationHistory: [],
      slots: [],
      slotHistory: [],
      bookings: [],
      pendingEvaluations: [],
      evaluationHistory: [],
      bookingSearch: "",
      bookingStatusFilter: "",
      showSlotModal: false,
      editingSlot: null,
      slotForm: {
        examination_id: "",
        start_time: "",
        end_time: "",
        maximum_student_capacity: 1,
        meeting_link: ""
      },
      showEvaluationModal: false,
      selectedBooking: null,
      evaluationCriteria: [],
      evaluationRemarks: "",
      slotModalError: "",
      activeSlotTab: "active",
      profileForm: {
        name: "",
        email: "",
        contact_details: "",
        department: ""
      },

    };
  },

  computed: {
    currentTitle() {
      const item = this.menuItems.find(entry => entry.id === this.activeSection);
      return item ? item.label : "Dashboard";
    },

    selectedExamDate() {
      const exam = this.examinations.find(
        item => String(item.id) === String(this.slotForm.examination_id)
      );
      return exam && exam.examination_date
        ? this.formatDate(exam.examination_date)
        : "Admin has not set a date";
    },
    selectedExam() {
      return this.examinations.find(
        item => String(item.id) === String(this.slotForm.examination_id)
      ) || null;
    },
    filteredBookings() {
      const search = this.bookingSearch.toLowerCase();

      return this.bookings.filter(booking => {
        const matchesSearch =
          !search ||
          booking.student_name.toLowerCase().includes(search) ||
          booking.examination_name.toLowerCase().includes(search) ||
          (booking.roll_number || "").toLowerCase().includes(search);

        const matchesStatus =
          !this.bookingStatusFilter ||
          booking.booking_status === this.bookingStatusFilter;

        return matchesSearch && matchesStatus;
      });
    },
    completedSlotHistory() {
      return this.slotHistory.filter(slot =>
        ["Completed", "Deleted", "Cancelled"].includes(slot.status)
      );
    },
  },

  async mounted() {
    await this.loadAll();
  },

  methods: {
    async apiRequest(path, options = {}) {
      const response = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${this.token}`,
          ...(options.headers || {})
        }
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.message || "Request failed");
      }

      return data;
    },

    async loadAll() {
      this.loading = true;

      try {
        const [
          dashboard,
          examinations,
          slots,
          bookings,
          pending,
          history,
          profile
        ] = await Promise.all([
          this.apiRequest("/dashboard"),
          this.apiRequest("/examinations"),
          this.apiRequest("/slots"),
          this.apiRequest("/bookings"),
          this.apiRequest("/evaluations/pending"),
          this.apiRequest("/evaluations/history"),
          this.apiRequest("/profile")
        ]);
        // Assignement
        this.summary = dashboard.summary;
        this.upcomingSlots = dashboard.upcoming_slots;
        this.examinations = examinations.examinations || [];
        this.examinationHistory = examinations.examination_history || [];
        this.slots = slots.slots;
        this.slotHistory = slots.slot_history || [];
        this.bookings = bookings.bookings;
        this.pendingEvaluations = pending.pending_evaluations;
        this.evaluationHistory = history.history;
        this.profileForm = { ...profile.profile };
      } catch (error) {
        this.showMessage(error.message, "alert-danger");
      } finally {
        this.loading = false;
      }
    },

    async openSection(section) {
      this.activeSection = section;
      this.message.text = "";

      try {
        if (section === "dashboard") {
          const data = await this.apiRequest("/dashboard");
          this.summary = data.summary;
          this.upcomingSlots = data.upcoming_slots;
        } else if (section === "examinations") {
          const data = await this.apiRequest("/examinations");
          this.examinations = data.examinations || [];
          this.examinationHistory = data.examination_history || [];
        } else if (section === "slots") {
          const data = await this.apiRequest("/slots");

          this.slots = data.slots;
          this.slotHistory = data.slot_history || [];
        } else if (section === "bookings") {
          const data = await this.apiRequest("/bookings");
          this.bookings = data.bookings;
        } else if (section === "evaluation") {
          const data = await this.apiRequest("/evaluations/pending");
          this.pendingEvaluations = data.pending_evaluations;
        } else if (section === "history") {
          const data = await this.apiRequest("/evaluations/history");
          this.evaluationHistory = data.history;

        }
        else if (section === "profile") {
          const data = await this.apiRequest("/profile");
          this.profileForm = { ...data.profile };
        }
      } catch (error) {
        this.showMessage(error.message, "alert-danger");
      }
    },

    showMessage(text, type = "alert-info") {
      this.message = { text, type };
    },

    resetSlotForm() {
      this.editingSlot = null;
      this.slotForm = {
        examination_id: "",
        start_time: "",
        end_time: "",
        maximum_student_capacity: 1,
        meeting_link: ""
      };
    },

    openCreateSlot(exam) {
      if (!exam.examination_date) {
        this.showMessage("Admin must set the examination date first.", "alert-warning");
        return;
      }

      this.resetSlotForm();
      this.slotForm.examination_id = String(exam.id);
      this.slotModalError = "";
      this.showSlotModal = true;
    },

    editSlot(slot) {
      this.editingSlot = slot;
      this.slotForm = {
        examination_id: String(slot.examination_id),
        start_time: slot.start_time,
        end_time: slot.end_time,
        maximum_student_capacity: slot.maximum_student_capacity,
        meeting_link: slot.meeting_link || ""
      };
      this.showSlotModal = true;
    },


    async saveSlot() {
      const exam = this.selectedExam;

      if (!exam) {
        this.slotModalError = "Please select an examination.";
        return;
      }

      const start = this.slotForm.start_time;
      const end = this.slotForm.end_time;

      const [startHour, startMinute] = start.split(":").map(Number);
      const [endHour, endMinute] = end.split(":").map(Number);

      const slotDuration =
        (endHour * 60 + endMinute) -
        (startHour * 60 + startMinute);

      if (slotDuration !== Number(exam.duration)) {
        this.slotModalError =
          `Slot duration must be exactly ${exam.duration} minutes.`;
        return;
      }

      this.slotModalError = "";
      this.saving = true;


      try {
        const payload = {
          ...this.slotForm,
          examination_id: Number(this.slotForm.examination_id),
          maximum_student_capacity: Number(this.slotForm.maximum_student_capacity)
        };

        if (this.editingSlot) {
          await this.apiRequest(`/slots/${this.editingSlot.id}`, {
            method: "PUT",
            body: JSON.stringify(payload)
          });
          this.showMessage("Slot updated successfully.", "alert-success");
        } else {
          await this.apiRequest("/slots", {
            method: "POST",
            body: JSON.stringify(payload)
          });
          this.showMessage("Slot created successfully.", "alert-success");
        }

        this.showSlotModal = false;
        await this.loadAll();
      } catch (error) {
        this.slotModalError = error.message;
      } finally {
        this.saving = false;
      }
    },


    canEditSlot(slot) {
      return slot.can_modify === true;
    },

    canDeleteSlot(slot) {
      return slot.can_modify === true;
    },

    canCancelSlot(slot) {
      return slot.can_modify === true;
    },


    async deleteSlot(slot) {
      if (!window.confirm(`Delete the slot for ${slot.examination_name}?`)) return;

      try {
        await this.apiRequest(`/slots/${slot.id}`, { method: "DELETE" });
        this.showMessage("Slot deleted successfully.", "alert-success");
        await this.loadAll();
      } catch (error) {
        this.showMessage(error.message, "alert-danger");
      }
    },

    startEvaluation(booking) {
      const exam = [
        ...this.examinations,
        ...this.examinationHistory
      ].find(item => Number(item.id) === Number(booking.examination_id));

      if (!exam || !exam.rubrics || exam.rubrics.length === 0) {
        this.showMessage(
          "No rubric criteria are configured for this examination.",
          "alert-warning"
        );
        return;
      }

      this.selectedBooking = booking;

      this.evaluationCriteria = exam.rubrics.map(rubric => ({
        rubric_id: rubric.id,
        criterion_name: rubric.criterion_name,
        maximum_marks: Number(rubric.maximum_marks),
        weightage: Number(rubric.weightage),
        marks_awarded: 0
      }));

      this.evaluationRemarks = "";
      this.showEvaluationModal = true;
    },
    async submitEvaluation() {
      this.saving = true;

      try {
        await this.apiRequest("/evaluations", {
          method: "POST",
          body: JSON.stringify({
            booking_id: this.selectedBooking.id,
            criteria: this.evaluationCriteria.map(item => ({
              rubric_id: item.rubric_id,
              marks_awarded: Number(item.marks_awarded)
            })),
            remarks: this.evaluationRemarks
          })
        });

        this.showEvaluationModal = false;
        this.showMessage("Evaluation submitted successfully.", "alert-success");
        await this.loadAll();
      } catch (error) {
        this.showMessage(error.message, "alert-danger");
      } finally {
        this.saving = false;
      }
    },

    async completeExamination(exam) {
      const confirmed = window.confirm(
        `Mark "${exam.examination_name}" as completed? This is allowed only after all booked students are evaluated.`
      );
      if (!confirmed) return;

      try {
        await this.apiRequest(`/examinations/${exam.id}/complete`, {
          method: "POST"
        });
        this.showMessage("Examination marked as completed.", "alert-success");
        await this.loadAll();
      } catch (error) {
        this.showMessage(error.message, "alert-danger");
      }
    },

    formatDate(value) {
      if (!value) return "-";

      const datePart = value.split("T")[0];
      const [year, month, day] = datePart.split("-");

      if (!year || !month || !day) return value;

      return `${day}:${month}:${year}`;
    },

    formatTime(value) {
      if (!value) return "-";

      const [hours, minutes] = value.split(":");

      const date = new Date();
      date.setHours(Number(hours), Number(minutes), 0, 0);

      return date.toLocaleTimeString("en-US", {
        hour: "2-digit",
        minute: "2-digit",
        hour12: true
      });
    },

    formatDateTime(value) {
      if (!value) return "-";

      const date = new Date(value);

      if (Number.isNaN(date.getTime())) return "-";

      const formattedDate = this.formatDate(value);

      const formattedTime = date.toLocaleTimeString("en-US", {
        hour: "2-digit",
        minute: "2-digit",
        hour12: true
      });

      return `${formattedDate} ${formattedTime}`;
    },

    statusClass(status) {
      return String(status || "").toLowerCase().replace(/\s+/g, "-");
    },
    formatScheduleDateTime(value) {
      if (!value) return "-";

      // Backend timestamps without timezone are treated as IST.
      const hasTimezone = /(?:Z|[+-]\d{2}:\d{2})$/i.test(value);

      const date = new Date(
        hasTimezone ? value : `${value}+05:30`
      );

      if (Number.isNaN(date.getTime())) return "-";

      return date.toLocaleString("en-US", {
        timeZone: "Asia/Kolkata",
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        hour12: true
      });
    },
    async saveProfile() {
      this.saving = true;

      try {
        const data = await this.apiRequest("/profile", {
          method: "PUT",
          body: JSON.stringify({
            name: this.profileForm.name,
            contact_details: this.profileForm.contact_details,
            department: this.profileForm.department
          })
        });

        this.profileForm = { ...data.profile };

        this.showMessage(
          "Profile updated successfully.",
          "alert-success"
        );

      } catch (error) {
        this.showMessage(error.message, "alert-danger");
      } finally {
        this.saving = false;
      }
    },

    async cancelSlot(slot) {
      const confirmed = window.confirm(
        `Cancel the slot for ${slot.examination_name}? This action cannot be undone.`
      );

      if (!confirmed) return;

      try {
        await this.apiRequest(`/slots/${slot.id}/cancel`, {
          method: "POST"
        });

        this.showMessage(
          "Slot cancelled successfully.",
          "alert-success"
        );

        await this.loadAll();

      } catch (error) {
        this.showMessage(error.message, "alert-danger");
      }
    },


  }
};
</script>
