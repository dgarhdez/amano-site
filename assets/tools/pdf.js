// A minimal PDF writer shared by the tools: one JPEG per page, embedded as-is
// (DCTDecode), so no library is needed. Each page is
// { jpeg, w, h, pageW, pageH, drawW, drawH, x, y }: the JPEG and its size in
// pixels, the page size in points, and where the image is drawn.
window.amanoPdf = (pages) => {
  "use strict";
  const encoder = new TextEncoder();
  const chunks = [], offsets = [];
  let length = 0;
  const push = (data) => {
    const bytes = typeof data === "string" ? encoder.encode(data) : data;
    chunks.push(bytes);
    length += bytes.length;
  };
  const object = (number, write) => {
    offsets[number] = length;
    push(`${number} 0 obj\n`);
    write();
    push("\nendobj\n");
  };
  const n = (value) => (Math.round(value * 100) / 100).toString();
  push("%PDF-1.4\n");
  push(new Uint8Array([0x25, 0xe2, 0xe3, 0xcf, 0xd3, 0x0a]));
  object(1, () => push("<< /Type /Catalog /Pages 2 0 R >>"));
  const kids = pages.map((_, i) => `${3 + 3 * i} 0 R`).join(" ");
  object(2, () => push(`<< /Type /Pages /Kids [${kids}] /Count ${pages.length} >>`));
  pages.forEach((page, i) => {
    const content = `q ${n(page.drawW)} 0 0 ${n(page.drawH)} ${n(page.x)} ${n(page.y)} cm /Im${i} Do Q`;
    object(3 + 3 * i, () => push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${n(page.pageW)} ${n(page.pageH)}] ` +
      `/Resources << /XObject << /Im${i} ${5 + 3 * i} 0 R >> >> /Contents ${4 + 3 * i} 0 R >>`));
    object(4 + 3 * i, () => push(`<< /Length ${content.length} >>\nstream\n${content}\nendstream`));
    object(5 + 3 * i, () => {
      push(`<< /Type /XObject /Subtype /Image /Width ${page.w} /Height ${page.h} /ColorSpace /DeviceRGB ` +
        `/BitsPerComponent 8 /Filter /DCTDecode /Length ${page.jpeg.length} >>\nstream\n`);
      push(page.jpeg);
      push("\nendstream");
    });
  });
  const count = 3 + 3 * pages.length;
  const xref = length;
  push(`xref\n0 ${count}\n0000000000 65535 f \n`);
  for (let i = 1; i < count; i++) push(`${String(offsets[i]).padStart(10, "0")} 00000 n \n`);
  push(`trailer\n<< /Size ${count} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
  return new Blob(chunks, { type: "application/pdf" });
};
