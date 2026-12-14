// MODELS page: filters | catalog table | detail card.

import { act } from "../actions.js";
import { closeModal, h, meter, mount, panel, row, select, showMenuAt, showModal, toast, toggle } from "../dom.js";
import { store, t } from "../store.js";

const ui = { query: "", installedOnly: false, favoritesOnly: false, arch: "", stem: "", sel: null, sort: null, sortDir: 1, scrollTop: 0 };

export async function loadModels() {
  const data = await act("list_models");
  if (data) store.models = data;
  return data;
}

function statusRank(m) {
  return m.installed ? 2 : m.download ? 1 : 0;
}

function defaultSortDir(key) {
  return key === "fav" || key === "stems" || key === "size" || key === "status" ? -1 : 1;
}

function compareModels(a, b) {
  if (!ui.sort) {
    return Number(b.installed) - Number(a.installed) || a.name.localeCompare(b.name) || a.id.localeCompare(b.id);
  }
  let cmp = 0;
  if (ui.sort === "fav") cmp = Number(a.favorite) - Number(b.favorite);
  else if (ui.sort === "name") cmp = a.name.localeCompare(b.name);
  else if (ui.sort === "arch") cmp = a.architecture.localeCompare(b.architecture);
  else if (ui.sort === "stems") cmp = a.stems.length - b.stems.length;
  else if (ui.sort === "size") cmp = (a.size_mb || 0) - (b.size_mb || 0);
  else if (ui.sort === "status") cmp = statusRank(a) - statusRank(b);
  if (cmp !== 0) return cmp * ui.sortDir;
  return a.name.localeCompare(b.name) || a.id.localeCompare(b.id);
}

function filtered(models) {
  const q = ui.query.trim().toLowerCase();
  return models
    .filter((m) => !ui.installedOnly || m.installed)
    .filter((m) => !ui.favoritesOnly || m.favorite)
    .filter((m) => !ui.arch || m.architecture === ui.arch)
    .filter((m) => !ui.stem || (m.stems || []).includes(ui.stem))
    .filter((m) => !q || `${m.name} ${m.id} ${m.category} ${m.stems.join(" ")} ${m.author}`.toLowerCase().includes(q))
    .sort(compareModels);
}

function starIcon(active) {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", `star-ico${active ? " on" : ""}`);
  svg.setAttribute("aria-hidden", "true");
  const poly = document.createElementNS(NS, "polygon");
  poly.setAttribute("points", "12,2 15.09,8.26 22,9.27 17,14.14 18.18,21.02 12,17.77 5.82,21.02 7,14.14 2,9.27 8.91,8.26");
  svg.append(poly);
  return svg;
}

async function toggleModelFavorite(m) {
  const res = await act("toggle_favorite", m.id);
  if (res === undefined) return;
  m.favorite = Boolean(res);
  await loadModels();
  rerender();
}

function rerender() {
  renderModels(document.getElementById("page-models"), store.state);
}

// --- Integrity check (runs in Python; progress/result arrive as "verify" events) -----------------

function verifyBox(m) {
  const v = store.verify;
  if (!v || v.model_id !== m.id) return null;
  return h("div", { class: "verify-box", id: "verify-box", "aria-live": "polite" },
    h("div", { class: "mini" }, t("model_dialog.verify_title", "Integrity Check")),
    meter("", "", v.fraction, v.fraction > 0 ? "solid" : "indet"),
    h("div", { class: "dim", id: "verify-detail" }, v.detail || "…"),
  );
}

function showVerifyReport(name, result) {
  const actions = [h("button", { type: "button", class: result.can_redownload ? "ghost" : "primary", onclick: closeModal }, "OK")];
  if (result.can_redownload) {
    actions.push(h("button", {
      type: "button", class: "primary",
      onclick: async () => {
        closeModal();
        const res = await act("redownload_model", result.model_id);
        if (res?.catalog) { store.models = res.catalog; rerenderIfVisible(); }
      },
    }, t("web.btn_download", "Download")));
  }
  showModal({
    title: t("model_dialog.verify_title", "Integrity Check"),
    sub: name,
    body: [
      h("pre", { class: `report-pre ${result.ok ? "" : "st-warn"}` }, result.message || result.status),
      result.can_redownload ? h("p", {}, t("model_dialog.verify_redownload_prompt", "Delete the damaged files and download the model again?")) : null,
    ],
    actions,
  });
}

