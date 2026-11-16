<template>
    <div class="student-layout">

        <!-- SIDEBAR -->
        <aside class="student-sidebar">
            <div class="student-brand">
                <h4>EMP</h4>
                <small>Examination Portal</small>
            </div>

            <div class="student-menu">
                <p>MAIN MENU</p>

                <!-- <button v-for="item in menuItems" :key="item.id" :class="{ active: activeSection === item.id }"
                    @click="activeSection = item.id">
                    {{ item.label }}
                </button> -->
                <template v-for="item in menuItems" :key="item.id">
                    <button :class="{ active: activeSection === item.id }" @click="activeSection = item.id">
                        {{ item.label }}
                    </button>
                </template>
            </div>

            <button class="student-logout" @click="$emit('logout')">
                Logout
            </button>
        </aside>

        <!-- MAIN CONTENT -->
        <main class="student-main">

            <!-- HEADER -->
            <header class="student-header">
                <div>
                    <h3>{{ currentTitle }}</h3>
                    <p>Welcome, {{ dashboard.profile?.name }}</p>
                </div>

                <div class="student-user">
                    <strong>{{ dashboard.profile?.name }}</strong>
                    <small>Student</small>
                </div>
            </header>

            <!-- SUCCESS MESSAGE -->
            <div v-if="successMessage" class="alert alert-success">
                {{ successMessage }}
            </div>

            <!-- ERROR MESSAGE -->
            <div v-if="message" class="alert" :class="messageType === 'success' ? 'alert-success' : 'alert-danger'">
                {{ message }}
            </div>

            <!-- LOADING -->
            <div v-if="loading" class="text-center p-5">
                Loading student dashboard...
            </div>

            <template v-else>

                <!-- HOME -->
                <section v-if="activeSection === 'home'">

                    <div class="row g-3 mb-4">

                        <div class="col-md-3">
                            <div class="student-stat-card">
                                <span>Examinations</span>
                                <strong>{{ dashboard.available_examinations.length }}</strong>
                            </div>
                        </div>

                        <div class="col-md-3">
                            <div class="student-stat-card">
                                <span>Available Slots</span>
                                <strong>{{ dashboard.available_slots.length }}</strong>
                            </div>
                        </div>

                        <div class="col-md-3">
                            <div class="student-stat-card">
                                <span>Upcoming Examinations</span>
                                <strong>{{ dashboard.upcoming_examinations.length }}</strong>
                            </div>
                        </div>

                        <div class="col-md-3">
                            <div class="student-stat-card">
                                <span>Completed Examinations</span>
                                <strong>{{ completedExaminationCount }}</strong>
                            </div>
                        </div>

                    </div>

                    <!-- AVAILABLE EXAMINATIONS -->
                    <div class="student-panel">
                        <h5>Available Examinations</h5>

                        <ExaminationTable :examinations="filteredExaminations" @view="viewExamination" />
                    </div>

                    <!-- UPCOMING EXAMINATIONS -->
                    <div class="student-panel">
                        <h5>Upcoming Examinations</h5>

                        <div v-if="dashboard.upcoming_examinations.length === 0" class="student-empty">
                            No upcoming booked examinations.
                        </div>

                        <div v-else class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>Examination</th>
                                        <th>Date</th>
                                        <th>Time</th>
                                        <th>Status</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="booking in dashboard.upcoming_examinations" :key="booking.id">
                                        <td>{{ booking.examination_name }}</td>
                                        <td>{{ formatDate(booking.date) }}</td>
                                        <td>
                                            {{ formatTime(booking.start_time) }} -
                                            {{ formatTime(booking.end_time) }}
                                        </td>
                                        <td>{{ booking.booking_status }}</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>

                </section>


                <!-- EXAMINATIONS -->
                <section v-else-if="activeSection === 'exams'">

                    <!-- Inner Tabs -->
                    <div class="student-exam-tabs mb-4">
                        <button type="button" class="student-exam-tab"
                            :class="{ active: examinationTab === 'available' }" @click="examinationTab = 'available'">
                            Available Slots
                        </button>

                        <button type="button" class="student-exam-tab" :class="{ active: examinationTab === 'booked' }"
                            @click="examinationTab = 'booked'">
                            Booked Slots
                            <span class="ms-1">({{ bookedSlots.length }})</span>
                        </button>
                    </div>

                    <!-- AVAILABLE SLOTS -->
                    <div v-if="examinationTab === 'available'" class="student-panel">

                        <div class="student-section-heading student-exam-filters">
                            <h5 class="mb-0">Available Slots</h5>

                            <div class="student-exam-filter-controls">
                                <input v-model="slotSearchText" type="text" class="form-control"
                                    placeholder="Search examination or course..." />

                                <select v-model="availableTypeFilter" class="form-select">
                                    <option value="">All Examination Types</option>

                                    <option v-for="type in examinationTypes" :key="type" :value="type">
                                        {{ type }}
                                    </option>
                                </select>
                            </div>
                        </div>

                        <div v-if="filteredAvailableSlots.length === 0" class="student-empty">
                            No matching examination slots available.
                        </div>

                        <div v-else class="table-responsive">

                            <table class="table table-hover align-middle">
                                <thead>
                                    <tr>
                                        <th>Examination</th>
                                        <th>Course</th>
                                        <th>Type</th>
                                        <th>Date</th>
                                        <th>Time</th>
                                        <th>Available Seats</th>
                                        <th>Action</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="slot in filteredAvailableSlots" :key="slot.id">
                                        <td>{{ slot.examination_name }}</td>
                                        <td>{{ slot.course_name }}</td>
                                        <td>{{ slot.examination_type }}</td>
                                        <td>{{ formatDate(slot.date) }}</td>
                                        <td>
                                            {{ formatTime(slot.start_time) }} - {{ formatTime(slot.end_time) }}
                                        </td>
                                        <td>{{ slot.available_seats }}</td>

                                        <td>
                                            <button type="button" class="btn btn-sm btn-primary"
                                                :disabled="bookingSlotId === slot.id" @click="bookSlot(slot)">
                                                {{
                                                    bookingSlotId === slot.id
                                                        ? "Booking..."
                                                        : "Book"
                                                }}
                                            </button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>

                        </div>
                    </div>

                    <!-- BOOKED SLOTS -->
                    <div v-if="examinationTab === 'booked'" class="student-panel">

                        <h5>Booked Slots</h5>

                        <div v-if="bookedSlots.length === 0" class="student-empty">
                            You have no active examination bookings.
                        </div>

                        <div v-else class="table-responsive">

                            <table class="table table-hover align-middle">
                                <thead>
                                    <tr>
                                        <th>Examination</th>
                                        <th>Course</th>
                                        <th>Date</th>
                                        <th>Time</th>
                                        <th>Booking Status</th>
                                        <th>Actions</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="booking in bookedSlots" :key="booking.id">
                                        <td>{{ booking.examination_name }}</td>
                                        <td>{{ booking.course_name }}</td>
                                        <td>{{ formatDate(booking.date) }}</td>
                                        <td>
                                            {{ formatTime(booking.start_time) }} - {{ formatTime(booking.end_time) }}
                                        </td>
                                        <td>
                                            <span class="student-booking-status">
                                                {{ booking.booking_status }}
                                            </span>
                                        </td>

                                        <td class="text-nowrap">

                                            <button type="button" class="btn btn-sm btn-outline-primary me-1"
                                                @click="viewBookingDetails(booking)">
                                                View Details
                                            </button>

                                            <button v-if="canCancelBooking(booking)" type="button"
                                                class="btn btn-sm btn-outline-danger"
                                                :disabled="cancellingBookingId === booking.id"
                                                @click="cancelBooking(booking)">
                                                {{
                                                    cancellingBookingId === booking.id
                                                        ? "Cancelling..."
                                                        : "Cancel"
                                                }}
                                            </button>

                                            <span v-else class="text-muted small">
                                                Cancellation closed
                                            </span>

                                        </td>
                                    </tr>
                                </tbody>
                            </table>

                        </div>
                    </div>

                </section>


                <!-- EXAM PLACE -->
                <section v-else-if="activeSection === 'exam-place'">

                    <div class="student-panel">
                        <h5>My Active Examination</h5>

                        <div v-if="dashboard.exam_place.length === 0" class="student-empty">
                            No active examination at the moment.
                        </div>

                        <div v-else>
                            <div v-for="booking in dashboard.exam_place" :key="booking.id" class="student-panel mb-3">
                                <h5>{{ booking.examination_name }}</h5>

                                <div class="student-profile-details mt-3">
                                    <div>
                                        <span>Course</span>
                                        <strong>{{ booking.course_name }}</strong>
                                    </div>

                                    <div>
                                        <span>Date</span>
                                        <strong>{{ formatDate(booking.date) }}</strong>
                                    </div>

                                    <div>
                                        <span>Start Time</span>
                                        <strong>{{ formatTime(booking.start_time) }}</strong>
                                    </div>

                                    <div>
                                        <span>End Time</span>
                                        <strong>{{ formatTime(booking.end_time) }}</strong>
                                    </div>

                                    <div>
                                        <span>Attendance</span>
                                        <strong>{{ booking.booking_status }}</strong>
                                    </div>
                                </div>

                                <div class="mt-4">
                                    <button v-if="booking.booking_status === 'Booked'" type="button"
                                        class="btn btn-primary" :disabled="attendanceBookingId === booking.id"
                                        @click="markPresent(booking)">
                                        {{
                                            attendanceBookingId === booking.id
                                                ? "Marking Present..."
                                                : "Mark Present"
                                        }}
                                    </button>

                                    <span v-else-if="booking.booking_status === 'Attended'"
                                        class="badge bg-success p-2">
                                        Present
                                    </span>
                                </div>

                                <div v-if="booking.meeting_link" class="mt-3">
                                    <a :href="booking.meeting_link" target="_blank" rel="noopener noreferrer"
                                        class="btn btn-outline-primary">
                                        Open Examination Link
                                    </a>
                                </div>
                            </div>
                        </div>
                    </div>

                </section>

                <!-- HISTORY AND RESULTS -->
                <section v-else-if="activeSection === 'history'">

                    <div class="student-panel">
                        <h5>Booking History</h5>

                        <div v-if="dashboard.bookings.length === 0" class="student-empty">
                            No booking history found.
                        </div>

                        <div v-else class="table-responsive">

                            <table class="table table-hover">

                                <thead>
                                    <tr>
                                        <th>Examination</th>
                                        <th>Date</th>
                                        <th>Time</th>
                                        <th>Status</th>
                                        <th>Evaluation</th>
                                        <th>Marks</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="booking in dashboard.bookings" :key="booking.id">
                                        <td>{{ booking.examination_name }}</td>

                                        <td>{{ formatDate(booking.date) }}</td>

                                        <td>
                                            {{ formatTime(booking.start_time) }} -
                                            {{ formatTime(booking.end_time) }}
                                        </td>

                                        <td>{{ formatBookingStatus(booking.booking_status) }}</td>

                                        <td>
                                            {{ booking.booking_status === "Absent"
                                                ? "Absent"
                                            : booking.evaluation_status
                                            }}
                                        </td>

                                        <td>
                                            {{ booking.booking_status === "Absent"
                                                ? "Absent"
                                                : booking.total_marks === null
                                                    ? "Not published"
                                            : booking.total_marks + " / " + booking.maximum_marks
                                            }}
                                        </td>
                                    </tr>
                                </tbody>

                            </table>

                        </div>
                    </div>

                </section>

                <!-- PROFILE -->

                <!-- PROFILE -->
                <section v-else-if="activeSection === 'profile'">

                    <div class="student-panel">

                        <h5>My Profile</h5>

                        <form @submit.prevent="updateProfile">

                            <div class="mb-3">
                                <label class="form-label">Full Name</label>
                                <input v-model="profileForm.name" type="text" class="form-control" required
                                    maxlength="100" />
                            </div>

                            <div class="mb-3">
                                <label class="form-label">Email</label>
                                <input :value="dashboard.profile?.email" type="email" class="form-control" disabled />
                            </div>

                            <div class="mb-3">
                                <label class="form-label">Roll Number</label>
                                <input :value="dashboard.profile?.roll_number" type="text" class="form-control"
                                    disabled />
                            </div>

                            <div class="mb-3">
                                <label class="form-label">Department</label>
                                <input v-model="profileForm.department" type="text" class="form-control" required
                                    maxlength="100" />
                            </div>

                            <button type="submit" class="btn btn-primary" :disabled="profileSaving">
                                {{ profileSaving ? "Saving..." : "Save Changes" }}
                            </button>

                        </form>

                    </div>

                </section>

            </template>

        </main>

        <!-- EXAMINATION DETAILS MODAL -->
        <div v-if="selectedExamination" class="student-modal-backdrop" @click.self="selectedExamination = null">

            <div class="student-modal">

                <button class="btn-close float-end" @click="selectedExamination = null"></button>

                <h5>{{ selectedExamination.examination_name }}</h5>

                <div class="student-profile-details mt-4">

                    <div>
                        <span>Course</span>
                        <strong>
                            {{ selectedExamination.course_name }}
                        </strong>
                    </div>

                    <div>
                        <span>Course Code</span>
                        <strong>
                            {{ selectedExamination.course_code }}
                        </strong>
                    </div>

                    <div>
                        <span>Type</span>
                        <strong>
                            {{ selectedExamination.examination_type }}
                        </strong>
                    </div>

                    <div>
                        <span>Examination Date</span>
                        <strong>
                            {{ formatDate(selectedExamination.examination_date) }}
                        </strong>
                    </div>

                    <div>
                        <span>Duration</span>
                        <strong>
                            {{ selectedExamination.duration }} minutes
                        </strong>
                    </div>

                    <div>
                        <span>Maximum Marks</span>
                        <strong>
                            {{ selectedExamination.maximum_marks }}
                        </strong>
                    </div>

                    <div>
                        <span>Status</span>
                        <strong>
                            {{ selectedExamination.examination_status }}
                        </strong>
                    </div>

                </div>

            </div>

        </div>

    </div>

    <!-- BOOKING DETAILS MODAL -->
    <div v-if="selectedBooking" class="student-modal-backdrop" @click.self="selectedBooking = null">
        <div class="student-modal">

            <button type="button" class="btn-close float-end" @click="selectedBooking = null"></button>

            <h5>Booking Details</h5>

            <div class="student-profile-details mt-4">

                <div>
                    <span>Examination</span>
                    <strong>{{ selectedBooking.examination_name }}</strong>
                </div>

                <div>
                    <span>Course</span>
                    <strong>{{ selectedBooking.course_name }}</strong>
                </div>

                <div>
                    <span>Examination Date</span>
                    <strong>{{ formatDate(selectedBooking.date) }}</strong>
                </div>

                <div>
                    <span>Time</span>
                    <strong>
                        {{ formatTime(selectedBooking.start_time) }} -
                        {{ formatTime(selectedBooking.end_time) }}
                    </strong>
                </div>

                <div>
                    <span>Booking Date</span>
                    <strong>{{ formatDate(selectedBooking.booking_date) }}</strong>
                </div>

                <div>
                    <span>Booking Status</span>
                    <strong>{{ selectedBooking.booking_status }}</strong>
                </div>

                <div>
                    <span>Evaluation Status</span>
                    <strong>{{ selectedBooking.evaluation_status }}</strong>
                </div>

            </div>

            <div class="text-end mt-4">
                <button type="button" class="btn btn-primary" @click="selectedBooking = null">
                    Close
                </button>
            </div>

        </div>
    </div>

