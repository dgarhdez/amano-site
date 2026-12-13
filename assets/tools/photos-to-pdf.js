// Photos to PDF, entirely in the browser. Each photo is drawn on a canvas,
// re-encoded as JPEG and made into one PDF page by pdf.js. The page's
// Content-Security-Policy blocks every connection: nothing here can upload
// what people pick.
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const strings = JSON.parse($("tool-strings").textContent);
  const files = [], previews = new Map();
  const list = $("tool-list"), make = $("tool-make"), status = $("tool-status");
  const result = $("tool-result"), save = $("tool-save"), share = $("tool-share");
  const MAX_SIDE = 2400, QUALITY = 0.85, MARGIN = 36;
  const SIZES = { letter: [612, 792], a4: [595.28, 841.89] };
  let pdfFile = null;

  const say = (text) => { status.textContent = text; };
  const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, key) => values[key]);

  function render() {
    list.textContent = "";
    files.forEach((file, index) => {
      const item = document.createElement("li");
      const img = document.createElement("img");
      if (!previews.has(file)) previews.set(file, URL.createObjectURL(file));
      img.src = previews.get(file);
      img.alt = file.name;
      img.width = 72;
      img.height = 72;
      const name = document.createElement("span");
      name.textContent = `${index + 1}. ${file.name}`;
      item.append(img, name);
      for (const [label, action, enabled] of [
        [strings.up, () => swap(index, index - 1), index > 0],
        [strings.down, () => swap(index, index + 1), index < files.length - 1],
        [strings.remove, () => {
          URL.revokeObjectURL(previews.get(file));
          previews.delete(file);
          files.splice(index, 1);
          changed();
        }, true],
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
    make.disabled = files.length === 0;
  }

  function swap(a, b) {
    [files[a], files[b]] = [files[b], files[a]];
    changed();
  }

  function changed() {
    pdfFile = null;
    result.hidden = true;
    say("");
    render();
  }

  $("tool-files").addEventListener("change", (event) => {
    files.push(...event.target.files);
    event.target.value = "";
    changed();
  });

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

  async function toJpeg(file) {
    const image = await decode(file);
    const width = image.width, height = image.height;
    if (!width || !height) throw new Error("empty image");
    const scale = Math.min(1, MAX_SIDE / Math.max(width, height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(width * scale));
    canvas.height = Math.max(1, Math.round(height * scale));
    const context = canvas.getContext("2d");
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    if (image.close) image.close();
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", QUALITY));
    if (!blob) throw new Error("no jpeg");
    return { jpeg: new Uint8Array(await blob.arrayBuffer()), w: canvas.width, h: canvas.height };
  }

  // One page per image. "photo" pages take the image's shape, with the
  // longer side as long as an A4 page; the others fit the image inside
  // the margins, turned to landscape for landscape photos.
  function layout(image, size) {
    if (size === "photo") {
      const k = 841.89 / Math.max(image.w, image.h);
      const pageW = image.w * k, pageH = image.h * k;
      return { ...image, pageW, pageH, drawW: pageW, drawH: pageH, x: 0, y: 0 };
    }
    let [pageW, pageH] = SIZES[size];
    if (image.w > image.h) [pageW, pageH] = [pageH, pageW];
    const k = Math.min((pageW - 2 * MARGIN) / image.w, (pageH - 2 * MARGIN) / image.h);
    const drawW = image.w * k, drawH = image.h * k;
    return { ...image, pageW, pageH, drawW, drawH, x: (pageW - drawW) / 2, y: (pageH - drawH) / 2 };
  }

  function size(bytes) {
    return bytes < 1e6 ? `${Math.max(1, Math.round(bytes / 1e3))} KB` : `${(bytes / 1e6).toFixed(1)} MB`;
  }

  make.addEventListener("click", async () => {
    if (!files.length) return say(strings.none);
    make.disabled = true;
    result.hidden = true;
    say(strings.making);
    const sizeChoice = document.querySelector('input[name="tool-size"]:checked').value;
    const pages = [];
    for (const file of files) {
      try {
        pages.push(layout(await toJpeg(file), sizeChoice));
      } catch {
        make.disabled = false;
        return say(fill(strings.unreadable, { name: file.name }));
      }
    }
    const blob = window.amanoPdf(pages);
    const name = ($("tool-name").value.trim().replace(/[\\/:*?"<>|]+/g, "-") || strings.fallback)
      .replace(/\.pdf$/i, "") + ".pdf";
    pdfFile = new File([blob], name, { type: "application/pdf" });
    if (save.href) URL.revokeObjectURL(save.href);
    save.href = URL.createObjectURL(pdfFile);
    save.download = name;
    share.hidden = !(navigator.canShare && navigator.canShare({ files: [pdfFile] }));
    result.hidden = false;
    make.disabled = false;
    say(fill(pages.length === 1 ? strings.made1 : strings.made, { pages: pages.length, size: size(blob.size) }));
  });

  share.addEventListener("click", async () => {
    if (!pdfFile) return;
    try { await navigator.share({ files: [pdfFile] }); } catch { /* the person closed the sheet */ }
  });

  render();
})();
