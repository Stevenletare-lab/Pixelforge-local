// PixelForge frontend - Video Studio (Phase 3).
// Long work (export) runs as a backend job; this page polls its status.

const $ = (id) => document.getElementById(id);
const state = { videoId: null, info: null, previewUrl: null, timer: null, jobId: null, poll: null, busy: false };
const PREVIEW_DEBOUNCE_MS = 400;

function setStatus(text, isError = false) {
  $("backendStatus").textContent = text;
  $("backendStatus").classList.toggle("error", isError);
}

async function readError(res) {
  try {
    const data = await res.json();
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg).join("; ");
  } catch (_) { /* not JSON */ }
  return `Permintaan gagal (${res.status})`;
}

function numOrNull(v) {
  const n = parseFloat(v);
  return Number.isFinite(n) && n >= 0 ? n : null;
}

function readSettings() {
  const fpsValue = $("fps").value;
  const start = numOrNull($("start").value) ?? 0;
  const end = numOrNull($("end").value);
  return {
    pixel_size: +$("pixelSize").value,
    width: parseInt($("outWidth").value, 10) || null,
    colors: +$("colors").value,
    palette: $("palette").value,
    dither: $("dither").value,
    fps: fpsValue ? +fpsValue : null,
    start,
    end: end && end > start ? end : null,
    keep_audio: $("keepAudio").checked,
    filename: $("exportName").value.trim() || null,
  };
}

function syncLabels() {
  $("pixelSizeOut").textContent = $("pixelSize").value;
  $("colorsOut").textContent = $("colors").value;
  $("colors").disabled = $("palette").value !== "auto";
}

function schedulePreview() {
  syncLabels();
  if (!state.videoId) return;
  clearTimeout(state.timer);
  state.timer = setTimeout(renderPreview, PREVIEW_DEBOUNCE_MS);
}

async function loadPalettes() {
  const res = await fetch("/api/image/palettes");
  const data = await res.json();
  $("palette").innerHTML = "";
  for (const p of data.palettes) {
    const opt = document.createElement("option");
    opt.value = p.key;
    opt.textContent = p.label;
    $("palette").appendChild(opt);
  }
}

async function uploadFile(file) {
  setStatus(`Mengunggah ${file.name}…`);
  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/api/video/upload", { method: "POST", body: form });
  if (!res.ok) {
    setStatus(await readError(res), true);
    return;
  }
  const data = await res.json();
  state.videoId = data.video_id;
  state.info = data;
  const mins = Math.floor(data.duration / 60);
  const secs = (data.duration % 60).toFixed(1).padStart(4, "0");
  $("fileInfo").textContent =
    `${file.name} • ${data.width}×${data.height} • ${data.fps.toFixed(2)} fps • ${mins}:${secs} • ` +
    (data.has_audio ? `audio: ${data.audio_codec}` : "tanpa audio");
  $("audioNote").textContent = data.has_audio
    ? "Audio asli akan disalin (dikonversi ke AAC)."
    : "Video ini tidak memiliki audio.";
  $("end").max = data.duration;
  $("time").max = Math.max(0, data.duration - 0.05).toFixed(2);
  $("dropzone").hidden = true;
  $("previewWrap").hidden = false;
  $("timeline").hidden = false;
  $("exportBtn").disabled = false;
  setStatus("Video dimuat");
  renderPreview();
}

async function renderPreview() {
  if (!state.videoId || state.busy) return;
  state.busy = true;
  $("timeOut").textContent = `${(+$("time").value).toFixed(2)} s`;
  try {
    const res = await fetch("/api/video/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ video_id: state.videoId, time: +$("time").value, settings: readSettings() }),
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
  }
}

async function startExport() {
  if (!state.videoId) return;
  $("exportBtn").disabled = true;
  $("cancelBtn").hidden = false;
  $("resultLink").replaceChildren();
  const res = await fetch("/api/video/export", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ video_id: state.videoId, settings: readSettings() }),
  });
  if (!res.ok) {
    setStatus(await readError(res), true);
    finishExportUi();
    return;
  }
  state.jobId = (await res.json()).job_id;
  setStatus("Mengekspor video…");
  state.poll = setInterval(pollJob, 800);
}

async function pollJob() {
  if (!state.jobId) return;
  const res = await fetch(`/api/jobs/${state.jobId}`);
  if (!res.ok) return stopPolling("Job tidak ditemukan.", true);
  const job = await res.json();
  $("progressFill").style.width = `${Math.round(job.progress * 100)}%`;
  if (job.status === "running" || job.status === "queued") {
    setStatus(`Mengekspor… ${Math.round(job.progress * 100)}%`);
    return;
  }
  stopPolling();
  if (job.status === "done") {
    const link = document.createElement("a");
    link.href = job.result.url;
    link.download = job.result.filename;
    link.textContent = `Unduh ${job.result.filename}`;
    $("resultLink").replaceChildren(link);
    setStatus(`Tersimpan di folder output: ${job.result.filename}`);
  } else if (job.status === "cancelled") {
    setStatus("Export dibatalkan. File sementara sudah dihapus.");
  } else {
    setStatus(job.message || "Export gagal.", true);
  }
}

function stopPolling(message, isError = false) {
  clearInterval(state.poll);
  state.poll = null;
  state.jobId = null;
  if (message) setStatus(message, isError);
  finishExportUi();
}

function finishExportUi() {
  $("exportBtn").disabled = !state.videoId;
  $("cancelBtn").hidden = true;
  $("progressFill").style.width = "0%";
}

async function cancelExport() {
  if (!state.jobId) return;
  await fetch(`/api/jobs/${state.jobId}/cancel`, { method: "POST" });
  setStatus("Membatalkan…");
}

// ---------- wiring ----------
const dropzone = $("dropzone");
const fileInput = $("fileInput");
const pickFile = (files) => files && files[0] && uploadFile(files[0]);

dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); } });
$("openFile").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => pickFile(fileInput.files));
dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("dragover"); });
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => { e.preventDefault(); dropzone.classList.remove("dragover"); pickFile(e.dataTransfer.files); });

for (const id of ["pixelSize", "outWidth", "colors", "palette", "dither", "fps", "start", "end", "keepAudio", "exportName", "time"]) {
  $(id).addEventListener("input", schedulePreview);
  $(id).addEventListener("change", schedulePreview);
}
$("exportBtn").addEventListener("click", startExport);
$("cancelBtn").addEventListener("click", cancelExport);

async function init() {
  syncLabels();
  try {
    const data = await (await fetch("/api/health")).json();
    setStatus(`Backend OK • v${data.version}`);
  } catch (_) {
    setStatus("Backend tidak terhubung", true);
  }
  try { await loadPalettes(); } catch (_) { setStatus("Gagal memuat daftar palet", true); }
}
init();
