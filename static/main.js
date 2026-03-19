// ── Status ────────────────────────────────────────────
async function loadStatus() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    const dot  = document.getElementById('statusDot');
    const text = document.getElementById('statusText');
    const docs = document.getElementById('docsSection');
    const list = document.getElementById('docList');

    if (data.db_exists) {
      dot.className  = 'status-dot ready';
      text.textContent = 'Database ready';
      if (data.documents.length > 0) {
        docs.style.display = 'flex';
        list.innerHTML = data.documents
          .map(d => `<li>📄 ${d}</li>`)
          .join('');
      }
    } else {
      dot.className  = 'status-dot missing';
      text.textContent = 'No database found';
    }
  } catch (e) {
    console.error('Status error:', e);
  }
}

loadStatus();

// ── Rebuild ───────────────────────────────────────────
async function rebuildDatabase() {
  const btn = document.getElementById('rebuildBtn');
  const log = document.getElementById('rebuildLog');
  const icon = document.getElementById('rebuildIcon');

  btn.disabled    = true;
  icon.textContent = '⏳';
  log.style.display = 'block';
  log.textContent   = '';

  const es = new EventSource('/api/rebuild');

  es.onmessage = (e) => {
    const data = JSON.parse(e.data);
    if (data.log) {
      log.textContent += data.log + '\n';
      log.scrollTop = log.scrollHeight;
    }
    if (data.status === 'done') {
      es.close();
      btn.disabled     = false;
      icon.textContent = '✅';
      log.textContent += '\n✅ Done! Database rebuilt.';
      loadStatus();
      setTimeout(() => { icon.textContent = '🔄'; }, 3000);
    }
    if (data.status === 'error') {
      es.close();
      btn.disabled     = false;
      icon.textContent = '❌';
      log.textContent += '\n❌ Build failed.';
      setTimeout(() => { icon.textContent = '🔄'; }, 3000);
    }
  };

  es.onerror = () => {
    es.close();
    btn.disabled     = false;
    icon.textContent = '🔄';
  };
}

// ── Chat helpers ──────────────────────────────────────
function hideWelcome() {
  const w = document.getElementById('welcome');
  if (w) w.remove();
}

function addMessage(role, content, sources = []) {
  hideWelcome();
  const msgs = document.getElementById('messages');

  const isUser = role === 'user';
  const div = document.createElement('div');
  div.className = `msg ${role}`;

  let sourcesHTML = '';
  if (sources.length) {
    sourcesHTML = `<div class="msg-sources">
      ${sources.map(s => `<span class="source-tag">📄 ${s}</span>`).join('')}
    </div>`;
  }

  div.innerHTML = `
    <div class="msg-avatar">${isUser ? '👤' : '🤖'}</div>
    <div class="msg-body">
      <div class="msg-role">${isUser ? 'You' : 'Assistant'}</div>
      <div class="msg-content">${formatMarkdown(content)}</div>
      ${sourcesHTML}
    </div>`;

  msgs.appendChild(div);
  div.scrollIntoView({ behavior: 'smooth', block: 'end' });
  return div;
}

function addTypingIndicator() {
  hideWelcome();
  const msgs = document.getElementById('messages');
  const div  = document.createElement('div');
  div.id = 'typing';
  div.className = 'msg ai';
  div.innerHTML = `
    <div class="msg-avatar">🤖</div>
    <div class="msg-body">
      <div class="msg-role">Assistant</div>
      <div class="msg-content">
        <div class="typing-dots"><span></span><span></span><span></span></div>
      </div>
    </div>`;
  msgs.appendChild(div);
  div.scrollIntoView({ behavior: 'smooth', block: 'end' });
  return div;
}

function formatMarkdown(text) {
  // 1. Escape HTML for security
  let html = text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
    
  // 2. Parse basic Markdown
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
  html = html.replace(/`(.*?)`/g, '<code>$1</code>');
  html = html.replace(/\n\s*\*\s+/g, '<br>• '); // List bullets
  html = html.replace(/\n/g, '<br>');
  
  return html;
}

// ── Send query ────────────────────────────────────────
async function sendQuery() {
  const input = document.getElementById('queryInput');
  const sendBtn = document.getElementById('sendBtn');
  const question = input.value.trim();
  if (!question) return;

  input.value = '';
  input.style.height = 'auto';
  sendBtn.disabled = true;

  addMessage('user', question);
  const typingEl = addTypingIndicator();

  try {
    const res  = await fetch('/api/query', {
      method  : 'POST',
      headers : { 'Content-Type': 'application/json' },
      body    : JSON.stringify({ question }),
    });
    const data = await res.json();
    typingEl.remove();

    if (data.error) {
      addMessage('ai', '⚠️ ' + data.error);
    } else {
      addMessage('ai', data.answer, data.sources || []);
    }
  } catch (err) {
    typingEl.remove();
    addMessage('ai', '⚠️ Failed to connect to the server. Make sure flask_app.py is running.');
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
}

// ── Keyboard shortcuts ────────────────────────────────
function handleKeyDown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendQuery();
  }
}

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 150) + 'px';
}

function fillInput(text) {
  const input = document.getElementById('queryInput');
  input.value = text;
  input.focus();
  autoResize(input);
}
