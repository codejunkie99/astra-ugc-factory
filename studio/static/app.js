"use strict";
const $ = (id) => document.getElementById(id);
const h = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const paths = {
  plus: "M12 5v14M5 12h14",
  check: "m4 12 5 5L20 6",
  edit: "M4 20l5-1L21 7l-4-4L5 15z M14 6l4 4",
  sliders: "M3 6h4m4 0h10M3 18h10m4 0h4M7 4h4v4H7zM13 16h4v4h-4z",
  script: "M5 3h14v18H5z M9 8h6M9 12h6M9 16h3",
  brief: "M3 7h18v14H3z M8 7V3h8v4M3 13h18M11 12v2h2v-2",
  refs: "M4 5h5l2 2h9v13H4z M4 10h16",
  takes: "M3 6h13v12H3z M16 10l5-3v10l-5-3",
  exports: "M4 15v5h16v-5M12 3v12M7 10l5 5 5-5",
  arrow: "M4 12h16M14 6l6 6-6 6",
  expand: "M4 10V4h6M14 4h6v6M4 14v6h6m4 0h6v-6",
  x: "M5 5l14 14M19 5 5 19",
  play: "M6 4l14 8-14 8z",
  star: "M12 2v20M2 12h20M5 5l14 14M19 5 5 19",
};
const icon = (name) =>
  `<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${paths[name]}"/></svg>`;
document
  .querySelectorAll("[data-i]")
  .forEach((el) => (el.outerHTML = icon(el.dataset.i)));
const btn = (a, t, cl = "", id = "", i = "") =>
  `<button type="button" class="${cl}" data-act="${a}" data-id="${h(id)}">${i ? icon(i) : ""}${h(t)}</button>`;
const option = (v, t, val) =>
  `<option value="${h(v)}"${v === val ? " selected" : ""}>${h(t)}</option>`;
const select = (id, label, values, val) =>
  `<label>${h(label)}<select id="${id}">${values.map(([k, t]) => option(k, t, val)).join("")}</select></label>`;
const field = (id, label, val = "", max = 1500, lines = 0, ph = "") =>
  `<label>${h(label)}${lines ? `<textarea rows="${lines}" id="${id}" maxlength="${max}" placeholder="${h(ph)}">${h(val)}</textarea>` : `<input id="${id}" maxlength="${max}" value="${h(val)}" placeholder="${h(ph)}">`}</label>`;
const numeric = (id, label, val, min, max, step = 0.01) =>
  `<label>${h(label)}<input type="number" id="${id}" value="${val}" min="${min}" max="${max}" step="${step}" required></label>`;
const section = (n, t, right = "") =>
  `<div class="section"><div class="row">${n ? `<span class="index">${n}</span>` : ""}<h2>${h(t)}</h2></div>${right}</div>`;
const seconds = (x) => Number(x).toFixed(1) + "s";
const slots = ["A", "B", "C", "demo", "proof", "result", "1", "2"];
const names = {
  A: "Hook A",
  B: "Hook B",
  C: "Hook C",
  demo: "Demonstration",
  proof: "Proof",
  result: "Payoff",
  1: "Ending 1",
  2: "Ending 2",
};
const pages = {
  script: "Script",
  brief: "Brief",
  refs: "References",
  takes: "Takes",
  exports: "Exports",
};
let p,
  tab = "script",
  hook = "A",
  end = "1",
  openBeat = "",
  codex = false,
  job = "",
  cleanup = () => {},
  timer;
const url = (s) => "/api/" + p.id + s,
  cut = () => hook + end,
  seq = () => [hook, "demo", "proof", "result", end];
const media = (id, part = "original") => `/files/${p.id}/media/${id}/${part}`;
const file = (id, name) => `/files/${p.id}/exports/${id}/${name}`;
const current = () =>
  p.history.find((x) => x.variant === cut() && (p.active || []).includes(x.id));
const length = () =>
  seq().reduce((n, k) => n + Math.round(p.beats[k].seconds * 30), 0) / 30;
const thumb = (k) =>
  p.beats[k].asset
    ? `<img alt="" src="${media(p.beats[k].asset, "thumb")}">`
    : '<span class="placeholder">Aa</span>';
