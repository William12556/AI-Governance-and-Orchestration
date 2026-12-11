/*
  Busy state of actions and the pointer guard of redraws (design-7d400678
  §8.0, §10.1; change-94f50b11).

  FR-01 runBusy(button, fn): a button whose action is under way ignores
  further clicks; at once it is disabled, aria-busy and its label ends with
  '…'; when fn settles the label and state return, unless a redraw replaced
  the button.
  FR-02 interacting() is true while a pointer button is pressed inside the
  document or any runBusy action is under way; afterInteraction(fn) runs fn
  once when interacting() becomes false (repeated calls with the same fn
  before that run it once). It runs after the click that follows the
  pointer release, so a redraw never replaces a button between its
  pointerdown and its click.
  No external library; no inline script or style.
  Copyright (c) 2026 William Watson. MIT License.
*/

const SUFFIX = '…';

let pressed = false;  // a pointer button is down inside the document
let actions = 0;      // runBusy actions under way
let timer = 0;
const queue = new Set();  // functions waiting for the end of the interaction

/* change-94f50b11 (FR-02): true while a pointer is pressed or an action runs */
export function interacting() {
  return pressed || actions > 0;
}

function flush() {
  timer = 0;
  if (interacting()) return;
  const due = [...queue];
  queue.clear();
  for (const fn of due) {
    try { fn(); } catch (err) { console.error(err); }
  }
}

/* A flush in a later task: after the click event that follows a pointerup. */
function schedule() {
  if (!timer && queue.size) timer = setTimeout(flush, 0);
}

/* change-94f50b11 (FR-02): run fn once the interaction ends (now, in a later task, when there is none) */
export function afterInteraction(fn) {
  queue.add(fn);
  if (!interacting()) schedule();
}

/* change-94f50b11 (FR-01): one action per button at a time, shown at once */
export async function runBusy(button, fn) {
  if (button.dataset.busy) return undefined;
  const label = button.textContent;
  const wasDisabled = button.disabled;
  button.dataset.busy = '1';
  button.disabled = true;
  button.setAttribute('aria-busy', 'true');
  button.textContent = label + SUFFIX;
  actions += 1;
  try {
    return await fn();
  } finally {
    actions -= 1;
    if (button.isConnected) {
      delete button.dataset.busy;
      button.disabled = wasDisabled;
      button.removeAttribute('aria-busy');
      button.textContent = label;
    }
    schedule();
  }
}

/* change-94f50b11 (FR-02): pointer tracking over the whole document */
function release() {
  pressed = false;
  schedule();
}

document.addEventListener('pointerdown', () => { pressed = true; }, true);
document.addEventListener('pointerup', release, true);
document.addEventListener('pointercancel', release, true);
window.addEventListener('blur', release);  // a release outside the window is not seen