/** Handles Python "verify" events: started | progress | done. */
export function onVerifyEvent(ev) {
  if (ev.kind === "started" || ev.kind === "progress") {
    const first = !store.verify || store.verify.model_id !== ev.model_id;
    store.verify = { model_id: ev.model_id, fraction: ev.fraction || 0, detail: ev.detail || "" };
    const box = document.getElementById("verify-box");
    if (box && !first) {
      // Update in place: a full re-render ten times a second would steal focus from the search field.
      const bar = box.querySelector(".bar");
      bar.classList.toggle("indet", !(ev.fraction > 0));
      bar.classList.toggle("solid", ev.fraction > 0);
      bar.querySelector("i").style.width = `${(Math.max(0, Math.min(1, ev.fraction || 0)) * 100).toFixed(1)}%`;
      box.querySelector("#verify-detail").textContent = ev.detail || "…";
    } else {
      rerenderIfVisible();
    }
    return;
  }
  if (ev.kind !== "done") return;
  store.verify = null;
  if (ev.result?.catalog) store.models = ev.result.catalog;
  rerenderIfVisible();
  if (ev.cancelled) toast(ev.message || t("model_dialog.verify_cancelled", "Integrity check cancelled."));
  else if (ev.error) toast(ev.error, "error");
  else if (ev.result) showVerifyReport(ev.name || ev.model_id, ev.result);
}

function rerenderIfVisible() {
  if (store.page === "models") rerender();
}

function openEditLocalModal(m) {
  const nameIn = h("input", { type: "text", value: m.name, maxLength: 120, "aria-label": t("model_dialog.edit_name_label", "Display Name") });
  const descIn = h("textarea", { maxLength: 2000, "aria-label": t("model_dialog.edit_description_label", "Description") });
  descIn.value = m.description || "";
  const save = async () => {
    const name = nameIn.value.trim();
    if (!name) { toast(t("web.err_name_required", "Enter a model name."), "error"); nameIn.focus(); return; }
    const res = await act("update_local_model", m.id, name, descIn.value);
    if (res?.catalog) {
      store.models = res.catalog;
      closeModal();
      rerender();
    }
  };
  nameIn.addEventListener("keydown", (e) => { if (e.key === "Enter") void save(); });
  showModal({
    title: t("model_dialog.edit_local_title", "Edit Local Model"),
    sub: m.id,
    body: [
      h("div", { class: "row" }, h("span", {}, t("model_dialog.edit_name_label", "Display Name").replace(/:$/, "")), nameIn),
      h("div", { class: "mini" }, t("model_dialog.edit_description_label", "Description").replace(/:$/, "")),
      descIn,
    ],
    actions: [
      h("button", { type: "button", class: "ghost", onclick: closeModal }, t("web.modal_cancel", "Cancel")),
      h("button", { type: "button", class: "primary", onclick: save }, t("model_dialog.btn_save", "Save")),
    ],
  });
  nameIn.focus();
  nameIn.select();
}

async function useModel(m) {
  if (await act("select_model", m.id)) { await loadModels(); rerender(); }
}

async function startVerify(m) {
  const res = await act("verify_model", m.id);
  if (res && !store.verify) onVerifyEvent({ kind: "started", model_id: m.id, fraction: 0, detail: "" });
}

/** One primary action per card: download when missing, otherwise use (or show it is active). */
function primaryAction(m, current, downloading) {
  if (!m.installed) {
    return downloading
      ? h("button", { type: "button", onclick: async () => { await act("cancel_download", m.id); await loadModels(); rerender(); } }, t("web.btn_cancel", "Cancel"))
      : h("button", { class: "primary", type: "button", onclick: async () => { await act("download_models", [m.id]); await loadModels(); rerender(); } }, t("web.btn_download", "Download"));
  }
  return h("button", { class: "primary", type: "button", disabled: current, onclick: () => useModel(m) },
    current ? `✓ ${t("web.status_active", "Active")}` : t("web.btn_use_model", "Use model"));
}

