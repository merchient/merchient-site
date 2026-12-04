// Paste K4 (4 Dec 2026): black out names in the browser. Everything happens on this page: the file is read from the
// visitor's own disk (File.arrayBuffer, createImageBitmap), drawn on canvases, the boxes are painted into the pixels,
// and the copy is saved through a link to an in-memory file (a blob: address, which is not a network request). The
// page's Content-Security-Policy has connect-src 'none', so the browser refuses any fetch, upload or socket from it.

const fileInput = document.getElementById('bo-file');
const pagesBox = document.getElementById('bo-pages');
const statusLine = document.getElementById('bo-status');
const undoButton = document.getElementById('bo-undo');
const clearButton = document.getElementById('bo-clear');
const saveButton = document.getElementById('bo-save');

const MIN_BOX = 4; // canvas pixels; a smaller drag is taken as a click, not a box
let doc = null; // { kind: 'image' | 'pdf', stem, pages: [{ canvas, base, boxes, wPt, hPt }] }
let history = []; // [page index, ...] in the order the boxes were drawn, for Undo

function say(text) {
  statusLine.textContent = text;
}

function refreshButtons() {
  const boxes = doc ? doc.pages.reduce((n, p) => n + p.boxes.length, 0) : 0;
  undoButton.disabled = boxes === 0;
  clearButton.disabled = boxes === 0;
  saveButton.disabled = !doc;
}

function paint(page, extra) {
  const ctx = page.canvas.getContext('2d');
  ctx.drawImage(page.base, 0, 0);
  ctx.fillStyle = '#000000';
  for (const [x, y, w, h] of page.boxes) ctx.fillRect(x, y, w, h);
  if (extra) ctx.fillRect(...extra);
}

function toCanvas(canvas, event) {
  const r = canvas.getBoundingClientRect();
  const x = ((event.clientX - r.left) * canvas.width) / r.width;
  const y = ((event.clientY - r.top) * canvas.height) / r.height;
  return [Math.max(0, Math.min(canvas.width, x)), Math.max(0, Math.min(canvas.height, y))];
}

function box(a, b) {
  const x = Math.floor(Math.min(a[0], b[0]));
  const y = Math.floor(Math.min(a[1], b[1]));
  return [x, y, Math.ceil(Math.max(a[0], b[0])) - x, Math.ceil(Math.max(a[1], b[1])) - y];
}

function addPage(base, wPt, hPt, index, count) {
  const figure = document.createElement('figure');
  figure.className = 'bo-page';
  const canvas = document.createElement('canvas');
  canvas.width = base.width;
  canvas.height = base.height;
  canvas.className = 'bo-canvas';
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', `Page ${index + 1} of ${count}. Drag across it to draw a black box.`);
  const caption = document.createElement('figcaption');
  caption.textContent = count > 1 ? `Page ${index + 1} of ${count}` : 'Your file';
  figure.append(canvas, caption);
  pagesBox.append(figure);
  const page = { canvas, base, boxes: [], wPt, hPt };
  let start = null;
  canvas.addEventListener('pointerdown', (event) => {
    if (event.button !== 0) return;
    start = toCanvas(canvas, event);
    canvas.setPointerCapture(event.pointerId);
    event.preventDefault();
  });
  canvas.addEventListener('pointermove', (event) => {
    if (start) paint(page, box(start, toCanvas(canvas, event)));
  });
  const finish = (event) => {
    if (!start) return;
    const b = box(start, toCanvas(canvas, event));
    start = null;
    if (b[2] >= MIN_BOX && b[3] >= MIN_BOX) {
      page.boxes.push(b);
      history.push(doc.pages.indexOf(page));
    }
    paint(page);
    refreshButtons();
    const n = doc.pages.reduce((m, p) => m + p.boxes.length, 0);
    say(`${n} black ${n === 1 ? 'box' : 'boxes'} drawn. Nothing has left your computer.`);
  };
  canvas.addEventListener('pointerup', finish);
  canvas.addEventListener('pointercancel', () => {
    start = null;
    paint(page);
  });
  paint(page);
  return page;
}

function reset() {
  pagesBox.replaceChildren();
  doc = null;
  history = [];
  refreshButtons();
}

async function openImage(file) {
  const bitmap = await createImageBitmap(file);
  const base = document.createElement('canvas');
  base.width = bitmap.width;
  base.height = bitmap.height;
  base.getContext('2d').drawImage(bitmap, 0, 0);
  bitmap.close();
  return [{ base, wPt: base.width, hPt: base.height }];
}

const OPENERS = { image: openImage };

function kindOf(file) {
  const name = file.name.toLowerCase();
  if (file.type === 'image/png' || file.type === 'image/jpeg' || /\.(png|jpe?g)$/.test(name)) return 'image';
  if (OPENERS.pdf && (file.type === 'application/pdf' || name.endsWith('.pdf'))) return 'pdf';
  return null;
}

fileInput.addEventListener('change', async () => {
  const file = fileInput.files && fileInput.files[0];
  reset();
  if (!file) return;
  const kind = kindOf(file);
  if (!kind) {
    say(`This page opens ${OPENERS.pdf ? 'a PDF, ' : ''}a PNG or a JPG. "${file.name}" is none of these.`);
    return;
  }
  say(`Opening "${file.name}" in your browser...`);
  try {
    const pages = await OPENERS[kind](file);
    doc = { kind, stem: file.name.replace(/\.[^.]*$/, '') || 'file', pages: [] };
    pages.forEach((p, i) => doc.pages.push(addPage(p.base, p.wPt, p.hPt, i, pages.length)));
    refreshButtons();
    say(`"${file.name}" is open${pages.length > 1 ? `: ${pages.length} pages` : ''}. Drag across a name or a number to black it out.`);
  } catch (error) {
    reset();
    say(error && error.name === 'PasswordException'
      ? 'This PDF has a password. Open it in your PDF reader, save a copy without the password, and open that copy here.'
      : `This file could not be opened here (${(error && error.message) || error}). Nothing was sent anywhere.`);
  }
});

undoButton.addEventListener('click', () => {
  const i = history.pop();
  if (i === undefined) return;
  doc.pages[i].boxes.pop();
  paint(doc.pages[i]);
  refreshButtons();
  say('The last box is removed.');
});

clearButton.addEventListener('click', () => {
  for (const p of doc.pages) {
    p.boxes = [];
    paint(p);
  }
  history = [];
  refreshButtons();
  say('All boxes are removed.');
});

function canvasBlob(canvas, type, quality) {
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('the browser could not encode the page'))), type, quality);
  });
}

function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

// Each saver gets the pages with their boxes painted in (paint() leaves each canvas exactly so) and returns a Blob.
const SAVERS = {
  image: async (pages) => canvasBlob(pages[0].canvas, 'image/png'),
};
const EXTENSION = { image: 'png', pdf: 'pdf' };

saveButton.addEventListener('click', async () => {
  if (!doc) return;
  saveButton.disabled = true;
  say('Saving a copy with the boxes painted in...');
  try {
    doc.pages.forEach((p) => paint(p));
    const blob = await SAVERS[doc.kind](doc.pages);
    download(blob, `${doc.stem}-blacked-out.${EXTENSION[doc.kind]}`);
    say(`Saved "${doc.stem}-blacked-out.${EXTENSION[doc.kind]}" to your computer. Open it and check every page before you send it.`);
  } catch (error) {
    say(`The copy could not be saved (${(error && error.message) || error}).`);
  } finally {
    refreshButtons();
  }
});

export { OPENERS, SAVERS, canvasBlob, say };
