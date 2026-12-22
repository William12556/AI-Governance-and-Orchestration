/*
  Settings screen (design-7d400678 §7.11, §7.13; requirements FR-13;
  change-3da86f31 FR-04). Copyright (c) 2026 William Watson. MIT License.
*/

export async function render(api) {
  const h1 = document.createElement('h1');
  h1.textContent = 'Settings';
  api.element.replaceChildren(h1);
}
