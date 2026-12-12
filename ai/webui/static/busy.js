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
  change-347c1afe (FR-03): the pressed state also ends on a pointermove or
  pointerover whose buttons value is 0, on a contextmenu event, on a
  visibilitychange to hidden, and PRESS_LIMIT after the pointerdown, so a
  release the document never sees does not defer redraws without end.
  No external library; no inline script or style.
  Copyright (c) 2026 William Watson. MIT License.
*/

const SUFFIX = '…';
const PRESS_LIMIT = 10000;  // change-347c1afe (FR-03): ms after a pointerdown at most

let pressed = false;  // a pointer button is down inside the document
let actions = 0;      // runBusy actions under way
let timer = 0;
let pressTimer = 0;   // change-347c1afe (FR-03): ends the pressed state after PRESS_LIMIT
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

/* change-94f50b11 (FR-02): pointer tracking over the whole document;
   change-347c1afe (FR-03): the limit timer is cleared on release */
function release() {
  clearTimeout(pressTimer);
  pressTimer = 0;
  pressed = false;
  schedule();
}

/* change-347c1afe (FR-03): a pointer event without a pressed button ends a press the document missed */
function releaseIfUp(event) {
  if (pressed && event.buttons === 0) release();
}

document.addEventListener('pointerdown', () => {
  pressed = true;
  clearTimeout(pressTimer);
  pressTimer = setTimeout(release, PRESS_LIMIT);  // change-347c1afe (FR-03)
}, true);
document.addEventListener('pointerup', release, true);
document.addEventListener('pointercancel', release, true);
window.addEventListener('blur', release);  // a release outside the window is not seen
// change-347c1afe (FR-03): further ends of a press whose release may not reach the document
document.addEventListener('pointermove', releaseIfUp, true);
document.addEventListener('pointerover', releaseIfUp, true);
document.addEventListener('contextmenu', release, true);
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') release(); });