/** Secondary and maintenance actions live in the "⋯" menu. */
function modelMenuItems(m, current) {
  const items = [];
  if (!m.installed && !current) items.push({ label: t("web.btn_use_model", "Use model"), onClick: () => useModel(m) });
  if (m.installed) {
    items.push({ label: t("web.btn_verify", "Verify"), disabled: Boolean(store.verify), onClick: () => startVerify(m) });
  }
  if (m.source === "local") {
    items.push({ label: t("model_dialog.btn_edit_local", "Edit Local...").replace(/\.\.\.$|…$/, ""), onClick: () => openEditLocalModal(m) });
  }
  const danger = [];
  if (m.can_delete) {
    danger.push({
      label: t("web.btn_delete_cache", "Delete cache"), danger: true,
      onClick: () => confirmActionModal(
        t("web.confirm_delete_title", "Confirm Deletion"),
        deleteCacheBody(m),
        t("web.btn_delete_cache", "Delete cache"),
        true,
        async () => {
          const res = await act("delete_model_cache", m.id);
          if (res?.catalog) store.models = res.catalog;
          rerender();
        },
      ),
    });
  }
  if (m.source === "local") {
    danger.push({
      label: t("web.btn_remove_local", "Remove local"), danger: true,
      onClick: () => confirmActionModal(
        t("web.confirm_delete_title", "Confirm Deletion"),
        m.name,
        t("web.btn_remove_local", "Remove local"),
        true,
        async () => {
          const res = await act("remove_local_model", m.id);
          if (res?.catalog) store.models = res.catalog;
          rerender();
        },
      ),
    });
  }
  if (danger.length) {
    if (items.length) items.push("-");
    items.push(...danger);
  }
  if (!items.length) items.push({ label: "—", disabled: true, onClick: () => {} });
  return items;
}

/** Deleting from the shared (per-PC) store affects every Windows user, so say so before confirming. */
function deleteCacheBody(m) {
  const body = t("model_dialog.confirm_delete_body", "Delete cached files for {name} ({size})?", { name: m.name, size: `${m.managed_mb} MB` });
  if (!store.state?.storage?.shared) return body;
  const warn = t("models_storage.delete_shared_warning", "This model is in the shared folder: deleting it removes it for all users of this PC.");
  return `${body}\n\n${warn}`;
}

function confirmActionModal(title, bodyText, confirmLabel, danger, onConfirm) {
  showModal({
    title,
    body: [h("div", { style: { whiteSpace: "pre-wrap", fontSize: "12px", lineHeight: "1.5" } }, bodyText)],
    actions: [
      h("button", { type: "button", class: "ghost", onclick: closeModal }, t("web.modal_cancel", "Cancel")),
      h("button", {
        type: "button", class: danger ? "stop" : "primary",
        onclick: async () => { closeModal(); await onConfirm(); },
      }, confirmLabel),
    ],
  });
}

