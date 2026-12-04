// Paste K4 (4 Dec 2026): PDFs for the blackout tool. PDF.js (blackout/pdfjs/, pinned, see SOURCE.txt) draws each page
// on a canvas in this browser; blackout.js paints the boxes; this file writes the saved copy as a new PDF made only
// of the page pictures (JPEG), so the words under a box are gone from the file, not covered. The copy keeps no text,
// font, title, author or other detail of the original.
//
// The worker is started here, while the page loads, so opening a PDF later needs no request. PDF.js is given the
// file's bytes and no address for fonts, character maps, colour profiles or WebAssembly, so it fetches nothing.
import * as pdfjs from './pdfjs/pdf.min.mjs';
import { OPENERS, SAVERS, canvasBlob } from './blackout.js';

pdfjs.GlobalWorkerOptions.workerPort = new Worker(new URL('./pdfjs/pdf.worker.min.mjs', import.meta.url), { type: 'module' });

const SCALE = 2; // 144 dots per inch
const MAX_PIXELS = 16000000; // a smaller scale for very large pages
const JPEG_QUALITY = 0.92;

OPENERS.pdf = async (file) => {
  const data = new Uint8Array(await file.arrayBuffer());
  const pdf = await pdfjs.getDocument({
    data, useWasm: false, useSystemFonts: true, enableXfa: false, disableWorkerRendering: true, verbosity: 0,
  }).promise;
  const pages = [];
  for (let n = 1; n <= pdf.numPages; n += 1) {
    const page = await pdf.getPage(n);
    const unit = page.getViewport({ scale: 1 });
    const scale = Math.min(SCALE, Math.sqrt(MAX_PIXELS / (unit.width * unit.height)));
    const viewport = page.getViewport({ scale });
    const base = document.createElement('canvas');
    base.width = Math.ceil(viewport.width);
    base.height = Math.ceil(viewport.height);
    await page.render({ canvas: base, viewport }).promise;
    pages.push({ base, wPt: unit.width, hPt: unit.height });
    page.cleanup();
  }
  return pages;
};

const number = (x) => String(Math.round(x * 100) / 100);

// A PDF 1.4 file: a catalog, a page tree, and for each page a page object, its picture (DCTDecode, that is the JPEG
// bytes as the browser wrote them) and a content stream that draws the picture over the whole page.
SAVERS.pdf = async (pages) => {
  const text = new TextEncoder();
  const chunks = [];
  const offsets = [];
  let length = 0;
  const add = (part) => {
    const bytes = typeof part === 'string' ? text.encode(part) : part;
    chunks.push(bytes);
    length += bytes.length;
  };
  const object = (id, dictionary, stream) => {
    offsets[id] = length;
    add(`${id} 0 obj\n${dictionary}\n`);
    if (stream) {
      add('stream\n');
      add(stream);
      add('\nendstream\n');
    }
    add('endobj\n');
  };
  add('%PDF-1.4\n');
  add(new Uint8Array([0x25, 0xe2, 0xe3, 0xcf, 0xd3, 0x0a]));
  const count = pages.length;
  object(1, '<< /Type /Catalog /Pages 2 0 R >>');
  object(2, `<< /Type /Pages /Kids [${pages.map((_p, i) => `${3 + 3 * i} 0 R`).join(' ')}] /Count ${count} >>`);
  for (let i = 0; i < count; i += 1) {
    const p = pages[i];
    const jpeg = new Uint8Array(await (await canvasBlob(p.canvas, 'image/jpeg', JPEG_QUALITY)).arrayBuffer());
    const w = number(p.wPt);
    const h = number(p.hPt);
    const draw = text.encode(`q ${w} 0 0 ${h} 0 0 cm /Im0 Do Q`);
    object(3 + 3 * i, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${w} ${h}] /Resources << /XObject << /Im0 ${4 + 3 * i} 0 R >> >> /Contents ${5 + 3 * i} 0 R >>`);
    object(4 + 3 * i, `<< /Type /XObject /Subtype /Image /Width ${p.canvas.width} /Height ${p.canvas.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpeg.length} >>`, jpeg);
    object(5 + 3 * i, `<< /Length ${draw.length} >>`, draw);
  }
  const size = 3 + 3 * count;
  const start = length;
  let table = `xref\n0 ${size}\n0000000000 65535 f \n`;
  for (let id = 1; id < size; id += 1) table += `${String(offsets[id]).padStart(10, '0')} 00000 n \n`;
  add(`${table}trailer\n<< /Size ${size} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`);
  return new Blob(chunks, { type: 'application/pdf' });
};
