<template>
  <section class="announcements" aria-label="Announcements">
    <nav class="d-flex flex-wrap gap-2 mb-4" aria-label="Message categories">
      <button v-for="tab in tabs" :key="tab.id" type="button" class="btn btn-sm"
        :class="category === tab.id ? 'btn-primary' : 'btn-outline-primary'"
        :aria-pressed="category === tab.id" :disabled="sending || savingTemplate" @click="openCategory(tab.id)">
        {{ tab.label }}
      </button>
    </nav>

    <template v-if="isAdmin && category === 'templates'">
      <form class="announcements-panel mb-4" @submit.prevent="saveTemplate">
        <h4 class="h5 mb-3">Create a reusable template</h4>
        <label for="template-name" class="form-label">Template name</label>
        <input id="template-name" v-model.trim="templateForm.name" class="form-control mb-3" maxlength="100" required
          :disabled="savingTemplate">
        <label for="template-header" class="form-label">Header</label>
        <textarea id="template-header" v-model.trim="templateForm.header" class="form-control mb-3" rows="2" maxlength="1000"
          :disabled="savingTemplate"></textarea>
        <label for="template-footer" class="form-label">Footer</label>
        <textarea id="template-footer" v-model.trim="templateForm.footer" class="form-control mb-3" rows="2" maxlength="1000"
          :disabled="savingTemplate"></textarea>
        <button class="btn btn-primary" type="submit"
          :disabled="savingTemplate || loadingTemplates || !templateForm.name || !(templateForm.header || templateForm.footer)">
          {{ savingTemplate ? "Saving…" : "Save template" }}
        </button>
        <p v-if="templateSaveError" class="text-danger mt-3 mb-0" role="alert">{{ templateSaveError }}</p>
        <p v-if="templateSaved" class="text-success mt-3 mb-0" role="status">Template saved.</p>
      </form>
      <div class="announcements-panel">
        <h4 class="h5 mb-3">Saved templates</h4>
        <p v-if="loadingTemplates" role="status">Loading templates…</p>
        <div v-else-if="templateLoadError" role="alert">
          {{ templateLoadError }}
          <button type="button" class="btn btn-sm btn-outline-primary ms-2" @click="loadTemplates">Retry</button>
        </div>
        <p v-else-if="!templates.length" class="mb-0">No saved templates yet.</p>
        <article v-for="template in templates" :key="template.id" class="announcement-message">
          <h5 class="h6">{{ template.name }}</h5>
          <div v-if="template.header" class="announcement-body"><strong>Header</strong><br>{{ template.header }}</div>
          <div v-if="template.footer" class="announcement-body mt-2"><strong>Footer</strong><br>{{ template.footer }}</div>
        </article>
      </div>
    </template>

    <template v-else>
      <form v-if="isAdmin" class="announcements-panel mb-4" @submit.prevent="send">
        <h4 class="h5 mb-1">{{ category === 'direct' ? "New direct message" : "New announcement" }}</h4>
        <p class="text-muted mb-3">{{ audienceLabels[category] }}</p>

        <div v-if="category === 'direct'" class="mb-3">
          <label for="announcement-recipient-search" class="form-label">Find a recipient</label>
          <input id="announcement-recipient-search" v-model.trim="recipientSearch" type="search" class="form-control"
            placeholder="Search by name, email, or role" :disabled="sending || loadingRecipients">
          <p v-if="loadingRecipients" role="status" class="mt-2 mb-0">Loading recipients…</p>
          <div v-else-if="recipientError" class="mt-2" role="alert">
            {{ recipientError }}
            <button type="button" class="btn btn-sm btn-outline-primary ms-2" @click="loadRecipients">Retry</button>
          </div>
          <template v-else-if="recipientSearch">
            <ul v-if="matchingRecipients.length" class="list-group mt-2">
              <li v-for="recipient in matchingRecipients.slice(0, 8)" :key="recipient.id" class="list-group-item p-0">
                <button type="button" class="btn text-start w-100"
                  :disabled="sending" @click="selectRecipient(recipient)">
                  <strong>{{ recipient.name }}</strong>
                  <span class="d-block small">{{ recipient.role }} · {{ recipient.email }}</span>
                </button>
              </li>
            </ul>
            <p v-else class="mt-2 mb-0" role="status">No matching recipients.</p>
            <p v-if="matchingRecipients.length > 8" class="small mt-2 mb-0">Showing 8 matches. Refine your search to see others.</p>
          </template>
          <p v-if="selectedRecipient" class="mt-2 mb-0">
            <strong>To:</strong> {{ selectedRecipient.name }} ({{ selectedRecipient.email }})
            <button type="button" class="btn btn-link btn-sm" :disabled="sending" @click="selectedRecipient = null">Remove</button>
          </p>
        </div>

        <div v-if="templates.length" class="mb-3">
          <label for="announcement-template" class="form-label">Template</label>
          <select id="announcement-template" class="form-select" :value="draft.templateId"
            :disabled="sending" @change="applyTemplate($event.target.value)">
            <option value="">No template</option>
            <option v-for="template in templates" :key="template.id" :value="template.id">{{ template.name }}</option>
          </select>
        </div>
        <p v-if="templateLoadError" class="small">
          {{ templateLoadError }}
          <button type="button" class="btn btn-sm btn-link" @click="loadTemplates">Retry</button>
        </p>

        <label for="announcement-subject" class="form-label">Subject</label>
        <input id="announcement-subject" v-model.trim="draft.subject" class="form-control mb-3"
          maxlength="120" :disabled="sending" required>
        <template v-if="draft.templateId">
          <label for="announcement-header" class="form-label">Header</label>
          <textarea id="announcement-header" v-model.trim="draft.header" class="form-control mb-3"
            rows="2" maxlength="1000" :disabled="sending"></textarea>
        </template>
        <label for="announcement-body" class="form-label">Message</label>
        <textarea id="announcement-body" v-model.trim="draft.body" class="form-control mb-3"
          rows="4" maxlength="5000" :disabled="sending" required></textarea>
        <template v-if="draft.templateId">
          <label for="announcement-footer" class="form-label">Footer</label>
          <textarea id="announcement-footer" v-model.trim="draft.footer" class="form-control mb-3"
            rows="2" maxlength="1000" :disabled="sending"></textarea>
        </template>
        <p v-if="messageBody.length > 5000" class="text-danger" role="alert">
          Shorten the message to 5000 characters, including the header and footer.
        </p>
        <button type="submit" class="btn btn-primary"
          :disabled="sending || loading || !draft.subject || !draft.body || messageBody.length > 5000 || (category === 'direct' && !selectedRecipient)">
          {{ sending ? "Sending…" : category === "direct" ? "Send direct message" : "Publish announcement" }}
        </button>
        <p v-if="sendError" class="text-danger mt-3 mb-0" role="alert">{{ sendError }}</p>
        <p v-if="sent" class="text-success mt-3 mb-0" role="status">Message sent.</p>
      </form>

      <div class="announcements-panel">
        <div class="d-flex align-items-center justify-content-between gap-3 mb-3">
          <h4 class="h5 mb-0">{{ isAdmin ? "Sent messages" : currentLabel }}</h4>
          <button type="button" class="btn btn-sm btn-outline-primary" :disabled="loading || sending" @click="load">
            Refresh
          </button>
        </div>
        <p v-if="loading" role="status" class="mb-0">Loading messages…</p>
        <p v-else-if="error" class="text-danger mb-0" role="alert">{{ error }}</p>
        <p v-else-if="!visibleMessages.length" class="text-muted mb-0">No messages in this category yet.</p>
        <article v-for="item in visibleMessages" :key="item.id" class="announcement-message">
          <div class="d-flex justify-content-between flex-wrap gap-2 small mb-2">
            <span>{{ audienceLabels[item.audience] }}<template v-if="item.recipient">
              · {{ item.recipient.name }} ({{ item.recipient.email }})
            </template></span>
            <time :datetime="item.created_at">{{ new Date(item.created_at).toLocaleString() }}</time>
          </div>
          <h5 class="h6 mb-2">{{ item.subject }}</h5>
          <p class="announcement-body mb-0">{{ item.body }}</p>
        </article>
      </div>
    </template>
  </section>