const modal = $("modal");
function toast(msg) {
  clearTimeout(timer);
  $("toast").hidden = false;
  $("toast").textContent = msg;
  timer = setTimeout(() => ($("toast").hidden = true), 4500);
}
function warn(e) {
  const m = e.message || String(e);
  if (modal.open && $("error")) {
    $("error").textContent = m;
    $("error").hidden = false;
  } else toast(m);
}
async function api(path, method = "GET", value, raw = false) {
  const heads = { "X-Astra-Studio": "1" };
  if (!raw) heads["Content-Type"] = "application/json";
  const r = await fetch(path, {
    method,
    headers: heads,
    body: raw ? value : JSON.stringify(value),
  });
  let data;
  try {
    data = await r.json();
  } catch {
    throw Error("No response from the local studio. Check the terminal.");
  }
  if (!r.ok) throw Error(data.error || "Could not complete that action.");
  return data;
}
function dialog(title, html, fn, submit = "Save changes") {
  cleanup();
  cleanup = () => {};
  $("inside").innerHTML =
    `<div class="row"><h2 id="dialogtitle">${h(title)}</h2><button data-act="close" type="button" class="quiet" aria-label="Close">${icon("x")}</button></div>
 <form id="dialogform"><div class="stack">${html}</div><p id="error" role="alert" class="warn" hidden></p>${fn ? `<div class="actions">${btn("close", "Cancel", "soft")}<button type="submit" class="black">${h(submit)}</button></div>` : ""}</form>`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
  $("dialogform").onsubmit = async (e) => {
    e.preventDefault();
    if (!fn) return;
    const button =
      e.submitter || $("dialogform").querySelector("[type=submit]");
    button.disabled = true;
    try {
      await fn();
    } catch (err) {
      warn(err);
    } finally {
      button.disabled = false;
    }
  };
}
modal.addEventListener("close", () => {
  cleanup();
  cleanup = () => {};
  $("inside").replaceChildren();
});
async function listing() {
  const info = await api("/api/projects");
  codex = info.codex;
  $("projects").innerHTML = info.projects
    .map((a) => option(a.id, a.title, p?.id))
    .join("");
  return info.projects;
}
async function load(key, page = "script") {
  p = await api("/api/" + key);
  tab = page;
  hook = "A";
  end = "1";
  openBeat = "";
  localStorage.setItem("astra.ugc", key);
  $("projects").value = key;
  $("desk").hidden = false;
  paint();
}
async function commit(d, page = tab) {
  const updated = await api(url(""), "PUT", d);
  p = updated;
  tab = page;
  openBeat = "";
  modal.close();
  await listing();
  paint();
  toast("Changes saved on this device.");
}
function paint() {
  $("title").textContent = p.title;
  $("eyebrow").textContent =
    `${p.id === "studio" ? "Sample campaign" : "Campaign"}  /  ${seconds(length())}  /  9:16`;
  $("saved").textContent = "Saved locally";
  $("tabs").innerHTML = Object.entries(pages)
    .map(
      ([k, t]) =>
        `<button data-act="tab" data-id="${k}" ${k === tab ? 'aria-current="page"' : ""}>${icon(k)}${t}${k === "exports" && p.history.length ? " · " + p.history.length : ""}</button>`,
    )
    .join("");
  $("panel").innerHTML = {
    script: scriptPanel,
    brief: briefPanel,
    refs: refsPanel,
    takes: takesPanel,
    exports: exportsPanel,
  }[tab]();
  monitor();
}
function pickCard(k, isHook) {
  const b = p.beats[k],
    chosen = isHook ? k === hook : k === end;
  return `<article class="opening ${chosen ? "active" : ""}"><button class="select" data-act="pick" data-id="${k}" aria-pressed="${chosen}">
 ${isHook ? `<span class="still">${thumb(k)}</span>` : ""}<span class="letter">${k}</span>${chosen && isHook ? `<span class="tickmark">${icon("check")}</span>` : ""}
 <span class="quote">${h(b.line || "Add a line")}</span></button>
 <div class="meta"><span class="time">${seconds(b.seconds)}</span>${btn("beat", "Edit", "quiet", k, "edit")}</div></article>`;
}
function scriptPanel() {
  const cue = `<div class="line">${btn("writer", "Draft with Astra", "small", "", "star")}</div>`;
  let clock = p.beats[hook].seconds;
  const rows = seq()
    .slice(1, -1)
    .map((k) => {
      const b = p.beats[k],
        t = clock;
      clock += b.seconds;
      return `<button data-act="beat" data-id="${k}"><span class="time">${seconds(t)}</span>
  ${b.asset ? thumb(k) : '<span class="thumb"></span>'}
  <span class="copy"><span class="mono">${names[k]}</span><b>${h(b.line || "Write the " + k)}</b></span>
  <span class="time">${seconds(b.seconds)}</span>${icon("edit")}</button>`;
    })
    .join("");
  return `${section("01", "Choose an opening", cue)}<div class="openings">${slots
    .slice(0, 3)
    .map((k) => pickCard(k, true))
    .join("")}</div>
 ${section("02", "Shared story", '<span class="help">Same in all six cuts</span>')}<div class="beats">${rows}</div>
 ${section("03", "Call to action", btn("shoot", "Shot list", "small", "", "script"))}<div class="ends">${["1", "2"].map((k) => pickCard(k, false)).join("")}</div>`;
}
function monitor() {
  const record = current(),
    k = openBeat || hook,
    b = p.beats[k],
    src = p.media[b.asset];
  const ready = record && !openBeat;
  $("viewlabel").textContent = ready
    ? "CUT " + cut() + "  /  " + seconds(record.duration)
    : "SHOT  /  " + names[k].toUpperCase();
  $("format").textContent = ready
    ? record.width + " × " + (record.width * 16) / 9
    : "ROUGH PREVIEW";
  $("watch").hidden = !record;
  $("render").innerHTML = icon("exports") + " Export " + cut() + " or batch";
  $("render").disabled = !!job;
  let stage = "";
  if (ready) {
    stage = `<video controls playsinline preload="none" poster="${file(record.id, "poster.jpg")}" src="${file(record.id, "ad.mp4")}"></video>`;
  } else {
    if (src?.kind === "video")
      stage = `<video controls playsinline preload="metadata" style="object-fit:${b.fit === "fit" ? "contain" : "cover"}" poster="${media(b.asset, "thumb")}" src="${media(b.asset)}#t=${b.start},${b.start + b.seconds}"></video>`;
    else if (src)
      stage = `<img alt="Current shot" style="object-fit:${b.fit === "fit" ? "contain" : "cover"}" src="${media(b.asset)}">`;
    else stage = '<div class="slate"></div>';
    if (!src || p.style !== "off")
      stage += `<div class="previewcap ${src ? p.style : "clean"}" style="top:${src ? { lower: 68, upper: 24, center: 48 }[p.position] : 44}%"><span>${h(b.line || names[k])}</span></div>`;
  }
  $("screen").innerHTML = stage;
  $("strip").innerHTML = seq()
    .map(
      (i, n) =>
        `<button title="Preview ${names[i]}" aria-label="Preview ${names[i]}" data-act="shot" data-id="${i}" class="${i === openBeat ? "here" : ""}" style="flex-grow:${p.beats[i].seconds}">${p.beats[i].asset ? thumb(i) : ""}<span>${n + 1}</span></button>`,
    )
    .join("");
}
const briefFields = {
  title: "Campaign name",
  product: "Product",
  audience: "Who is watching?",
  problem: "What gets in their way?",
  evidence: "What can you show or substantiate?",
  action: "What should a viewer do next?",
  look: "Presenter, setting and camera continuity",
  disclosure: "Disclosure on every shot",
};
function briefPanel() {
  return (
    section(
      "",
      "Creative brief",
      btn("shoot", "Shot list", "small", "", "script"),
    ) +
    `<div class="sheet grid">${Object.entries(briefFields)
      .map(([k, label]) =>
        field(
          "b-" + k,
          label,
          p[k],
          k === "title" ? 80 : k === "disclosure" ? 48 : 1500,
          ["title", "disclosure", "product", "audience"].includes(k) ? 0 : 3,
        ),
      )
      .join("")}
 <div class="line full">${btn("savebrief", "Save brief", "black")}${btn("writebrief", "Save & draft with Astra", "yellow", "", "star")}</div></div>`
  );
}
function refsPanel() {
  return (
    section(
      "",
      "Reference library",
      `<div class="line">${btn("addref", "Add note", "small")}${btn("upload", "Study media", "black small", "ref", "plus")}</div>`,
    ) +
    `<div class="stack"><p>Study an ad you can use for research. Only takes can be included in your export. Links are kept as notes.</p>${p.references
      .map((r, i) => {
        const a = p.media[r.asset];
        return `<article class="sheet stack ref"><div class="row"><h3>${h(r.label)}</h3>${btn("ref", "Edit note", "small", i)}</div>
 ${
   a
     ? `<img src="${media(a.id, "study")}" alt="Sampled reference">
 ${
   a.original === "video"
     ? `<div class="line">${btn("media", "Watch", "small", a.id, "play")}<span class="mono">${seconds(a.seconds)} · first ${seconds(a.sampled)} sampled</span></div>
 <p>Motion peaks · ${a.peaks.map((x) => x + "s").join(" · ") || "None detected"}</p><p>Quiet ranges · ${!a.audio ? "No audio" : a.quiet.map((q) => q.join("–") + "s").join(", ") || "None detected"}</p>`
     : ""
 }`
     : ""
 }
 <p>${h(r.note || "Add an observation about the first frame, spoken hook or payoff.")}</p></article>`;
      })
      .join(
        "",
      )}<span class="help">Light changes and camera moves can also cause peaks. Check the picture before assuming a cut.</span></div>`
  );
}
function takesPanel() {
  const list = Object.values(p.media)
    .filter((a) => a.kind !== "ref")
    .reverse();
  return (
    section(
      "",
      "Takes & sound",
      `<div class="line">${btn("camera", "Record", "small", "", "takes")}${btn("upload", "Import", "black small", "take", "plus")}</div>`,
    ) +
    `<div class="stack"><p>Import your own clips, stills, voice track or music. Assign them to beats or the mix. Up to 256 MB per file.</p><div class="bin">${list
      .map(
        (a) => `<article class="card">
 ${a.kind === "audio" ? `<audio controls preload="none" src="${media(a.id)}"></audio>` : `<button class="quiet" data-act="media" data-id="${a.id}"><img alt="Open take" src="${media(a.id, "thumb")}"></button>`}
 <b>${h(a.name)}</b><span class="mono">${a.kind.toUpperCase()} ${a.seconds ? seconds(a.seconds) : ""}</span>
 ${a.kind === "audio" ? btn("configure", "Mix", "small") : btn("assign", "Use in shot", "small", a.id)}</article>`,
      )
      .join("")}</div>
 ${!list.length ? '<div class="note">No footage yet. Write the lines first and export a type-only rehearsal, or record your first take.</div>' : ""}</div>`
  );
}
function exportsPanel() {
  return (
    section(
      "",
      "Exports",
      `<div class="line">${p.history.length > 1 ? btn("compare", "Compare cuts", "small") : ""}${btn("export", "Render variants", "black small", "", "exports")}</div>`,
    ) +
    `<div class="stack"><p>Each export keeps its own edit, captions and checks. Enter your observed counts to compare the first three seconds and clicks.</p>
 ${!p.history.length ? '<div class="note">No exports yet. Render a cut to see it here.</div>' : ""}
 ${p.history
   .map((a) => {
     const d = p.results[a.id];
     return `<article class="card stack"><div class="row"><h3>${a.variant} · ${h(a.hook || "Visual opening")}</h3>${btn("play", "Play", "small", a.id, "play")}</div>
  <img loading="lazy" alt="Five exported frames" src="${file(a.id, "frames.jpg")}"><div class="line"><span class="mono">${a.width}p · ${a.frames} frames · ${seconds(a.duration)} · v${a.rev}</span>
  <span class="pill">${a.cards ? a.cards + " type cards · " : ""}Checks passed</span></div>
  <div class="line"><a class="btn small black" href="${file(a.id, "ad.mp4")}?download=1">MP4</a>
  <a class="btn small" href="${file(a.id, "bundle.zip")}">Full ZIP</a><a href="${file(a.id, "captions.srt")}?download=1">SRT</a>
  <a href="${file(a.id, "report.json")}" target="_blank" rel="noopener">Checks</a>${btn("results", d ? "Update counts" : "Log results", "small", a.id)}</div>
  ${d ? `<div class="stats"><span><b>${d.views}</b> views</span><span><b>${((100 * d.held) / d.views).toFixed(1)}%</b> 3s hold</span><span><b>${((100 * d.clicks) / d.views).toFixed(1)}%</b> click rate</span></div>` : ""}
  </article>`;
   })
   .join("")}</div>`
  );
}
function editBeat(k, asset) {
  const b = p.beats[k];
  const choices = Object.values(p.media).filter((a) =>
    ["image", "video"].includes(a.kind),
  );
  const options = [
    ["", "Type card"],
    ...choices.map((a) => [
      a.id,
      a.name + (a.seconds ? " · " + seconds(a.seconds) : ""),
    ]),
  ];
  dialog(
    names[k],
    `${field("line", "Spoken line / caption", b.line, 120)}${field("shot", "What happens on camera?", b.shot, 600, 2)}
 ${select("asset", "Picture", options, asset || b.asset)}<div id="take"></div>
 <div class="grid">${numeric("start", "In point (s)", b.start, 0, 1800, 0.001)}${numeric("seconds", "Length (s)", b.seconds, 0.5, 20, 0.001)}
 ${select(
   "fit",
   "Framing",
   [
     ["fill", "Fill & crop"],
     ["fit", "Fit whole picture"],
   ],
   b.fit,
 )}
 <label class="tick"><input type="checkbox" id="mute" ${b.mute ? "checked" : ""}>Mute take</label></div><p class="help" id="readrate"></p>`,
    async () => {
      const copy = structuredClone(p);
      copy.beats[k] = {
        line: $("line").value,
        shot: $("shot").value,
        asset: $("asset").value,
        start: +$("start").value,
        seconds: +$("seconds").value,
        fit: $("fit").value,
        mute: $("mute").checked,
      };
      if ("ABC".includes(k)) hook = k;
      if (["1", "2"].includes(k)) end = k;
      await commit(copy, "script");
      openBeat = k;
      monitor();
    },
    "Save shot",
  );
  function rate() {
    const words = $("line").value.trim().split(/\s+/).filter(Boolean).length;
    const wps = words / Math.max(0.5, +$("seconds").value);
    $("readrate").textContent =
      `${words} words · ${wps.toFixed(1)} words/s${wps > 3 ? " · Try a shorter line or a longer take." : ""}`;
  }
  function showTake(reset) {
    const a = p.media[$("asset").value];
    if (reset) {
      $("start").value = 0;
      if (a?.seconds) $("seconds").value = Math.min(+b.seconds, a.seconds);
    }
    $("take").innerHTML = a
      ? `<img src="${media(a.id, "study")}" alt="Take contact sheet">${a.quiet.length ? `<p class="help">Quiet · ${a.quiet.map((q) => q.join("–") + "s").join(", ")}</p>${btn("trim", "Trim quiet edges", "small")}` : ""}`
      : "<p>Render this line as a graphic card until you have a take.</p>";
    rate();
  }
  $("asset").onchange = () => showTake(true);
  $("line").oninput = rate;
  $("seconds").oninput = rate;
  showTake(!!asset);
}
function config() {
  const opts = [
    ["", "None"],
    ...Object.values(p.media)
      .filter((a) => a.kind === "audio")
      .map((a) => [a.id, a.name]),
  ];
  dialog(
    "Mix & captions",
    `<div class="grid">${select(
      "style",
      "Caption style",
      [
        ["paper", "White labels"],
        ["ink", "Black labels"],
        ["sun", "Yellow labels"],
        ["clean", "White outline"],
        ["off", "SRT only"],
      ],
      p.style,
    )}
 ${select(
   "position",
   "Placement",
   [
     ["upper", "Upper"],
     ["center", "Middle"],
     ["lower", "Lower"],
   ],
   p.position,
 )}</div>
 ${field("disclosure", "Disclosure on every shot", p.disclosure, 48)}
 ${select("voice", "Voice-over · replaces camera audio", opts, p.voice)}<p class="help">Match the edit to within 0.35s. The current cut is ${seconds(length())}.</p>
 ${select("music", "Music · loops under the cut", opts, p.music)}
 ${numeric("bed", "Music gain before loudness adjustment (%)", p.bed, 0, 100, 1)}<p class="help">Add voice recordings and music from Takes. Captions follow the timing of each shot.</p>`,
    async () => {
      const d = structuredClone(p);
      for (const k of ["style", "position", "voice", "music", "disclosure"])
        d[k] = $(k).value;
      d.bed = +$("bed").value;
      await commit(d);
    },
  );
}
async function upload(blob, name, role) {
  const q = new URLSearchParams({ name, role });
  const id = p.id;
  $("saved").textContent = "Studying media…";
  try {
    const { project, asset } = await api(
      url("/upload?" + q),
      "POST",
      blob,
      true,
    );
    if (p.id !== id) return;
    p = project;
    tab = role === "ref" ? "refs" : "takes";
    openBeat = "";
    modal.close();
    paint();
    toast("Added " + asset.name);
  } finally {
    $("saved").textContent = "Saved locally";
  }
}
function importFiles(role) {
  const picker = document.createElement("input");
  picker.type = "file";
  picker.multiple = true;
  picker.accept =
    "video/*,image/jpeg,image/png,image/webp" +
    (role === "ref" ? "" : ",audio/*");
  picker.onchange = async () => {
    const key = p.id;
    for (const f of picker.files) {
      if (p.id !== key) break;
      try {
        await upload(f, f.name, role);
      } catch (e) {
        warn(e);
        break;
      }
    }
  };
  picker.click();
}
function camera() {
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder)
    throw Error(
      "Use a browser with camera recording on localhost, or import a clip.",
    );
  let stream,
    recorder,
    parts = [],
    live = true;
  dialog(
    "Record a take",
    `<p>Allow the camera and microphone for a new take. Recording begins only when you press Start recording.</p>
 ${select(
   "tele",
   "Prompt",
   slots.map((k) => [k, names[k]]),
   hook,
 )}<h3 id="cue"></h3>
 <video id="camera" autoplay muted playsinline class="rec"></video><div class="line">${btn("permission", "Enable camera", "black")}<span id="elapsed" class="mono"></span></div>`,
  );
  const video = $("camera"),
    action = modal.querySelector("[data-act=permission]");
  let interval, recording, src;
  $("tele").onchange = () =>
    ($("cue").textContent = p.beats[$("tele").value].line);
  $("tele").onchange();
  cleanup = () => {
    live = false;
    clearInterval(interval);
    if (recorder?.state === "recording") recorder.stop();
    stream?.getTracks().forEach((t) => t.stop());
    if (src) URL.revokeObjectURL(src);
  };
  action.removeAttribute("data-act");
  action.onclick = async () => {
    try {
      action.disabled = true;
      stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 720 },
          height: { ideal: 1280 },
          facingMode: "user",
        },
        audio: true,
      });
      if (!live) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      video.srcObject = stream;
      video.muted = true;
      await video.play();
      action.disabled = false;
      action.textContent = "Start recording";
      action.onclick = () => {
        try {
          recorder = new MediaRecorder(stream);
          recorder.ondataavailable = (e) => {
            if (e.data.size) parts.push(e.data);
          };
          recorder.onstop = () => {
            clearInterval(interval);
            stream.getTracks().forEach((t) => t.stop());
            if (!live) return;
            recording = new Blob(parts, { type: recorder.mimeType });
            video.srcObject = null;
            src = URL.createObjectURL(recording);
            video.src = src;
            video.muted = false;
            video.autoplay = false;
            video.controls = true;
            video.className = "";
            action.textContent = "Save to takes";
            action.onclick = async () => {
              action.disabled = true;
              try {
                await upload(
                  recording,
                  "Camera " +
                    Date.now() +
                    (recorder.mimeType.includes("mp4") ? ".mp4" : ".webm"),
                  "take",
                );
              } catch (e) {
                warn(e);
                action.disabled = false;
              }
            };
          };
          recorder.start();
          action.textContent = "Stop recording";
          action.onclick = () => {
            if (recorder.state === "recording") recorder.stop();
          };
          let t = 0;
          interval = setInterval(() => {
            if (!live) return;
            $("elapsed").textContent = ++t + "s";
            if (t >= 100) action.click();
          }, 1000);
        } catch (e) {
          warn(e);
        }
      };
    } catch (e) {
      if (live) {
        warn(e);
        action.disabled = false;
      }
    }
  };
}
function writer() {
  dialog(
    "Draft with GPT-6.3 Astra",
    `<p>Send the saved brief, timing and reference notes to your signed-in Codex CLI. This uses your account allowance. Review the returned script before applying it.</p>
 <label class="tick"><input type="checkbox" id="frames">Include up to three reference contact sheets</label>
 <div class="line"><button id="ask" type="button" class="yellow" data-act="ask" ${codex ? "" : "disabled"}>${icon("star")}Generate script</button>${btn("copy", "Copy brief")}</div>
 ${codex ? "" : '<p class="note">Codex CLI was not found. Copy the brief into a GPT-6.3 Astra session and paste its JSON response here.</p>'}
 ${field("paste", "Or paste a script JSON response", "", 24000, 4)}${btn("paste", "Review pasted draft")}`,
  );
}
function proposal(data) {
  if (
    !slots.every(
      (k) =>
        typeof data?.[k]?.line === "string" &&
        typeof data[k]?.shot === "string",
    )
  )
    throw Error("The draft needs a line and shot for every beat.");
  const d = structuredClone(p);
  for (const k of slots)
    Object.assign(d.beats[k], { line: data[k].line, shot: data[k].shot });
  dialog(
    "Review the draft",
    `<p>Check every claim against your evidence. Applying changes the lines and directions. Timing and media stay in place.</p><div class="sheet stack">${slots.map((k) => `<div><span class="mono">${names[k]}</span><h3>${h(data[k].line)}</h3><p>${h(data[k].shot)}</p></div>`).join("")}</div>`,
    () => commit(d, "script"),
    "Apply eight beats",
  );
}
async function poll(id, key) {
  job = id;
  sessionStorage.setItem("ugc.job", JSON.stringify({ id, key }));
  $("render").disabled = true;
  $("progress").hidden = false;
  try {
    let state;
    do {
      state = await api("/api/jobs/" + id);
      $("progress").textContent = state.status;
      if (!state.done) await new Promise((r) => setTimeout(r, 1000));
    } while (!state.done);
    if (p.id === key) {
      p = await api(url(""));
      tab = "exports";
      openBeat = "";
      paint();
    }
    if (state.error) throw Error(state.error);
    toast(
      state.files.length +
        " export" +
        (state.files.length === 1 ? "" : "s") +
        " ready.",
    );
  } catch (e) {
    warn(e);
  } finally {
    job = "";
    sessionStorage.removeItem("ugc.job");
    $("progress").hidden = true;
    $("render").disabled = false;
  }
}
function renderDialog() {
  if (job) throw Error("Let the current render finish first.");
  let chosen = cut();
  dialog(
    "Export cuts",
    `${select(
      "count",
      "Versions",
      [
        [chosen, "Just " + chosen],
        ["open", "All openings with ending " + end],
        ["all", "All six combinations"],
      ],
      chosen,
    )}
 ${select(
   "size",
   "Resolution",
   [
     ["720", "720 × 1280"],
     ["1080", "1080 × 1920"],
   ],
   "720",
 )}
 <p>Each cut includes an H.264 MP4, SRT captions, five proof frames, an edit list and a verification report. Beats without footage become type cards.</p>
 <p class="note">Review claims and confirm you have permission to use all takes and sound. Exports stay on this machine.</p>`,
    async () => {
      const variants = {
        open: ["A", "B", "C"].map((x) => x + end),
        all: ["A1", "B1", "C1", "A2", "B2", "C2"],
      }[$("count").value] || [chosen];
      const { id } = await api(url("/render"), "POST", {
        variants,
        width: +$("size").value,
        rev: p.rev,
      });
      modal.close();
      poll(id, p.id);
    },
    "Render locally",
  );
}
async function handle(a, id, el) {
  switch (a) {
    case "close":
      modal.close();
      break;
    case "tab":
      tab = id;
      paint();
      break;
    case "new":
      dialog(
        "New campaign",
        field("name", "Name", "", 80, 0, "e.g. Morning routine"),
        async () => {
          const d = await api("/api/projects", "POST", {
            title: $("name").value,
          });
          modal.close();
          await listing();
          await load(d.id, "brief");
        },
        "Create campaign",
      );
      break;
    case "pick":
      if ("ABC".includes(id)) hook = id;
      else end = id;
      openBeat = "";
      paint();
      if (!p.beats[id].line && !p.beats[id].asset) editBeat(id);
      break;
    case "beat":
      editBeat(id);
      break;
    case "shot":
      openBeat = openBeat === id ? "" : id;
      monitor();
      break;
    case "watch":
      if (current()) handle("play", current().id);
      break;
    case "play":
      dialog(
        "Rendered cut",
        `<video playsinline controls autoplay src="${file(id, "ad.mp4")}"></video><a class="btn black" href="${file(id, "ad.mp4")}?download=1">Download MP4</a>`,
      );
      break;
    case "media": {
      const m = p.media[id];
      dialog(
        m.name,
        (m.original || m.kind) === "image"
          ? `<img alt="${h(m.name)}" src="${media(id)}">`
          : `<video playsinline controls src="${media(id)}"></video>`,
      );
      break;
    }
    case "trim": {
      const m = p.media[$("asset").value];
      let begin = 0,
        finish = m.seconds;
      for (const [s, e] of m.quiet) {
        if (s <= 0.04) begin = Math.max(0, e - 0.1);
        if (e >= m.seconds - 0.04) finish = Math.min(m.seconds, s + 0.1);
      }
      if (finish - begin < 0.5)
        throw Error("That trim would remove the whole take.");
      if (!begin && finish === m.seconds)
        throw Error(
          "No quiet edges detected. Try setting the in point manually.",
        );
      $("start").value = begin.toFixed(3);
      $("seconds").value = Math.min(20, finish - begin).toFixed(3);
      $("seconds").oninput();
      break;
    }
    case "configure":
      config();
      break;
    case "savebrief":
    case "writebrief": {
      const d = structuredClone(p);
      Object.keys(briefFields).forEach((k) => (d[k] = $("b-" + k).value));
      await commit(d);
      if (a === "writebrief") writer();
      break;
    }
    case "writer":
      writer();
      break;
    case "copy": {
      const data = await api(url("/brief"));
      try {
        await navigator.clipboard.writeText(data.prompt);
        el.textContent = "Brief copied";
      } catch {
        $("paste").value = data.prompt;
        $("paste").select();
      }
      break;
    }
    case "ask": {
      const send = $("frames").checked;
      el.disabled = true;
      el.textContent = "Writing…";
      try {
        const response = await api(url("/astra"), "POST", {
          confirm: "gpt-6.3-astra",
          frames: send,
        });
        if (modal.open && el.isConnected) proposal(response);
      } finally {
        el.disabled = false;
        el.textContent = "Generate script";
      }
      break;
    }
    case "paste":
      proposal(JSON.parse($("paste").value));
      break;
    case "shoot": {
      const data = await api(url("/brief"));
      dialog(
        "Shot list",
        `${field("shots", "Camera directions and prompts", data.shoot, 50000, 14)}${btn("copyshots", "Copy shot list", "black")}`,
      );
      break;
    }
    case "copyshots":
      $("shots").select();
      await navigator.clipboard.writeText($("shots").value);
      el.textContent = "Copied";
      break;
    case "addref":
    case "ref": {
      const r =
        a === "ref" ? p.references[+id] : { asset: "", label: "", note: "" };
      dialog(
        "Reference note",
        field("label", "Source or link", r.label, 300) +
          field("note", "What to study or change", r.note, 1600, 5),
        async () => {
          const d = structuredClone(p),
            item = { ...r, label: $("label").value, note: $("note").value };
          if (!item.label.trim()) throw Error("Name the reference first.");
          if (a === "ref") d.references[+id] = item;
          else d.references.push(item);
          await commit(d);
        },
      );
      break;
    }
    case "upload":
      importFiles(id);
      break;
    case "camera":
      camera();
      break;
    case "assign":
      dialog(
        "Use in shot",
        select(
          "slot",
          "Replace the picture in",
          slots.map((k) => [k, names[k] + " · " + p.beats[k].line]),
          hook,
        ),
        () => editBeat($("slot").value, id),
        "Adjust shot",
      );
      break;
    case "export":
      renderDialog();
      break;
    case "compare": {
      const cuts = p.history.map((a) => [
        a.id,
        a.variant +
          " · " +
          a.width +
          "p · " +
          a.id.slice(0, 5) +
          " · " +
          a.hook,
      ]);
      dialog(
        "Compare two cuts",
        select("first", "First cut", cuts, cuts[0][0]) +
          select("second", "Second cut", cuts, cuts[1][0]) +
          "<p>Compare the shot list and decode sample frames in both exports.</p>",
        async () => {
          const x = $("first").value,
            y = $("second").value;
          const report = await api(url("/compare/" + x + "/" + y));
          const note = report.same_middle
            ? "Same middle shots and timing"
            : "Middle shots differ";
          const panels = [x, y]
            .map(
              (code, i) =>
                `<div class="stack"><video muted playsinline controls preload="none" poster="${file(code, "poster.jpg")}" src="${file(code, "ad.mp4")}"></video><div class="swatches">${report.palettes[i].map((col) => `<span title="${col}" style="background:${col}"></span>`).join("")}</div></div>`,
            )
            .join("");
          dialog(
            note,
            `<div class="pair">${panels}</div><div class="line">${btn("together", "Play together", "black", "", "play")}${btn("compare", "Choose again", "small")}</div>
   <p>Audio settings ${report.audio_settings_match ? "match" : "differ"}. Caption settings ${report.caption_settings_match ? "match" : "differ"}.</p>
   <div class="stack">${report.beats.map((m) => `<div class="row"><b>${names[m.key]}</b><span>${m.same ? "Same edit" : "Changed"}</span><span class="mono">${m.mean === null ? "Timing differs" : "Δ " + m.mean.toFixed(2) + " / 255"}</span></div>`).join("")}</div>
   <p class="help">Δ measures average brightness difference on small frames at 5 fps. Different timing can prevent alignment. A low value cannot establish identical content.</p>`,
          );
        },
        "Compare",
      );
      break;
    }
    case "together": {
      const vids = [...modal.querySelectorAll("video")];
      if (vids.some((v) => !v.paused)) {
        vids.forEach((v) => v.pause());
        el.textContent = "Play together";
      } else {
        vids.forEach((v) => {
          v.currentTime = 0;
          v.onended = () => (el.textContent = "Replay together");
        });
        await Promise.all(vids.map((v) => v.play()));
        el.textContent = "Pause both";
      }
      break;
    }
    case "results": {
      const d = p.results[id] || {};
      dialog(
        "Observed results",
        numeric("views", "Video starts", d.views || 0, 1, 1e10, 1) +
          numeric(
            "held",
            "Viewers still watching at 3 seconds",
            d.held || 0,
            0,
            1e10,
            1,
          ) +
          numeric("clicks", "Viewers who clicked", d.clicks || 0, 0, 1e10, 1) +
          "<p>Use the same audience, window and definition of a view across versions.</p>",
        async () => {
          p = await api(url("/metrics/" + id), "POST", {
            views: +$("views").value,
            held: +$("held").value,
            clicks: +$("clicks").value,
          });
          modal.close();
          paint();
        },
        "Save counts",
      );
      break;
    }
  }
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-act]");
  if (!b) return;
  handle(b.dataset.act, b.dataset.id, b).catch(warn);
});
$("projects").onchange = (e) => load(e.target.value).catch(warn);
(async () => {
  const items = await listing(),
    recent = localStorage.getItem("astra.ugc");
  if (!items.length)
    throw Error("No starter project. Check the sample directory.");
  await load(items.some((x) => x.id === recent) ? recent : items[0].id);
  const prior = sessionStorage.getItem("ugc.job");
  if (prior) {
    const j = JSON.parse(prior);
    poll(j.id, j.key);
  }
})().catch(warn);
