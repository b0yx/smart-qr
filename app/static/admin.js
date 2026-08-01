const body = document.body;
const sidebarToggle = document.querySelector("[data-sidebar-toggle]");
const sidebarOverlay = document.querySelector("[data-sidebar-overlay]");
const toast = document.querySelector("#admin-toast");
let toastTimer;

function setSidebar(open) {
  body.classList.toggle("sidebar-open", open);
  sidebarToggle?.setAttribute("aria-expanded", String(open));
}

sidebarToggle?.addEventListener("click", () => {
  setSidebar(!body.classList.contains("sidebar-open"));
});
sidebarOverlay?.addEventListener("click", () => setSidebar(false));

function hideToast() {
  toast?.classList.remove("visible");
}

function showToast(message, type = "success") {
  if (!toast) return;
  window.clearTimeout(toastTimer);
  toast.querySelector("[data-toast-message]").textContent = message;
  toast.classList.remove("success", "error");
  toast.classList.add("visible", type);
  toastTimer = window.setTimeout(hideToast, 3500);
}

document.querySelector("[data-toast-close]")?.addEventListener("click", hideToast);
if (toast?.classList.contains("visible")) {
  toastTimer = window.setTimeout(hideToast, 4500);
}

function showDialog(dialog) {
  if (dialog && !dialog.open) {
    dialog.showModal();
  }
}

const createDialog = document.querySelector("#create-application-dialog");
const editDialog = document.querySelector("#edit-application-dialog");
const deleteDialog = document.querySelector("#delete-application-dialog");
const editForm = document.querySelector("#edit-application-form");
const deleteForm = document.querySelector("#delete-application-form");

document.querySelectorAll("[data-open-create]").forEach((button) => {
  button.addEventListener("click", () => showDialog(createDialog));
});

document.querySelectorAll("[data-edit-application]").forEach((button) => {
  button.addEventListener("click", () => {
    editForm.action = `/applications/${button.dataset.applicationId}/edit`;
    editForm.elements.name.value = button.dataset.applicationName;
    editForm.elements.android_url.value = button.dataset.androidUrl;
    editForm.elements.ios_url.value = button.dataset.iosUrl;
    showDialog(editDialog);
  });
});

document.querySelectorAll("[data-delete-application]").forEach((button) => {
  button.addEventListener("click", () => {
    deleteForm.action = `/applications/${button.dataset.applicationId}/delete`;
    document.querySelector("#delete-application-name").textContent =
      button.dataset.applicationName;
    showDialog(deleteDialog);
  });
});

document.querySelectorAll("[data-close-dialog]").forEach((button) => {
  button.addEventListener("click", () => button.closest("dialog").close());
});

document.querySelectorAll("dialog").forEach((dialog) => {
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
});

async function copyText(value) {
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(value);
    return;
  }
  const temporaryInput = document.createElement("textarea");
  temporaryInput.value = value;
  temporaryInput.setAttribute("readonly", "");
  temporaryInput.className = "clipboard-helper";
  document.body.appendChild(temporaryInput);
  temporaryInput.select();
  document.execCommand("copy");
  temporaryInput.remove();
}

document.querySelectorAll("[data-copy-link]").forEach((button) => {
  button.addEventListener("click", async () => {
    try {
      await copyText(button.dataset.copyLink);
      showToast("Smart Link copied");
    } catch {
      showToast("Unable to copy the Smart Link", "error");
    }
  });
});

document.querySelectorAll("form[data-loading-form]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    const submitter = event.submitter;
    if (!submitter) return;
    form.setAttribute("aria-busy", "true");
    submitter.disabled = true;
    submitter.classList.add("loading");
    if (submitter.dataset.loadingLabel) {
      submitter.dataset.originalLabel = submitter.textContent;
      submitter.textContent = submitter.dataset.loadingLabel;
    }
  });
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && body.classList.contains("sidebar-open")) {
    setSidebar(false);
    sidebarToggle?.focus();
  }
});

const requestedDialog = body.dataset.openDialog;
if (requestedDialog === "create") showDialog(createDialog);
if (requestedDialog === "edit") showDialog(editDialog);