</template>

<script>
import { readWithRetry } from "../api/readWithRetry.js";

const API = "http://localhost:5000/api/announcements";
const adminTabs = [
  { id: "public", label: "Public announcements" },
  { id: "students", label: "Students only" },
  { id: "examiners", label: "Examiners only" },
  { id: "direct", label: "Direct messages" },
  { id: "templates", label: "Templates" }
];
const recipientTabs = [
  { id: "announcements", label: "Announcements" },
  { id: "direct", label: "Direct messages" }
];

const emptyDraft = () => ({ subject: "", body: "", templateId: "", header: "", footer: "" });
const emptyTemplate = () => ({ name: "", header: "", footer: "" });

export default {
  props: {
    token: { type: String, required: true },
    isAdmin: { type: Boolean, default: false }
  },

  data() {
    return {
      category: this.isAdmin ? "public" : "announcements",
      drafts: { public: emptyDraft(), students: emptyDraft(), examiners: emptyDraft(), direct: emptyDraft() },
      announcements: [],
      recipients: [],
      recipientSearch: "",
      selectedRecipient: null,
      templates: [],
      templateForm: emptyTemplate(),
      loading: true,
      loadingRecipients: false,
      loadingTemplates: false,
      savingTemplate: false,
      templateSaved: false,
      sending: false,
      sent: false,
      error: "",
      recipientError: "",
      templateLoadError: "",
      templateSaveError: "",
      sendError: "",
      audienceLabels: {
        public: "All students and examiners",
        students: "Students only",
        examiners: "Examiners only",
        direct: "Direct message"
      }
    };
  },

  computed: {
    tabs() {
      return this.isAdmin ? adminTabs : recipientTabs;
    },
    currentLabel() {
      return this.tabs.find(tab => tab.id === this.category).label;
    },
    draft() {
      return this.drafts[this.category];
    },
    messageBody() {
      return [this.draft.header, this.draft.body, this.draft.footer].filter(Boolean).join("\n\n");
    },
    visibleMessages() {
      return this.announcements.filter(item =>
        this.category === "announcements" ? item.audience !== "direct" : item.audience === this.category
      );
    },
    matchingRecipients() {
      const terms = this.recipientSearch.toLowerCase().split(/\s+/);
      return this.recipients.filter(({ name, email, role }) =>
        terms.every(term => `${name} ${email} ${role}`.toLowerCase().includes(term))
      );
    }
  },

  mounted() {
    this.load();
    if (this.isAdmin) this.loadTemplates();
  },

  methods: {
    openCategory(category) {
      if (category === this.category) return;
      this.category = category;
      this.sent = false;
      this.sendError = "";
      if (this.isAdmin && category === "direct") this.loadRecipients();
    },

    selectRecipient(recipient) {
      this.selectedRecipient = recipient;
      this.recipientSearch = "";
    },

    async request(path = "", options = {}) {
      const sendRequest = options.method ? fetch : readWithRetry;
      const response = await sendRequest(API + path, {
        ...options,
        headers: {
          Authorization: `Bearer ${this.token}`,
          ...(options.body && { "Content-Type": "application/json" })
        }
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.message || data.msg || "The request failed. Please try again.");
      return data;
    },

    async load() {
      this.loading = true;
      this.error = "";
      try {
        this.announcements = (await this.request()).announcements;
      } catch (error) {
        this.error = error.message;
      } finally {
        this.loading = false;
      }
    },

    async loadRecipients() {
      if (this.loadingRecipients) return;
      this.loadingRecipients = true;
      this.recipientError = "";
      try {
        this.recipients = (await this.request("/recipients")).recipients;
        if (this.selectedRecipient) {
          this.selectedRecipient = this.recipients.find(person => person.id === this.selectedRecipient.id) ?? null;
        }
      } catch (error) {
        this.recipientError = error.message;
      } finally {
        this.loadingRecipients = false;
      }
    },

    async loadTemplates() {
      if (this.loadingTemplates) return;
      this.loadingTemplates = true;
      this.templateLoadError = "";
      try {
        this.templates = (await this.request("/templates")).templates;
      } catch (error) {
        this.templateLoadError = error.message;
      } finally {
        this.loadingTemplates = false;
      }
    },

    async saveTemplate() {
      if (this.savingTemplate) return;
      this.savingTemplate = true;
      this.templateSaveError = "";
      this.templateSaved = false;
      try {
        const { template } = await this.request("/templates", {
          method: "POST",
          body: JSON.stringify(this.templateForm)
        });
        this.templates.push(template);
        this.templates.sort((first, second) => first.name.localeCompare(second.name));
        this.templateForm = emptyTemplate();
        this.templateSaved = true;
      } catch (error) {
        this.templateSaveError = error.message;
      } finally {
        this.savingTemplate = false;
      }
    },

    applyTemplate(id) {
      const template = this.templates.find(item => String(item.id) === id);
      this.draft.templateId = template?.id ?? "";
      this.draft.header = template?.header ?? "";
      this.draft.footer = template?.footer ?? "";
    },

    async send() {
      if (this.sending) return;
      this.sending = true;
      this.sent = false;
      this.sendError = "";
      const audience = this.category;
      try {
        const { announcement } = await this.request("", {
          method: "POST",
          body: JSON.stringify({
            subject: this.draft.subject,
            body: this.messageBody,
            audience,
            recipient_id: audience === "direct" ? this.selectedRecipient.id : null
          })
        });
        this.announcements.unshift(announcement);
        this.drafts[audience] = emptyDraft();
        if (audience === "direct") this.selectedRecipient = null;
        this.sent = true;
      } catch (error) {
        this.sendError = error.message;
        if (audience === "direct") this.loadRecipients();
      } finally {
        this.sending = false;
      }
    }
  }
};
</script>

<style scoped>
.announcements {
  max-width: 64rem;
}

.announcements-panel,
.announcement-message {
  border: 1px solid var(--border);
  border-radius: 0.625rem;
  padding: 1rem;
}

.announcements-panel {
  background: var(--white);
}

.announcement-message {
  background: var(--background);
  overflow-wrap: anywhere;
}

.announcement-message + .announcement-message {
  margin-top: 0.75rem;
}

.announcement-body {
  white-space: pre-wrap;
}
</style>
