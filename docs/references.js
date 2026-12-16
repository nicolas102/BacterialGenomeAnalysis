const search = document.querySelector('#filter');
const entries = [...document.querySelectorAll('#references li')];
const statusLine = document.querySelector('#references [role="status"]');
function filterReferences() {
  const query = search.value.trim().toLowerCase();
  let count = 0;
  for (const entry of entries) {
    entry.hidden = !entry.textContent.toLowerCase().includes(query);
    if (!entry.hidden) count++;
  }
  statusLine.textContent = count + ' of ' + entries.length + ' references';
}
search.hidden = search.labels[0].hidden = false;
search.addEventListener('input', filterReferences);
filterReferences();
