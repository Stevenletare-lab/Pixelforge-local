// PixelForge - Batch & Presets page.
// Every name from the user is rendered with textContent (never innerHTML).

const $ = (id) => document.getElementById(id);
const IMAGE_EXT = [".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"];
const VIDEO_EXT = [".mp4", ".mov", ".webm", ".mkv"];
const PIXEL_KEYS = ["pixel_size", "colors", "palette", "dither", "dither_intensity", "brightness",
  "contrast", "saturation", "rotate", "flip_h", "flip_v"];

const state = { files: [], presets: [], pollTimer: null, busy: false, appSettings: null, knownFinished: null };

// ---------- helpers ----------
function setStatus(text, isError = false) {
  $("backendStatus").textContent = text;
  $("backendStatus").classList.toggle("error", isError);
}
function setMsg(text) { $("settingsMsg").textContent = text; }

async function readError(res) {
  try {
    const data = await res.json();
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg).join("; ");
  } catch (_) { /* not JSON */ }
  return `Permintaan gagal (${res.status})`;
}

function extOf(name) {
  const i = name.lastIndexOf(".");
  return i >= 0 ? name.slice(i).toLowerCase() : "";
}

function kindOf(name) {
  const ext = extOf(name);
  if (IMAGE_EXT.includes(ext)) return "image";
  if (VIDEO_EXT.includes(ext)) return "video";
  return null;
}

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

// ---------- settings <-> controls ----------
function readPixelSettings() {
  return {
    pixel_size: +$("pixelSize").value,
    colors: +$("colors").value,
    palette: $("palette").value,
    custom_palette: null,
    dither: $("dither").value,
    dither_intensity: +$("ditherIntensity").value / 100,
    brightness: +$("brightness").value / 100,
    contrast: +$("contrast").value / 100,
    saturation: +$("saturation").value / 100,
    rotate: +$("rotate").value,
    flip_h: $("flipH").checked,
    flip_v: $("flipV").checked,
  };
}

function applyPixelSettings(s) {
  const set = (id, v) => { if (v !== undefined && v !== null) $(id).value = v; };
  set("pixelSize", s.pixel_size);
  set("colors", s.colors);
  set("palette", s.palette);
  set("dither", s.dither);
  set("ditherIntensity", Math.round((s.dither_intensity ?? 1) * 100));
  set("brightness", Math.round((s.brightness ?? 1) * 100));
  set("contrast", Math.round((s.contrast ?? 1) * 100));
  set("saturation", Math.round((s.saturation ?? 1) * 100));
  set("rotate", s.rotate ?? 0);
  $("flipH").checked = !!s.flip_h;
  $("flipV").checked = !!s.flip_v;
  syncLabels();
}

function syncLabels() {
  $("pixelSizeOut").textContent = $("pixelSize").value;
  $("colorsOut").textContent = $("colors").value;
  $("ditherOut").textContent = $("ditherIntensity").value;
  $("brightnessOut").textContent = $("brightness").value;
  $("contrastOut").textContent = $("contrast").value;
  $("saturationOut").textContent = $("saturation").value;
  $("colors").disabled = $("palette").value !== "auto";
  $("ditherIntensity").disabled = $("dither").value !== "bayer";
}

// ---------- presets ----------
async function loadPresets(selectId = null) {
  const res = await fetch("/api/presets");
  state.presets = (await res.json()).presets;
  const select = $("presetSelect");
  select.replaceChildren();
  for (const p of state.presets) {
    const opt = el("option", (p.builtin ? "★ " : "") + p.name);
    opt.value = p.id;
    select.appendChild(opt);
  }
  if (selectId) select.value = selectId;
  updatePresetButtons();
}

function selectedPreset() {
  return state.presets.find((p) => p.id === $("presetSelect").value) || null;
}

function updatePresetButtons() {
  const p = selectedPreset();
  const userPreset = !!p && !p.builtin;
  $("btnDelete").disabled = !userPreset;
  $("btnRename").disabled = !userPreset;
  $("btnExportPreset").disabled = !p;
}

async function applySelectedPreset() {
  const p = selectedPreset();
  if (!p) return;
  applyPixelSettings(p.settings);
  setMsg(`Preset "${p.name}" diterapkan.`);
  updatePresetButtons();
}

