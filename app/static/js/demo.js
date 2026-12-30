"use strict";

const tour = document.querySelector("#tour");
const box = tour.querySelector("#tour-result");
const loginForm = tour.querySelector("#tour-login");
const editor = tour.querySelector("#tour-edit");
const controls = tour.querySelector("#tour-actions");
const rows = tour.querySelector("#tour-list");
const checkpoint = tour.querySelector("#tour-checkpoint");
let sample = null;
let selected = null;
let preview = false;
let busy = false;

function feedback(message, style = "") {
  box.textContent = message;
  box.className = style;
  box.scrollIntoView({block: "nearest"});
}

function drawSamples(failed = null) {
  rows.replaceChildren();
  const admin = sample.admin;
  tour.querySelector(".tour-label").textContent = preview ? "BROWSER SIMULATION · DISPOSABLE DATA" :
    "FASTAPI DEMO · " + (admin ? "ADMIN · admin" : "VISITOR");
  for (const button of controls.querySelectorAll("[data-step]")) {
    const step = button.dataset.step;
    button.hidden = step === "login" ? admin || preview :
      step === "logout" ? !admin : step === "reset" ? !admin && !preview :
      step === "start" ? !preview : step === "preview";
  }
  tour.querySelector("#tour-note").textContent = preview ?
    "Local SHA-256 simulation. Changes stay in this tab. No admin session or signed checkpoint." :
    "Temporary server copy · 30 minutes. The reference checks the original length and last hash. It is held in memory. Close and reopen to resume.";
  sample.records.forEach((record, index) => {
    const row = document.createElement("article");
    const detail = document.createElement("details");
    detail.classList.toggle("bad", index + 1 === failed);
    const summary = document.createElement("summary");
    for (const [tag, value] of [
      ["b", "#" + record.sequence], ["strong", record.action + (record.amount == null ? "" : " · ₹" + record.amount.toLocaleString("en-IN"))],
      ["code", "Prev " + shortHash(record.previous_hash)], ["code", "Hash " + shortHash(record.current_hash)]
    ]) {
      const field = document.createElement(tag);
      field.textContent = value;
      summary.append(field);
    }
    detail.append(summary);
    for (const value of [record.actor_id + " · " + record.resource_id + " · " + record.timestamp,
      "Previous hash " + record.previous_hash, "Current hash " + record.current_hash]) {
      const field = document.createElement("div");
      field.textContent = value;
      detail.append(field);
    }
    const edit = document.createElement("button");
    edit.className = "button button-muted";
    edit.textContent = admin || preview ? "Edit" : "Sign in to edit";
    edit.setAttribute("aria-label", edit.textContent + " #" + record.sequence);
    edit.onclick = () => {
      selected = record.sequence;
      if (admin || preview) openEditor(record);
      else showLogin();
    };
    row.append(detail, edit);
    rows.append(row);
  });
}

function showLogin() {
  loginForm.hidden = false;
  loginForm.elements.username.focus();
}

function openEditor(record) {
  editor.hidden = false;
  editor.querySelector("#selection").textContent = "Edit record #" + record.sequence;
  editor.querySelector("#original").textContent = "Before · " + record.action + " · " +
    (record.amount == null ? "No amount" : "₹" + record.amount);
  editor.elements.action.value = record.action;
  editor.elements.amount.value = record.amount ?? "";
  editor.elements.amount.required = record.amount != null;
  const other = editor.elements.other;
  other.replaceChildren();
  for (const item of sample.records) {
    if (item.sequence !== selected) other.add(new Option("#" + item.sequence, item.sequence));
  }
  editor.querySelector('[data-step="swap"]').disabled = !other.length;
  editor.elements.action.focus();
}

