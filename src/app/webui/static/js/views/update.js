// Update dialog: "version X is available" -> Install / Later / Skip, then download + verify progress.
// Release notes come from GitHub and are shown as plain text (never as HTML).

import { call } from "../api.js";
import { closeModal, h, meter, showModal, toast } from "../dom.js";
import { t } from "../store.js";

let dialogOpen = false;
let dismissedVersion = "";

async function invoke(method) {
  try {
    return await call(method);
  } catch (err) {
    toast(err.message || String(err), "error");
    return undefined;
  }
}

function close() {
  dialogOpen = false;
  closeModal();
}

function progressLine(state) {
  if (state.phase !== "downloading") return null;
  return meter("", `${Math.round((state.progress || 0) * 100)}%`, state.progress || 0);
}

function actions(state) {
  const later = h("button", { type: "button", class: "ghost", onclick: () => { dismissedVersion = state.version; close(); } },
    t("updates.btn_later", "Later"));
  if (state.phase === "downloading" || state.phase === "verifying") {
    return [h("button", { type: "button", class: "ghost", onclick: () => void invoke("update_cancel") }, t("updates.btn_cancel", "Cancel"))];
  }
  if (state.phase === "installing") return [];
  const skip = h("button", { type: "button", class: "ghost", onclick: () => { close(); void invoke("update_skip"); } },
    t("updates.btn_skip", "Skip this version"));
  const page = h("button", { type: "button", onclick: () => void invoke("update_open_page") }, t("updates.btn_open_page", "Open download page"));
  if (!state.can_install) return [skip, later, page];
  const install = h("button", { type: "button", class: "primary", onclick: () => void invoke("update_install") }, t("updates.btn_install", "Install update"));
  return [skip, later, install];
}

function render(state) {
  const statusCls = state.phase === "error" ? "st-err" : state.phase === "manual" ? "st-warn" : "dim";
  showModal({
    title: t("updates.title_fmt", "Version {version} is available", { version: state.version }),
    sub: t("updates.current_fmt", "You have version {current}.", { current: state.current }),
    body: [
      state.notes ? h("div", { class: "dim", style: { fontSize: "11px", margin: "4px 0" } }, t("updates.notes_title", "What's new")) : null,
      state.notes ? h("pre", { class: "update-notes", style: { whiteSpace: "pre-wrap", maxHeight: "260px", overflow: "auto", margin: 0 } }, state.notes) : null,
      state.message ? h("div", { class: statusCls, style: { marginTop: "10px" } }, state.message) : null,
      progressLine(state),
    ],
    actions: actions(state),
  });
  dialogOpen = true;
}

/** Handles 'update' events from Python; shows the dialog once per version unless the user said Later. */
export function onUpdateEvent(state) {
  if (!state || !state.version) {
    if (dialogOpen) close();
    return;
  }
  if (state.phase === "available" && !dialogOpen && dismissedVersion === state.version) return;
  render(state);
}

/** Settings "Check now": asks GitHub regardless of the startup setting. */
export async function checkForUpdatesNow() {
  dismissedVersion = "";
  const state = await invoke("update_check_now");
  if (state && !state.version) toast(t("updates.up_to_date", "You have the latest version."));
}