function openImportLocalModal(data, s) {
  const archList = data.local_architectures || ["mel_band_roformer", "bs_roformer", "mdx23c", "scnet", "bandit_v2", "bandit", "vr"];
  let chosenArch = archList[0] || "mel_band_roformer";
  let policy = "copy";
  const nameIn = h("input", { type: "text", placeholder: "My Custom RoFormer" });
  const weightsIn = h("input", { type: "text", placeholder: "weights.ckpt / .safetensors" });
  const configIn = h("input", { type: "text", placeholder: "config.yaml" });
  const matchNote = h("div", { class: "dim", style: { fontSize: "11px", marginTop: "6px" } }, "");

  showModal({
    title: t("local_import.title", "Import Local Model"),
    sub: "checkpoint + config",
    body: [
      h("div", { class: "row" }, h("span", {}, t("local_import.model_name", "Model Name")), nameIn),
      h("div", { class: "row" }, h("span", {}, t("local_import.architecture", "Architecture")), select(chosenArch, archList, (v) => { chosenArch = v; })),
      h("div", { class: "mini" }, t("local_import.weights_file", "Weights File")),
      h("div", { class: "lab-file-row" },
        weightsIn,
        h("button", {
          type: "button", class: "sm",
          onclick: async () => {
            const res = await act("pick_weights_file");
            if (!res) return;
            weightsIn.value = res.weights_path || "";
            if (!nameIn.value.trim() && res.suggested_name) nameIn.value = res.suggested_name;
            if (!configIn.value.trim() && res.config_path) {
              configIn.value = res.config_path;
              matchNote.textContent = t("local_import.config_autofilled_fmt", "Auto-detected config: {name}", { name: res.config_path.split(/[\\/]/).pop() });
            }
          },
        }, t("local_import.browse", "Browse...")),
      ),
      h("div", { class: "mini" }, t("local_import.config_file", "YAML Config File")),
      h("div", { class: "lab-file-row" },
        configIn,
        h("button", {
          type: "button", class: "sm",
          onclick: async () => {
            const res = await act("pick_config_file");
            if (res?.config_path) configIn.value = res.config_path;
          },
        }, t("local_import.browse", "Browse...")),
      ),
      h("div", { class: "btnrow" },
        h("button", {
          type: "button", class: "sm ghost",
          disabled: Boolean(s?.settings?.offline_mode),
          onclick: async () => {
            const w = weightsIn.value.trim();
            if (!w) { matchNote.textContent = t("local_import.match_need_weights", "Select weights first."); return; }
            const res = await act("match_local_config", chosenArch, w);
            if (!res) return;
            if (res.matched) {
              configIn.value = res.config_path;
              matchNote.textContent = t("local_import.match_found_fmt", "Matched config from {name}", { name: res.source_model_name });
            } else {
              matchNote.textContent = t("local_import.match_none", "No matching catalog config found.");
            }
          },
        }, t("local_import.btn_match_config", "Auto-Match Catalog Config")),
      ),
      matchNote,
      h("div", { class: "row" },
        h("span", {}, t("local_import.storage_policy", "Storage")),
        select(policy, [
          { value: "copy", label: t("local_import.policy_copy", "Copy into library") },
          { value: "reference", label: t("local_import.policy_reference", "Reference in place") },
        ], (v) => { policy = v; }),
      ),
      h("div", { class: "dim", style: { fontSize: "10px", marginTop: "8px", lineHeight: "1.4" } }, t("local_import.security_note", "")),
    ],
    actions: [
      h("button", { type: "button", class: "ghost", onclick: closeModal }, t("local_import.btn_cancel", "Cancel")),
      h("button", {
        type: "button", class: "primary",
        onclick: async () => {
          const w = weightsIn.value.trim();
          if (!w) { toast(t("local_import.err_no_weights", "Select a weights file."), "error"); return; }
          const res = await act("import_local_model", nameIn.value.trim(), chosenArch, w, configIn.value.trim() || null, policy);
          if (res?.catalog) {
            store.models = res.catalog;
            ui.sel = res.model_id || ui.sel;
            closeModal();
            rerender();
          }
        },
      }, t("local_import.btn_import", "Import Model")),
    ],
  });
}

function detail(m, s) {
  if (!m) return panel({ title: t("web.nav_models", "Models"), sub: "detail" }, h("div", { class: "empty" }, "—"));
  const current = s?.model?.id === m.id;
  const dl = s?.downloads;
  const downloading = m.download || (dl && dl.active === m.id);
  const storageText = m.managed_mb ? `${m.storage_location || "managed"} (${m.managed_mb} MB)` : (m.storage_location && m.storage_location !== "none" ? m.storage_location : "—");
  return panel(
    { title: t("web.nav_models", "Models"), sub: m.architecture, live: current },
    h("div", { class: "detail" },
      h("h2", {}, m.favorite ? starIcon(true) : null, h("span", {}, m.name)),
      h("div", {}, m.recommended.map((x) => h("span", { class: "tag" }, x.replace(/_/g, " ")))),
      row("ID", m.id),
      row("Arch", m.architecture),
      row(t("web.stems_label", "Stems"), m.stems.join(", ")),
      row("Size", m.size_mb ? `${m.size_mb} MB` : "—"),
      row(t("web.vram_label", "VRAM"), m.vram_gb ? `~${m.vram_gb} GB` : "—"),
      row(t("web.storage_label", "Storage"), storageText),
      m.author ? row("Author", m.author) : null,
      row("Status", m.installed ? t("web.status_installed", "Installed") : downloading ? t("web.status_downloading", "Downloading") : t("web.status_online", "Online"), m.installed ? "st-ok" : "st-warn"),
      m.description && m.description !== m.notes ? h("div", { class: "notes" }, m.description) : null,
      m.notes ? h("div", { class: "notes" }, m.notes) : null,
      verifyBox(m),
      h("div", { class: "actions" },
        primaryAction(m, current, downloading),
        store.verify?.model_id === m.id
          ? h("button", { type: "button", onclick: () => act("cancel_verify") }, t("model_dialog.btn_cancel_verify", "Cancel Verify"))
          : null,
        h("div", { class: "btnrow", style: { marginTop: "0" } },
          h("button", {
            class: "ghost", type: "button", style: { flex: "1" },
            onclick: () => toggleModelFavorite(m),
          }, m.favorite ? `☆ ${t("web.btn_unfavorite", "Unfavorite")}` : `★ ${t("web.btn_favorite", "Favorite")}`),
          h("button", {
            type: "button", class: "icon", title: t("web.btn_more", "More actions"), "aria-label": t("web.btn_more", "More actions"), "aria-haspopup": "menu",
            onclick: (e) => showMenuAt(e.currentTarget, modelMenuItems(m, current)),
          }, "⋯"),
        ),
      ),
    ),
  );
}

