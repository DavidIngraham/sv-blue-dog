// Only the archive edition ships the historical widgets and their datasets.
if (document.querySelector('.language-design-explorer, .language-risk-explorer')) {
  await import('./design-explorers.js');
}

const illustrations = document.querySelectorAll('code.language-science-explorer');
if (illustrations.length) {
  const style = document.createElement('link');
  style.rel = 'stylesheet';
  style.href = new URL('./science.css', import.meta.url);
  document.head.append(style);
  const dataset = fetch(new URL('./science.json', import.meta.url)).then(response => {
    if (!response.ok) throw new Error('Missing SC-01 data');
    return response.json();
  });
  for (const code of illustrations) {
    const root = document.createElement('section');
    root.className = 'science';
    code.parentElement.replaceWith(root);
    try {
      const view = JSON.parse(code.textContent).view;
      const {renderScience} = await import('./science.js');
      renderScience(root, await dataset, view);
      root.dataset.explorer = 'ready';
    } catch (error) {
      root.textContent = 'The interactive study could not load. The article includes the study results.';
      root.dataset.explorer = 'failed';
      console.error(error);
    }
  }
}
