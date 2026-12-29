/* The build embeds the catalogue so navigation and search share one release. */
(() => {
  'use strict';
  const data = JSON.parse(document.getElementById('wiki-releases').textContent);
  const { versions = [], current, revision, preview, root } = data;
  const latest = versions[0];
  const picker = document.getElementById('wiki-version');
  const badge = document.getElementById('wiki-preview');
  const base = new URL(root || './', location.href);
  const archived = Boolean(current && current !== latest);
  const urlFor = version => {
    const url = new URL(version + '/', base);
    url.hash = location.hash;
    return url.href;
  };
  for (const version of versions) picker.add(new Option(version, version));
  if (current) {
    picker.hidden = false;
    picker.value = current;
    picker.disabled = versions.length === 1;
    picker.addEventListener('change', () => {
      if (versions.includes(picker.value)) location.assign(urlFor(picker.value));
    });
    window.addEventListener('pageshow', () => { picker.value = current; });
  }
  window.wikiRelease = {
    current,
    namespace: ['cambold-wiki', base.pathname, current || 'local', revision || 'draft',
                preview ? 'preview' : 'release'].join(':'),
    update(text) {
      picker.setAttribute('aria-label', text('文档版本', 'Documentation version'));
      for (const option of picker.options) {
        option.text = option.value + (option.value === latest ? text(' · 最新版', ' · Latest') : '');
      }
      badge.hidden = !preview;
      if (preview) badge.textContent = text('本地预览', 'Preview');
    },
    notice(text) {
      if (!archived) return;
      const section = document.querySelector('.markdown-section');
      if (!section) return;
      section.querySelector('.wiki-archive')?.remove();
      const note = document.createElement('aside');
      note.className = 'wiki-archive';
      const link = document.createElement('a');
      link.href = urlFor(latest);
      link.textContent = text('查看最新版 ', 'View latest version ') + latest;
      note.append(text('你正在阅读 ' + current + ' 版文档。', 'You’re reading the ' + current + ' documentation. '), link);
      section.prepend(note);
    }
  };
})();
