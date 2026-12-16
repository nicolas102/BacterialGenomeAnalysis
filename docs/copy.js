document.querySelectorAll('.snippet').forEach(block => {
  const button = block.querySelector('button');
  const code = block.querySelector('code');
  const status = block.querySelector('[role="status"]');
  if (!button || !code || !status) return;
  button.hidden = false;
  button.addEventListener('click', async () => {
    if (!code.textContent.trim()) {
      status.textContent = 'No code to copy yet.';
      return;
    }
    try {
      await navigator.clipboard.writeText(code.textContent);
      status.textContent = 'Copied';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent = 'Selected. Press Ctrl+C or Command+C.';
    }
  });
});
