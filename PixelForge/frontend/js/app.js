// PixelForge frontend - Image Studio (Phase 2).
// Talks only to the local API. Never sends filesystem paths.

const $ = (id) => document.getElementById(id);
const PREVIEW_DEBOUNCE_MS = 300;

const state = { imageId: null, info: null, previewUrl: null, timer: null, busy: false };


// ---------- helpers ----------
function setStatus(text, isError = false) {
  const el = $("backendStatus");
  el.textContent = text;
  el.classList.toggle("error", isError);
}

function numOrNull(value) {
  const n = parseInt(value, 10);
  return Number.isFinite(n) && n > 0 ? n : null;
}

async function readError(res) {
  try {
    const data = await res.json();
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg).join("; ");
  } catch (_) { /* not JSON */ }
  return `Permintaan gagal (${res.status})`;
}

// ---------- settings ----------
function readSettings() {
  const bgOn = $("bgEnable").checked;
  return {
    pixel_size: +$("pixelSize").value,
    width: numOrNull($("outWidth").value),
    height: numOrNull($("outHeight").value),
    colors: +$("colors").value,
    palette: $("palette").value,
    dither: $("dither").value,
    dither_intensity: +$("ditherIntensity").value / 100,
    brightness: +$("brightness").value / 100,
    contrast: +$("contrast").value / 100,
    saturation: +$("saturation").value / 100,
    rotate: +$("rotate").value,
    flip_h: $("flipH").checked,
    flip_v: $("flipV").checked,
    background: bgOn ? $("bgColor").value : null,
    export_format: $("exportFormat").value,
    filename: $("exportName").value.trim() || null,
  };
}

function syncLabels() {
  $("pixelSizeOut").textContent = $("pixelSize").value;
  $("colorsOut").textContent = $("colors").value;
  $("ditherOut").textContent = $("ditherIntensity").value;
  $("brightnessOut").textContent = $("brightness").value;
  $("contrastOut").textContent = $("contrast").value;
  $("saturationOut").textContent = $("saturation").value;
  // Intensity only affects Bayer; Floyd-Steinberg and None ignore it.
  $("ditherIntensity").disabled = $("dither").value !== "bayer";
  // Colors only matter for Auto palette.
  $("colors").disabled = $("palette").value !== "auto";
  $("bgColor").disabled = !$("bgEnable").checked;
}

function schedulePreview() {
  syncLabels();
  if (!state.imageId) return;
  clearTimeout(state.timer);
  state.timer = setTimeout(renderPreview, PREVIEW_DEBOUNCE_MS);
}

// ---------- API calls ----------
async function loadPalettes() {
  const res = await fetch("/api/image/palettes");
  const data = await res.json();
  const select = $("palette");
  select.innerHTML = "";
  for (const p of data.palettes) {
    const opt = document.createElement("option");
    opt.value = p.key;
    opt.textContent = p.label;
    select.appendChild(opt);
  }
}

async function uploadFile(file) {
  setStatus(`Mengunggah ${file.name}…`);
  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/api/image/upload", { method: "POST", body: form });
  if (!res.ok) {
    setStatus(await readError(res), true);
    return;
  }
  const data = await res.json();
  state.imageId = data.image_id;
  state.info = { name: file.name, ...data };
  $("fileInfo").textContent =
    `${file.name} • ${data.width}×${data.height} • ${(data.size_bytes / 1024).toFixed(0)} KB • ${data.format}`;
  $("dropzone").hidden = true;
  $("previewWrap").hidden = false;
  $("exportBtn").disabled = false;
  if (!$("exportName").value) $("exportName").placeholder = file.name.replace(/\.[^.]+$/, "");
  setStatus("Gambar dimuat");
  renderPreview();
}

async function renderPreview() {
  if (!state.imageId || state.busy) return;
  state.busy = true;
  $("progressFill").style.width = "50%";
  try {
    const res = await fetch("/api/image/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image_id: state.imageId, settings: readSettings() }),
    });
    if (!res.ok) throw new Error(await readError(res));
    const blob = await res.blob();
    if (state.previewUrl) URL.revokeObjectURL(state.previewUrl);
    state.previewUrl = URL.createObjectURL(blob);
    $("previewImg").src = state.previewUrl;
    const img = $("previewImg");
    img.classList.remove("snap");
    void img.offsetWidth; // restart the snap animation
    img.classList.add("snap");
    setStatus("Pratinjau diperbarui");
  } catch (err) {
    setStatus(err.message, true);
  } finally {
    state.busy = false;
    $("progressFill").style.width = "0%";
  }
}

async function exportImage() {
  if (!state.imageId) return;
  $("exportBtn").disabled = true;
  setStatus("Mengekspor…");
  $("progressFill").style.width = "50%";
  try {
    const res = await fetch("/api/image/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image_id: state.imageId, settings: readSettings() }),
    });
    if (!res.ok) throw new Error(await readError(res));
    const data = await res.json();
    const link = document.createElement("a");
    link.href = data.url;
    link.download = data.filename;
    link.textContent = `Unduh ${data.filename} (${data.width}×${data.height})`;
    $("resultLink").replaceChildren(link);
    setStatus(`Tersimpan di folder output: ${data.filename}`);
  } catch (err) {
    setStatus(err.message, true);
  } finally {
    $("exportBtn").disabled = false;
    $("progressFill").style.width = "0%";
  }
}

// ---------- zoom ----------
let zoom = 0; // 0 = fit to screen
function applyZoom() {
  const img = $("previewImg");
  if (zoom === 0) {
    img.classList.remove("zoomed");
    img.style.transform = "";
    $("zoomLevel").textContent = "Fit";
  } else {
    img.classList.add("zoomed");
    img.style.transform = `scale(${zoom})`;
    $("zoomLevel").textContent = `${Math.round(zoom * 100)}%`;
  }
}
function stepZoom(dir) {
  const levels = [0.5, 1, 2, 4, 8];
  if (zoom === 0) zoom = 1;
  const i = levels.indexOf(zoom);
  const next = Math.min(levels.length - 1, Math.max(0, (i < 0 ? 1 : i) + dir));
  zoom = levels[next];
  applyZoom();
}

// ---------- wiring ----------
const dropzone = $("dropzone");
const fileInput = $("fileInput");

function pickFile(files) {
  const file = files && files[0];
  if (file) uploadFile(file);
}

dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); } });
$("openFile").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => pickFile(fileInput.files));
dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("dragover"); });
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  pickFile(e.dataTransfer.files);
});

for (const id of ["pixelSize", "outWidth", "outHeight", "colors", "palette", "dither",
  "ditherIntensity", "brightness", "contrast", "saturation", "rotate", "flipH", "flipV",
  "bgEnable", "bgColor", "exportFormat"]) {
  $(id).addEventListener("input", schedulePreview);
  $(id).addEventListener("change", schedulePreview);
}
$("exportBtn").addEventListener("click", exportImage);
$("zoomIn").addEventListener("click", () => stepZoom(1));
$("zoomOut").addEventListener("click", () => stepZoom(-1));
$("fitScreen").addEventListener("click", () => { zoom = 0; applyZoom(); });

async function init() {
  syncLabels();
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    setStatus(`Backend OK • v${data.version}`);
  } catch (_) {
    setStatus("Backend tidak terhubung", true);
  }
  try {
    await loadPalettes();
  } catch (_) {
    setStatus("Gagal memuat daftar palet", true);
  }
}
init();
