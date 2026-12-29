/* Language navigation and local Docsify configuration. */
(() => {
  'use strict';
  const storageKey = 'cambold.wiki.language';
  const english = () => /^#\/en(?:\/|\?|$)/.test(location.hash);
  // An explicit deep link takes priority over the saved home-page preference.
  if (!location.hash) {
    try {
      if (localStorage.getItem(storageKey) === 'en') {
        history.replaceState(null, '', location.pathname + location.search + '#/en/');
      }
    } catch (_) {}
  }
  const text = (zh, en) => english() ? en : zh;
  const release = window.wikiRelease;
  const button = document.getElementById('wiki-language');
  function updateLanguage() {
    const en = english();
    release.update(text);
    document.documentElement.lang = en ? 'en' : 'zh-CN';
    document.querySelector('meta[name="description"]').content = text(
      'CamBold 用户与开发者文档：开箱上手、深度与建图定位、相机标定与报告、统一 C SDK、Debian 12 板端应用开发。',
      'CamBold user and developer documentation: getting started, depth, SLAM, calibration, C SDK and Debian 12 application development.');
    button.textContent = en ? '中文' : 'English';
    button.lang = en ? 'zh-CN' : 'en';
    button.setAttribute('aria-label', en ? '切换为中文' : 'Switch to English');
    button.title = button.getAttribute('aria-label');
    try { localStorage.setItem(storageKey, en ? 'en' : 'zh'); } catch (_) {}
  }
  button.addEventListener('click', () => {
    const parts = location.hash.slice(1).split('?');
    let path = (parts[0] || '/').replace(/^\/en(?=\/|$)/, '') || '/';
    if (!path.startsWith('/')) path = '/' + path;
    // Public API anchors are identical in both translations; prose anchors differ.
    const query = new URLSearchParams(parts[1] || '');
    const id = query.get('id');
    const suffix = id && /^cb_\w+$/.test(id) ? '?id=' + encodeURIComponent(id) : '';
    location.hash = (english() ? path : '/en' + path) + suffix;
  });
  updateLanguage();
  document.getElementById('app').textContent = text('正在加载 CamBold 文档……', 'Loading CamBold documentation…');
  window.$docsify = {
    name: 'CamBold', nameLink: {'/en/': '#/en/', '/': '#/'},
    homepage: 'README.md', loadSidebar: true, loadNavbar: true,
    alias: {
      '/(?:.*/)?en/_sidebar\\.md': '/en/_sidebar.md',
      '/(?:.*/)?en/_navbar\\.md': '/en/_navbar.md',
      '/(?!en/).*_sidebar\\.md': '/_sidebar.md',
      '/(?!en/).*_navbar\\.md': '/_navbar.md'
    },
    relativePath: true, subMaxLevel: 3, auto2top: true,
    noCompileLinks: ['(?:\.\./)?assets/.*'],
    routerMode: 'hash', notFoundPage: {'.*/en/': 'en/404.md', '/': '404.md'},
    skipLink: {'/en/': 'Skip to main content', '/': '跳转到正文'},
    search: {
      paths: 'auto', pathNamespaces: ['/en'],
      placeholder: {'/en/': 'Search features, operations or APIs', '/': '搜索功能、操作或接口'},
      noData: {'/en/': 'No results found', '/': '未找到相关内容'},
      depth: 3, namespace: release.namespace
    },
    plugins: [(hook) => {
      hook.beforeEach(content => {
        updateLanguage();
        return content;
      });
      hook.afterEach(html => html + '<footer class="doc-footer">CamBold · ' +
        text('用户与开发者文档', 'User and Developer Documentation') + '<span>' + (release.current || '') + '</span></footer>');
      hook.doneEach(() => {
        updateLanguage();
        release.notice(text);
        document.querySelectorAll('.markdown-section pre').forEach(pre => {
          if (pre.querySelector('.copy-code')) return;
          const copy = document.createElement('button');
          copy.className = 'copy-code'; copy.type = 'button';
          copy.textContent = text('复制', 'Copy');
          copy.addEventListener('click', async () => {
            const code = pre.querySelector('code');
            try {
              await navigator.clipboard.writeText(code ? code.textContent : pre.textContent);
              copy.textContent = text('已复制', 'Copied');
            } catch (_) { copy.textContent = text('请选择代码复制', 'Select code to copy'); }
            setTimeout(() => { copy.textContent = text('复制', 'Copy'); }, 1800);
          });
          pre.appendChild(copy);
        });
        document.querySelectorAll('.markdown-section img').forEach(img => { img.loading = 'lazy'; });
        document.title = (document.querySelector('.markdown-section h1')?.textContent ||
          text('用户与开发者文档', 'User and Developer Documentation')) + ' · CamBold' +
          (release.current ? ' ' + release.current : '');
      });
    }]
  };
})();