async function requestDemo(path, method = "POST", payload) {
  const response = await fetch("/api/demo/" + path, {
    method, headers: {"Content-Type": "application/json"},
    body: payload && JSON.stringify(payload), cache: "no-store"
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(path === "login" && response.status === 401 ? "Incorrect username or password." :
      path === "login" && response.status === 503 ? "Configure LEDGERLOCK_DEMO_PASSWORD on the server to sign in." :
      body.error?.message || "Request failed. Check the input and try again.");
    error.status = response.status;
    throw error;
  }
  return body;
}

async function simulate() {
  const records = [];
  for (const action of ["Signed in", "Opened invoice", "Requested payment", "Approved invoice", "Signed out"]) {
    const record = {sequence: records.length + 1, timestamp: new Date().toISOString(),
      event_type:"DEMO", actor_id:"demo-01", action, resource_id:"invoice-42", outcome:"SUCCESS",
      previous_hash: records.at(-1)?.current_hash ?? GENESIS_HASH};
    if (record.sequence === 3) record.amount = 500;
    record.current_hash = await browserHash(record);
    records.push(record);
  }
  return {records, admin:false};
}

function browserHash(record) {
  return sha256(JSON.stringify({...JSON.parse(canonicalRecord(record)), amount:record.amount}));
}

async function checkBrowser() {
  for (const [i, row] of sample.records.entries()) {
    if (row.sequence !== i + 1 || row.previous_hash !== (sample.records[i-1]?.current_hash ?? GENESIS_HASH)
        || await browserHash(row) !== row.current_hash) {
      return {valid:false, failed_position:i+1, message:"Sequence, link or hash mismatch at #" + row.sequence + ".", checkpoint_status:"unavailable"};
    }
  }
  return {valid:true, checkpoint_status:"unavailable"};
}

async function runTour(step) {
  if (busy) return;
  busy = true;
  for (const panel of [controls, loginForm, editor, rows]) panel.inert = true;
  try {
    if (step === "login") return showLogin();
    if (step === "cancel") {
      editor.hidden = true;
      selected = null;
      return;
    }
    if (step === "start" || step === "preview") {
      preview = step === "preview";
      sample = null;
      rows.replaceChildren();
      editor.hidden = loginForm.hidden = controls.hidden = true;
      selected = null;
      checkpoint.textContent = "Checkpoint · Unchecked";
      feedback("Loading five sample records…");
      sample = preview ? await simulate() : await requestDemo("start");
      controls.hidden = false;
      drawSamples();
      feedback("Press Verify, then choose a record to change.");
      return;
    }
    if (step === "verify") {
      feedback("Checking records…");
      const result = preview ? await checkBrowser() : await requestDemo("verify");
      const failed = result.failed_position ?? (result.valid ? null : result.checked_records);
      drawSamples(failed);
      checkpoint.textContent = "Checkpoint · " + result.checkpoint_status +
        (result.checkpoint_status === "invalid" ? " · Expected five records ending at the original #5." : "");
      const mismatch = result.checkpoint_status === "invalid";
      feedback(result.valid ? "Chain valid · " + sample.records.length + " records checked." +
        (mismatch ? " The original ending is missing or different." : "") :
        "Integrity failure at position " + failed + ". " + result.message,
        result.valid && !mismatch ? "good" : "bad");
      return;
    }
    const records = sample.records;
    const index = records.findIndex(row => row.sequence === selected);
    let message = "Changed · Verify again";
    if (step === "signin") {
      sample = await requestDemo("login", "POST", Object.fromEntries(new FormData(loginForm)));
      loginForm.hidden = true;
      message = "Signed in as admin. Choose a record to edit.";
    } else if (step === "logout") {
      sample = await requestDemo("logout");
      message = "Signed out · Visitor access";
    } else if (step === "reset") {
      sample = preview ? await simulate() : await requestDemo("reset");
      message = "Original five records restored. Verify again.";
    } else if (step === "save") {
      const action = editor.elements.action.value.trim();
      const amount = editor.elements.amount.value;
      if (!action) return feedback("Enter an action.", "bad");
      const patch = {action};
      if (amount !== "") patch.amount = Number(amount);
      if (action === records[index].action && patch.amount === records[index].amount)
        return feedback("Change the action or amount before saving.");
      if (preview) Object.assign(records[index], patch);
      else sample = await requestDemo("records/" + selected, "PATCH", patch);
    } else if (step === "delete") {
      if (preview) records.splice(index, 1);
      else sample = await requestDemo("records/" + selected, "DELETE");
    } else if (step === "swap") {
      const other = Number(editor.elements.other.value);
      if (preview) {
        const j = records.findIndex(row => row.sequence === other);
        [records[index], records[j]] = [records[j], records[index]];
      } else sample = await requestDemo("swap", "POST", {first_sequence:selected, second_sequence:other});
    }
    editor.hidden = true;
    drawSamples();
    if (step === "signin" && selected != null) openEditor(sample.records.find(row => row.sequence === selected));
    else selected = null;
    if (!["signin","logout"].includes(step)) checkpoint.textContent = "Checkpoint · Unchecked";
    feedback(message);
  } catch (error) {
    if (!sample || (error.status === 401 && step !== "signin")) {
      sample = null;
      rows.replaceChildren();
      loginForm.hidden = editor.hidden = true;
      controls.hidden = false;
      for (const btn of controls.children) btn.hidden = !["start","preview"].includes(btn.dataset.step);
      feedback("Server demo unavailable or expired. Retry or use the browser simulation.", "bad");
    } else feedback(error.message, "bad");
  } finally {
    loginForm.elements.password.value = "";
    for (const panel of [controls, loginForm, editor, rows]) panel.inert = false;
    busy = false;
  }
}

document.querySelector("#start-tour").onclick = () => {
  tour.showModal();
  if (!sample) runTour("start");
};
tour.addEventListener("close", () => {
  loginForm.reset();
  editor.hidden = loginForm.hidden = true;
  selected = null;
});
tour.addEventListener("click", event => {
  if (event.target.dataset.step) runTour(event.target.dataset.step);
});
loginForm.onsubmit = event => { event.preventDefault(); runTour("signin"); };
editor.onsubmit = event => { event.preventDefault(); runTour("save"); };