// ---------------------------------------------------------------- Add-ons

export async function loadAddons() {
  const res = await act("addons_list");
  if (res) store.addons = res;
  return res;
}

export function onAddonEvent(p) {
  if (!store.addons) return;
  if (p.kind === "progress") {
    store.addons.log = [...(store.addons.log || []), p.line].slice(-12);
    const box = document.querySelector("#page-models .addon-log");
    if (box) { box.textContent = store.addons.log.join("\n"); box.scrollTop = box.scrollHeight; }
    return;
  }
  if (p.kind === "done") {
    if (p.ok) toast(t("web.addon_installed", "Add-on installed: {id}", { id: p.addon_id }));
    else if (p.error) toast(p.error, "error");
  }
  void loadAddons().then(() => store.page === "models" && rerender());
}

function addonCard(a, data) {
  const stateText = {
    not_installed: t("web.addon_not_installed", "Not installed"),
    installing: t("web.addon_installing", "Installing…"),
    ready: t("web.addon_ready", "Ready"),
    error: t("web.addon_error", "Error"),
  }[a.state] || a.state;
  const stateCls = a.state === "ready" ? "st-ok" : a.state === "installing" ? "st-run" : a.state === "error" ? "st-err" : "dim";
  const busy = Boolean(data.installing);
  let action;
  if (a.state === "installing") {
    action = h("button", { type: "button", class: "danger", onclick: () => act("addons_cancel") }, t("web.btn_cancel", "Cancel"));
  } else if (a.state === "ready") {
    action = h("button", {
      type: "button", class: "danger",
      onclick: () => confirmActionModal(
        t("web.confirm_delete_title", "Confirm Deletion"),
        t("web.addon_uninstall_body", "Remove {name} and its environment ({path})?", { name: a.name, path: a.path }),
        t("web.btn_uninstall", "Uninstall"),
        true,
        async () => { const r = await act("addons_uninstall", a.id); if (r) { store.addons = r; rerender(); } },
      ),
    }, t("web.btn_uninstall", "Uninstall"));
  } else {
    action = h("button", {
      type: "button", class: "primary", disabled: busy,
      onclick: () => confirmActionModal(
        t("web.addon_install_title", "Install add-on"),
        t("web.addon_install_body", "Download and install {name} (~{size} MB, license {license}) into an isolated environment? Packages: {packages}", {
          name: a.name, size: a.size_mb, license: a.license, packages: a.packages.join(", "),
        }),
        t("web.btn_install", "Install"),
        false,
        async () => { const r = await act("addons_install", a.id); if (r) { store.addons = r; rerender(); } },
      ),
    }, t("web.btn_install", "Install"));
  }
  return h("div", { class: "addon-card" },
    h("header", {}, h("b", {}, a.name), h("span", { class: stateCls }, stateText), action),
    h("p", {}, a.description),
    h("div", { class: "addon-meta" },
      h("span", { class: a.copyleft ? "tag warn" : "tag" }, a.license),
      h("span", { class: "tag" }, `~${a.size_mb} MB`),
      h("span", { class: "tag" }, `Python ${a.python}`),
      ...a.operations.map((op) => h("span", { class: "tag" }, op)),
      a.needs_ffmpeg ? h("span", { class: data.ffmpeg ? "tag" : "tag warn" }, data.ffmpeg ? "FFmpeg ✓" : t("web.addon_needs_ffmpeg", "Needs FFmpeg in PATH")) : null,
    ),
    a.copyleft ? h("p", {}, t("web.addon_gpl_note", "GPL-3.0: installed separately and run out-of-process; it is not bundled with the app.")) : null,
    a.notes ? h("p", {}, a.notes) : null,
    a.error ? h("div", { class: "st-err" }, a.error) : null,
  );
}

