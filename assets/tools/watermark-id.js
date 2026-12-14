// Watermark a copy of an ID, entirely in the browser. The note is drawn the
// way Amano draws it (WatermarkDrawing.swift in the app): semibold, dark gray
// at 55%, turned 30 degrees and repeated in staggered rows across the whole
// picture, then flattened into a JPEG. The page's Content-Security-Policy
// blocks every connection: nothing here can upload what people pick.
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const strings = JSON.parse($("tool-strings").textContent);
  const files = [];
  const list = $("tool-list"), note = $("tool-note"), dated = $("tool-date"), preview = $("tool-preview");
  const makePdf = $("tool-make-pdf"), makeImage = $("tool-make-image"), status = $("tool-status");
  const result = $("tool-result"), save = $("tool-save"), share = $("tool-share");
  const MAX_SIDE = 2400, QUALITY = 0.85, FONT = '-apple-system, "Helvetica Neue", Arial, sans-serif';
  let output = null, previewTimer = 0;

  const say = (text) => { status.textContent = text; };
  const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, key) => values[key]);

  function mark() {
    const text = note.value.trim();
    if (!text || !dated.checked) return text;
    const today = new Intl.DateTimeFormat(document.documentElement.lang, { dateStyle: "long" }).format(new Date());
    return `${text} · ${fill(strings.sent, { date: today })}`;
  }

  function draw(context, width, height, text) {
    context.save();
    context.translate(width / 2, height / 2);
    context.rotate(-Math.PI / 6);
    const diagonal = Math.hypot(width, height);
    let size = Math.max(12, Math.min(width, height) * 0.065);
    context.font = `600 ${size}px ${FONT}`;
    size *= Math.min(1, (diagonal * 0.8) / Math.max(1, context.measureText(text).width));
    context.font = `600 ${size}px ${FONT}`;
    context.fillStyle = "rgba(85, 85, 85, 0.55)";
    context.textBaseline = "top";
    const textWidth = context.measureText(text).width;
    const across = textWidth + size * 1.8, down = size * 1.2 * 2.6, extent = diagonal / 2;
    let row = 0;
    for (let y = -extent - down; y <= extent + down; y += down) {
      const stagger = row % 2 ? across / 2 : 0;
      for (let x = -extent - across + stagger; x <= extent + across; x += across) context.fillText(text, x, y);
      row += 1;
    }
    context.restore();
  }

  async function decode(file) {
    if ("createImageBitmap" in window) {
      try { return await createImageBitmap(file); } catch { /* fall back to <img> */ }
    }
    const url = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      return img;
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  async function marked(file, maxSide, canvas = document.createElement("canvas")) {
    const image = await decode(file);
    if (!image.width || !image.height) throw new Error("empty image");
    const scale = Math.min(1, maxSide / Math.max(image.width, image.height));
    canvas.width = Math.max(1, Math.round(image.width * scale));
    canvas.height = Math.max(1, Math.round(image.height * scale));
    const context = canvas.getContext("2d");
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    if (image.close) image.close();
    const text = mark();
    if (text) draw(context, canvas.width, canvas.height, text);
    return canvas;
  }

  async function jpeg(canvas) {
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", QUALITY));
    if (!blob) throw new Error("no jpeg");
    return blob;
  }

  function showPreview() {
    clearTimeout(previewTimer);
    previewTimer = setTimeout(async () => {
      if (!files.length) { preview.hidden = true; return; }
      try {
        await marked(files[0], 900, preview);
        preview.hidden = false;
      } catch {
        preview.hidden = true;
        say(fill(strings.unreadable, { name: files[0].name }));
      }
    }, 120);
  }

  function render() {
    list.textContent = "";
    files.forEach((file, index) => {
      const item = document.createElement("li");
      const name = document.createElement("span");
      name.textContent = `${index + 1}. ${file.name}`;
      item.append(name);
      for (const [label, action, enabled] of [
        [strings.up, () => swap(index, index - 1), index > 0],
        [strings.down, () => swap(index, index + 1), index < files.length - 1],
        [strings.remove, () => { files.splice(index, 1); changed(); }, true],
      ]) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.disabled = !enabled;
        button.addEventListener("click", action);
        item.append(button);
      }
      list.append(item);
    });
    makePdf.disabled = files.length === 0;
    makeImage.hidden = files.length !== 1;
  }

  function swap(a, b) {
    [files[a], files[b]] = [files[b], files[a]];
    changed();
  }

  function changed() {
    output = null;
    result.hidden = true;
    say("");
    render();
    showPreview();
  }

  $("tool-files").addEventListener("change", (event) => {
    files.push(...event.target.files);
    event.target.value = "";
    changed();
  });
  note.addEventListener("input", changed);
  dated.addEventListener("change", changed);

  function offer(file) {
    output = file;
    if (save.href) URL.revokeObjectURL(save.href);
    save.href = URL.createObjectURL(file);
    save.download = file.name;
    share.hidden = !(navigator.canShare && navigator.canShare({ files: [file] }));
    result.hidden = false;
  }

  async function make(asPdf) {
    if (!files.length) return say(strings.none);
    if (!note.value.trim()) return say(strings.noNote);
    makePdf.disabled = makeImage.disabled = true;
    result.hidden = true;
    say(strings.making);
    try {
      if (asPdf) {
        const pages = [];
        for (const file of files) {
          let canvas;
          try { canvas = await marked(file, MAX_SIDE); } catch { return say(fill(strings.unreadable, { name: file.name })); }
          const bytes = new Uint8Array(await (await jpeg(canvas)).arrayBuffer());
          const k = 841.89 / Math.max(canvas.width, canvas.height);
          const pageW = canvas.width * k, pageH = canvas.height * k;
          pages.push({ jpeg: bytes, w: canvas.width, h: canvas.height, pageW, pageH, drawW: pageW, drawH: pageH, x: 0, y: 0 });
        }
        const blob = window.amanoPdf(pages);
        offer(new File([blob], `${strings.fallback}.pdf`, { type: "application/pdf" }));
        say(fill(pages.length === 1 ? strings.madePdf1 : strings.madePdf, { pages: pages.length }));
      } else {
        let canvas;
        try { canvas = await marked(files[0], MAX_SIDE); } catch { return say(fill(strings.unreadable, { name: files[0].name })); }
        offer(new File([await jpeg(canvas)], `${strings.fallback}.jpg`, { type: "image/jpeg" }));
        say(strings.madeImage);
      }
    } finally {
      makePdf.disabled = files.length === 0;
      makeImage.disabled = false;
    }
  }

  makePdf.addEventListener("click", () => make(true));
  makeImage.addEventListener("click", () => make(false));
  share.addEventListener("click", async () => {
    if (!output) return;
    try { await navigator.share({ files: [output] }); } catch { /* the person closed the sheet */ }
  });

  render();
})();