</template>

<script>
import ExaminationTable from "../components/ExaminationTable.vue";

export default {
    name: "StudentDashboard",

    components: {
        ExaminationTable
    },

    props: {
        user: {
            type: Object,
            required: true
        },

        token: {
            type: String,
            required: true
        }
    },

    emits: ["logout"],

    data() {
        return {
            loading: true,
            message: "",
            messageType: "error",
            successMessage: "",


            activeSection: "home",
            searchText: "",
            selectedExamination: null,

            // Bookings 
            bookingSlotId: null,
            cancellingBookingId: null,
            attendanceBookingId: null,
            examinationTab: "available",
            slotSearchText: "",
            availableTypeFilter: "",
            selectedBooking: null,

            dashboard: {
                profile: {},
                available_examinations: [],
                available_slots: [],
                upcoming_examinations: [],
                exam_place: [],
                bookings: [],
                history: []
            },


            menuItems: [
                { id: "home", label: "Home" },
                { id: "exams", label: "Examinations" },
                { id: "exam-place", label: "Exam Place" },
                { id: "history", label: "History & Results" },
                { id: "profile", label: "Profile" }
            ],
            profileSaving: false,

            profileForm: {
                name: "",
                department: ""
            },
        };
    },

    computed: {
        currentTitle() {
            const item = this.menuItems.find(
                item => item.id === this.activeSection
            );

            return item ? item.label : "Student Dashboard";
        },
        completedExaminationCount() {
            const now = new Date();

            return this.dashboard.bookings.filter(booking => {
                if (booking.booking_status !== "Attended") {
                    return false;
                }

                const slotEnd = new Date(
                    `${booking.date}T${booking.end_time}`
                );

                return slotEnd <= now;
            }).length;
        },
        filteredExaminations() {
            const search = this.searchText.toLowerCase().trim();

            if (!search) {
                return this.dashboard.available_examinations;
            }

            return this.dashboard.available_examinations.filter(exam =>
                [
                    exam.examination_name,
                    exam.course_name,
                    exam.course_code,
                    exam.examination_type
                ].some(value =>
                    String(value || "").toLowerCase().includes(search)
                )
            );
        },
        bookedSlots() {
            return this.dashboard.bookings.filter(
                booking => booking.booking_status === "Booked"
            );
        },

        examinationTypes() {
            return [
                "Viva",
                "Practical",
                "Project Demo",
                "Assessment"
            ];
        },

        filteredAvailableSlots() {
            const search = this.slotSearchText.toLowerCase().trim();

            return this.dashboard.available_slots.filter(slot => {
                const matchesSearch = [
                    slot.examination_name,
                    slot.course_name,
                    slot.course_code,
                    slot.examination_type
                ].some(value =>
                    String(value || "").toLowerCase().includes(search)
                );

                const matchesType =
                    !this.availableTypeFilter ||
                    slot.examination_type === this.availableTypeFilter;

                return matchesSearch && matchesType;
            });
        },
    },

    mounted() {
        this.loadDashboard();
    },

    methods: {

        async loadDashboard() {
            this.message = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/student/dashboard",
                    {
                        headers: {
                            Authorization: `Bearer ${this.token}`
                        }
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.message || "Unable to load dashboard."
                    );
                }

                this.dashboard = data;
                this.profileForm.name = data.profile.name || "";
                this.profileForm.department = data.profile.department || "";

            } catch (error) {
                this.message = error.message;

            } finally {
                this.loading = false;
            }
        },

        viewExamination(examination) {
            this.selectedExamination = examination;
        },

        async bookSlot(slot) {
            if (this.bookingSlotId !== null) return;

            this.bookingSlotId = slot.id;
            this.message = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/student/bookings",
                    {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                            Authorization: `Bearer ${this.token}`
                        },
                        body: JSON.stringify({
                            slot_id: slot.id
                        })
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Booking failed.");
                }

                this.message = data.message;
                this.messageType = "success";

                await this.loadDashboard();

            } catch (error) {
                this.message = error.message;
                this.messageType = "error";

            } finally {
                this.bookingSlotId = null;
            }
        },
        async markPresent(booking) {
            if (this.attendanceBookingId !== null) return;

            this.attendanceBookingId = booking.id;
            this.message = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/student/bookings/${booking.id}/attendance`,
                    {
                        method: "POST",
                        headers: {
                            Authorization: `Bearer ${this.token}`
                        }
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.message || "Unable to mark attendance."
                    );
                }

                this.message = data.message;
                this.messageType = "success";

                await this.loadDashboard();

            } catch (error) {
                this.message = error.message;
                this.messageType = "error";

            } finally {
                this.attendanceBookingId = null;
            }
        },
        canCancelBooking(booking) {
            if (booking.booking_status !== "Booked") {
                return false;
            }

            const examinationStart = new Date(
                `${booking.date}T${booking.start_time}`
            );

            return examinationStart > new Date();
        },

        async cancelBooking(booking) {
            if (this.cancellingBookingId !== null) return;

            const confirmed = window.confirm(
                "Are you sure you want to cancel this booking?"
            );

            if (!confirmed) return;

            this.cancellingBookingId = booking.id;
            this.message = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/student/bookings/${booking.id}/cancel`,
                    {
                        method: "PUT",
                        headers: {
                            Authorization: `Bearer ${this.token}`
                        }
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Cancellation failed.");
                }

                this.message = data.message;
                this.messageType = "success";

                await this.loadDashboard();

            } catch (error) {
                this.message = error.message;
                this.messageType = "error";

            } finally {
                this.cancellingBookingId = null;
            }
        },

        async updateProfile() {
            if (this.profileSaving) return;

            this.profileSaving = true;
            this.message = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/student/profile",
                    {
                        method: "PUT",
                        headers: {
                            "Content-Type": "application/json",
                            Authorization: `Bearer ${this.token}`
                        },
                        body: JSON.stringify(this.profileForm)
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Profile update failed.");
                }

                this.message = data.message;
                this.messageType = "success";

                await this.loadDashboard();

            } catch (error) {
                this.message = error.message;
                this.messageType = "error";

            } finally {
                this.profileSaving = false;
            }
        },
        viewBookingDetails(booking) {
            this.selectedBooking = booking;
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

        formatDate(value) {
            if (!value) return "-";

            // Handles YYYY-MM-DD and ISO date-time values
            const datePart = value.split("T")[0];
            const [year, month, day] = datePart.split("-");

            if (!year || !month || !day) return value;

            return `${day}:${month}:${year}`;
        },
        formatBookingStatus(status) {
    if (status === "Attended") {
        return "Attended Exam";
    }

    return status;
},


    }
};
</script>