function addonsPanel() {
  const data = store.addons;
  if (!data) {
    void loadAddons().then(() => store.page === "models" && rerender());
    return panel({ title: t("web.addons_title", "Add-ons") }, h("div", { class: "empty" }, "…"));
  }
  return panel({ title: t("web.addons_title", "Add-ons"), sub: t("web.addons_sub", "optional mastering engines") },
    !data.uv ? h("div", { class: "dim", style: { fontSize: "11px", marginBottom: "6px" } }, t("web.addons_no_uv", "uv not found: falls back to python -m venv + pip (slower).")) : null,
    data.addons.map((a) => addonCard(a, data)),
    (data.log || []).length || data.installing ? h("pre", { class: "addon-log" }, (data.log || []).join("\n")) : null,
  );
}

function tabSwitch() {
  const tab = store.modelsTab || "models";
  const btn = (id, label) => h("button", {
    type: "button", class: "sm", role: "tab", "aria-selected": String(tab === id),
    onclick: () => { store.modelsTab = id; rerender(); },
  }, label);
  return h("div", { class: "subtabs", role: "tablist" }, btn("models", t("web.nav_models", "Models")), btn("addons", t("web.addons_title", "Add-ons")));
}

export function renderModels(root, s) {
  if (store.modelsTab === "addons") {
    const left = panel({ title: "Filter" }, tabSwitch(),
      h("div", { class: "dim", style: { fontSize: "11px" } }, t("web.addons_hint", "Add-ons unlock extra LAB steps: Matchering, VST3 plugins and AudioSR. Each lives in its own environment and can be removed at any time.")));
    const addonsEl = addonsPanel();
    addonsEl.style.gridColumn = "2 / 4";
    mount(root, left, addonsEl);
    return;
  }
  const data = store.models;
  if (!data) {
    mount(root, panel({ title: t("web.nav_models", "Models") }, h("div", { class: "empty" }, "…")));
    void loadModels().then(() => store.page === "models" && rerender());
    return;
  }
  const all = data.models;
  const list = filtered(all);
  if (!ui.sel || !all.some((m) => m.id === ui.sel)) ui.sel = data.selected || all[0]?.id || null;
  const archs = [...new Set(all.map((m) => m.architecture))].sort();
  const stems = [...new Set(all.flatMap((m) => m.stems || []).filter(Boolean))].sort((a, b) => a.localeCompare(b));

  const search = h("input", { type: "search", placeholder: t("web.models_search", "Search models"), value: ui.query, "aria-label": t("web.models_search", "Search models") });
  search.addEventListener("input", () => {
    ui.query = search.value;
    const pos = search.selectionStart;
    rerender();
    const again = document.querySelector("#page-models input[type=search]");
    again?.focus();
    again?.setSelectionRange(pos, pos);
  });

  const filters = panel({ title: "Filter", sub: t("web.models_count_fmt", "{shown} of {total} models", { shown: list.length, total: all.length }) },
    tabSwitch(),
    h("div", { class: "filters" },
      search,
      h("select", { "aria-label": t("web.models_all_arch", "All architectures"), onchange: (e) => { ui.arch = e.target.value; rerender(); } },
        h("option", { value: "" }, t("web.models_all_arch", "All architectures")),
        archs.map((a) => h("option", { value: a, selected: a === ui.arch }, a))),
      h("select", { "aria-label": t("web.models_all_stems", "All stems"), onchange: (e) => { ui.stem = e.target.value; rerender(); } },
        h("option", { value: "" }, t("web.models_all_stems", "All stems")),
        stems.map((st) => h("option", { value: st, selected: st === ui.stem }, st))),
      toggle(ui.installedOnly, (v) => { ui.installedOnly = v; rerender(); }, t("web.models_installed_only", "Installed only")),
      toggle(ui.favoritesOnly, (v) => { ui.favoritesOnly = v; rerender(); }, t("web.models_favorites", "Favorites")),
    ),
  );

  const prevPb = root.querySelector(".models-catalog .pb");
  const prevScroll = prevPb ? prevPb.scrollTop : ui.scrollTop;

  const head = (label, key, cls = "") => h("th", {
    class: `${cls}${ui.sort === key ? " sorted" : ""}`.trim(),
    onclick: () => {
      if (ui.sort === key) ui.sortDir *= -1;
      else {
        ui.sort = key;
        ui.sortDir = defaultSortDir(key);
      }
      rerender();
    },
  }, label, ui.sort === key ? (ui.sortDir > 0 ? " ▴" : " ▾") : "");
  const table = h("table", { class: "models" },
    h("colgroup", {}, h("col", { style: { width: "32px" } }), h("col", {}), h("col", { style: { width: "21%" } }), h("col", { style: { width: "12%" } }), h("col", { style: { width: "11%" } }), h("col", { style: { width: "18%" } })),
    h("thead", {}, h("tr", {},
      head("★", "fav", "col-fav"),
      head("Name", "name"),
      head("Arch", "arch"),
      head(t("web.stems_label", "Stems"), "stems"),
      head("Size", "size"),
      head("Status", "status"),
    )),
    h("tbody", {},
      list.map((m) => h("tr", {
        class: `${m.id === ui.sel ? "sel" : ""} ${m.id === data.selected ? "cur" : ""}`,
        onclick: () => { ui.sel = m.id; rerender(); },
        ondblclick: async () => { ui.sel = m.id; if (await act("select_model", m.id)) { await loadModels(); rerender(); } },
      },
        h("td", { class: "col-fav" },
          h("button", {
            type: "button",
            class: "fav-btn",
            title: m.favorite ? t("web.btn_unfavorite", "Unfavorite") : t("web.btn_favorite", "Favorite"),
            "aria-label": m.favorite ? t("web.btn_unfavorite", "Unfavorite") : t("web.btn_favorite", "Favorite"),
            "aria-pressed": String(Boolean(m.favorite)),
            onclick: (e) => { e.stopPropagation(); void toggleModelFavorite(m); },
            ondblclick: (e) => { e.stopPropagation(); },
          }, starIcon(m.favorite)),
        ),
        h("td", { title: m.id }, m.name),
        h("td", {}, m.architecture),
        h("td", { title: m.stems.join(", ") }, String(m.stems.length)),
        h("td", {}, m.size_mb ? `${m.size_mb} MB` : "—"),
        h("td", { class: m.installed ? "st-ok" : m.download ? "st-run" : "dim" },
          m.installed ? t("web.status_installed", "Installed") : m.download ? t("web.status_downloading", "Downloading") : t("web.status_online", "Online")),
      )),
    ),
  );
  const catalogTools = [
    h("button", { type: "button", class: "sm ghost", onclick: () => openImportLocalModal(data, s) }, `+ ${t("web.btn_import_local", "Import local")}`),
    h("button", {
      type: "button", class: "sm ghost",
      onclick: async () => {
        const res = await act("cleanup_storage", "all");
        if (res?.catalog) {
          store.models = res.catalog;
          toast(`${t("web.btn_clean_storage", "Clean temp")}: ${res.freed_mb ?? 0} MB`);
          rerender();
        }
      },
    }, t("web.btn_clean_storage", "Clean temp")),
  ];
  const sub = data.cache_mb != null ? t("web.cache_total_fmt", "Cache: {mb} MB", { mb: data.cache_mb }) : "catalog";
  const catalog = panel({ title: t("web.nav_models", "Models"), sub, cls: "models-catalog", tools: catalogTools }, table);
  const catalogPb = catalog.querySelector(".pb");
  catalogPb.style.padding = "0";
  catalogPb.addEventListener("scroll", () => { ui.scrollTop = catalogPb.scrollTop; });

  mount(root, filters, catalog, detail(all.find((m) => m.id === ui.sel), s));
  catalogPb.scrollTop = prevScroll;
  ui.scrollTop = catalogPb.scrollTop;
}