async function saveCurrentAsPreset() {
  const name = $("presetName").value.trim();
  if (!name) return setMsg("Isi nama preset dulu.");
  const res = await fetch("/api/presets", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, settings: readPixelSettings() }),
  });
  if (!res.ok) return setMsg(await readError(res));
  const created = await res.json();
  $("presetName").value = "";
  await loadPresets(created.id);
  setMsg(`Preset "${created.name}" disimpan.`);
}

async function renameSelectedPreset() {
  const p = selectedPreset();
  const name = $("presetName").value.trim();
  if (!p || p.builtin) return;
  if (!name) return setMsg("Isi nama baru di kolom 'Nama preset baru'.");
  const res = await fetch(`/api/presets/${p.id}`, {
    method: "PATCH", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  if (!res.ok) return setMsg(await readError(res));
  $("presetName").value = "";
  await loadPresets(p.id);
  setMsg("Nama preset diubah.");
}

async function deleteSelectedPreset() {
  const p = selectedPreset();
  if (!p || p.builtin) return;
  if (!confirm(`Hapus preset "${p.name}"?`)) return;
  const res = await fetch(`/api/presets/${p.id}`, { method: "DELETE" });
  if (!res.ok) return setMsg(await readError(res));
  await loadPresets();
  setMsg("Preset dihapus.");
}

function exportSelectedPreset() {
  const p = selectedPreset();
  if (p) window.location.href = `/api/presets/${p.id}/export`;
}

async function importPresetFile(file) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/api/presets/import", { method: "POST", body: form });
  if (!res.ok) return setMsg(await readError(res));
  const created = await res.json();
  await loadPresets(created.id);
  setMsg(`Preset "${created.name}" diimpor.`);
}

// ---------- files & batch ----------
function renderFileList() {
  const list = $("fileList");
  list.replaceChildren();
  for (const f of state.files) {
    const li = el("li");
    li.appendChild(el("span", f.name));
    li.appendChild(el("span", f.error ? f.error : f.status, f.error ? "status-failed" : ""));
    list.appendChild(li);
  }
  const ready = state.files.filter((f) => f.id).length;
  $("batchInfo").textContent = state.files.length
    ? `Batch: ${ready}/${state.files.length} file siap`
    : "Batch: pilih satu atau lebih file";
  $("btnStart").disabled = ready === 0 || state.busy;
}

async function addFiles(fileList) {
  const picked = Array.from(fileList || []);
  for (const file of picked) {
    const kind = kindOf(file.name);
    if (!kind) {
      state.files.push({ name: file.name, kind: null, status: "", error: "Format tidak didukung" });
      continue;
    }
    const entry = { name: file.name, kind, status: "mengunggah…", id: null, error: null };
    state.files.push(entry);
    renderFileList();
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(kind === "image" ? "/api/image/upload" : "/api/video/upload",
                            { method: "POST", body: form });
    if (!res.ok) {
      entry.error = await readError(res);
      entry.status = "";
    } else {
      const data = await res.json();
      entry.id = kind === "image" ? data.image_id : data.video_id;
      entry.status = "siap";
    }
    renderFileList();
  }
}

function imageSettingsFromUI() {
  return { ...readPixelSettings(), width: null, height: null, filename: null,
           background: null, export_format: $("exportFormat").value };
}

function videoSettingsFromUI() {
  const fpsValue = $("fps").value;
  return { ...readPixelSettings(), width: null, height: null, filename: null,
           fps: fpsValue ? +fpsValue : null, start: 0, end: null,
           keep_audio: $("keepAudio").checked };
}

async function startBatch() {
  const images = state.files.filter((f) => f.kind === "image" && f.id);
  const videos = state.files.filter((f) => f.kind === "video" && f.id);
  if (!images.length && !videos.length) return;
  state.busy = true;
  renderFileList();
  const errors = [];
  if (images.length) {
    const res = await fetch("/api/batch/images", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items: images.map((f) => ({ id: f.id, name: f.name })),
                             settings: imageSettingsFromUI() }),
    });
    if (!res.ok) errors.push(await readError(res));
  }
  if (videos.length) {
    const res = await fetch("/api/batch/videos", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items: videos.map((f) => ({ id: f.id, name: f.name })),
                             settings: videoSettingsFromUI() }),
    });
    if (!res.ok) errors.push(await readError(res));
  }
  state.busy = false;
  if (errors.length) {
    setStatus(errors.join(" | "), true);
  } else {
    // Only clear the list after the server accepted the batch, so nothing is sent twice.
    state.files = [];
    setStatus("Batch masuk antrean.");
  }
  renderFileList();
  refreshJobs();
}

