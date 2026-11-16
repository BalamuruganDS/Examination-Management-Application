
<template>
  <div v-if="examinations.length === 0" class="student-empty">
    No examinations found.
  </div>

  <div v-else class="table-responsive">
    <table class="table table-hover align-middle">
      <thead>
        <tr>
          <th>Examination
          </th>
          <th>Course</th>
          <th>Date</th>
          <th>Type</th>
          <th>Duration</th>
          <th>Status</th>
          <th>Action</th>
        </tr>
      </thead>

      <tbody>
        <tr v-for="exam in examinations" :key="exam.id">
          <td>{{ exam.examination_name }}</td>
          <td>{{ exam.course_code }} - {{ exam.course_name }}</td>
          <td>{{ exam.examination_date || "Not set" }}</td>
          <td>{{ exam.examination_type }}</td>
          <td>{{ exam.duration }} min</td>
          <td>{{ exam.examination_status }}</td>
          <td>
            <button
              class="btn btn-sm btn-outline-primary"
              @click="$emit('view', exam)"
            >
              View
            </button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script>
export default {
  name: "ExaminationTable",

  props: {
    examinations: {
      type: Array,
      default: () => []
    }
  },

  emits: ["view"]
};
</script>