async function cancelJob(id) {
  await fetch(`/api/jobs/${id}/cancel`, { method: "POST" });
  refreshJobs();
}

async function retryJob(id) {
  const res = await fetch(`/api/jobs/${id}/retry`, { method: "POST" });
  if (!res.ok) setStatus(await readError(res), true);
  refreshJobs();
}

function renderJobs(jobs) {
  const body = $("queueBody");
  body.replaceChildren();
  $("queueEmpty").hidden = jobs.length > 0;
  for (const job of jobs) {
    const tr = document.createElement("tr");
    tr.appendChild(el("td", job.name || "-"));
    tr.appendChild(el("td", job.kind === "video_export" ? "Video" : "Gambar"));
    tr.appendChild(el("td", job.status, `status-${job.status}`));
    tr.appendChild(el("td", `${Math.round(job.progress * 100)}%`));

    const actions = el("td");
    if (job.status === "queued" || job.status === "running") {
      const b = el("button", "Batal", "ghost small");
      b.addEventListener("click", () => cancelJob(job.job_id));
      actions.appendChild(b);
    }
    if (job.retryable) {
      const b = el("button", "Ulangi", "ghost small");
      b.addEventListener("click", () => retryJob(job.job_id));
      actions.appendChild(b);
    }
    if (job.status === "done" && job.result && job.result.url) {
      const a = el("a", "Unduh");
      a.href = job.result.url;
      a.download = job.result.filename;
      actions.appendChild(a);
    }
    if (job.message && job.status !== "done") {
      actions.appendChild(el("div", job.message, "msg"));
    }
    tr.appendChild(actions);
    body.appendChild(tr);
  }
}

async function refreshJobs() {
  try {
    const res = await fetch("/api/jobs?limit=100");
    if (!res.ok) return;
    const data = await res.json();
    renderJobs(data.jobs);
    const active = data.jobs.some((j) => j.status === "queued" || j.status === "running");
    if (active && !state.pollTimer) state.pollTimer = setInterval(refreshJobs, 1000);
    if (!active && state.pollTimer) { clearInterval(state.pollTimer); state.pollTimer = null; }
    // Refresh history whenever a job we have not seen as finished reaches a final state.
    // This also covers jobs that finished before the first poll.
    const finished = data.jobs
      .filter((j) => j.status === "done" || j.status === "failed" || j.status === "cancelled")
      .map((j) => j.job_id);
    if (state.knownFinished === null) {
      state.knownFinished = new Set(finished);
    } else {
      const fresh = finished.filter((id) => !state.knownFinished.has(id));
      if (fresh.length) {
        fresh.forEach((id) => state.knownFinished.add(id));
        refreshHistory();
      }
    }
  } catch (_) {
    setStatus("Tidak bisa memuat antrean", true);
  }
}

async function refreshHistory() {
  const res = await fetch("/api/history?limit=200");
  if (!res.ok) return;
  const entries = (await res.json()).entries;
  const body = $("historyBody");
  body.replaceChildren();
  $("historyEmpty").hidden = entries.length > 0;
  for (const e of entries) {
    const tr = document.createElement("tr");
    tr.appendChild(el("td", e.created.replace("T", " ")));
    tr.appendChild(el("td", e.filename || e.name || "-"));
    tr.appendChild(el("td", e.kind === "video_export" ? "Video" : "Gambar"));
    tr.appendChild(el("td", e.status, `status-${e.status}`));
    tr.appendChild(el("td", e.message || e.format || "", "msg"));
    body.appendChild(tr);
  }
}

async function clearHistory() {
  if (!confirm("Hapus semua riwayat? File hasil di folder output tidak ikut terhapus.")) return;
  await fetch("/api/history", { method: "DELETE" });
  refreshHistory();
}

async function clearTemp() {
  if (!confirm("Hapus salinan upload dan file sementara? Hasil di folder output aman.")) return;
  const res = await fetch("/api/maintenance/clear-temp", { method: "POST" });
  if (!res.ok) return setMsg(await readError(res));
  const data = await res.json();
  setMsg(`Dihapus ${data.removed_files} file (${(data.freed_bytes / 1048576).toFixed(1)} MB).`);
  state.files = [];
  renderFileList();
}

async function openOutput() {
  const res = await fetch("/api/system/open-output", { method: "POST" });
  if (!res.ok) setStatus(await readError(res), true);
}

async function loadSettings() {
  const data = await (await fetch("/api/settings")).json();
  state.appSettings = data;
  document.documentElement.dataset.theme = data.theme;
  $("theme").value = data.theme;
  return data;
}

async function saveTheme(theme) {
  document.documentElement.dataset.theme = theme;
  // Send the full settings object so the default preset is kept.
  state.appSettings = { ...state.appSettings, theme };
  await fetch("/api/settings", {
    method: "PUT", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(state.appSettings),
  });
}

async function loadPalettes() {
  const data = await (await fetch("/api/image/palettes")).json();
  const select = $("palette");
  select.replaceChildren();
  for (const p of data.palettes) {
    const opt = el("option", p.label);
    opt.value = p.key;
    select.appendChild(opt);
  }
}

// ---------- wiring ----------
const dropzone = $("dropzone");
dropzone.addEventListener("click", () => $("fileInput").click());
dropzone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("fileInput").click(); } });
$("fileInput").addEventListener("change", () => addFiles($("fileInput").files));
dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("dragover"); });
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => { e.preventDefault(); dropzone.classList.remove("dragover"); addFiles(e.dataTransfer.files); });

$("btnStart").addEventListener("click", startBatch);
$("btnOpenOutput").addEventListener("click", openOutput);
$("presetSelect").addEventListener("change", () => { updatePresetButtons(); applySelectedPreset(); });
$("btnApply").addEventListener("click", applySelectedPreset);
$("btnSave").addEventListener("click", saveCurrentAsPreset);
$("btnRename").addEventListener("click", renameSelectedPreset);
$("btnDelete").addEventListener("click", deleteSelectedPreset);
$("btnExportPreset").addEventListener("click", exportSelectedPreset);
$("btnImportPreset").addEventListener("click", () => $("presetFile").click());
$("presetFile").addEventListener("change", () => $("presetFile").files[0] && importPresetFile($("presetFile").files[0]));
$("btnClearHistory").addEventListener("click", clearHistory);
$("btnClearTemp").addEventListener("click", clearTemp);
$("theme").addEventListener("change", () => saveTheme($("theme").value));
$("navHistory").addEventListener("click", () => $("historySection").scrollIntoView({ behavior: "smooth" }));
$("navSettings").addEventListener("click", () => document.querySelector(".settings-panel").scrollIntoView({ behavior: "smooth" }));

for (const id of ["pixelSize", "colors", "palette", "dither", "ditherIntensity", "brightness",
  "contrast", "saturation", "rotate", "flipH", "flipV", "exportFormat", "fps", "keepAudio"]) {
  $(id).addEventListener("input", syncLabels);
  $(id).addEventListener("change", syncLabels);
}

async function init() {
  syncLabels();
  try {
    const health = await (await fetch("/api/health")).json();
    setStatus(`Backend OK • v${health.version}`);
  } catch (_) {
    setStatus("Backend tidak terhubung", true);
    return;
  }
  await loadPalettes();
  const settings = await loadSettings();
  await loadPresets(settings.default_preset);
  if (settings.default_preset) applySelectedPreset();
  renderFileList();
  refreshJobs();
  refreshHistory();
  // Links from other pages carry a hash (#presetPanel, #historySection, #settingsPanel).
  const target = location.hash && document.querySelector(location.hash);
  if (target) target.scrollIntoView({ behavior: "auto", block: "start" });
}
init();
