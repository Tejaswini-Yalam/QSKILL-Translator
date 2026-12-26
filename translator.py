from flask import Flask, request, jsonify, render_template_string
from deep_translator import GoogleTranslator, MyMemoryTranslator
import html

app = Flask(__name__)

# MyMemory uses regional language codes for many languages.
MYMEMORY_CODES = {
    "af": "af-ZA", "ar": "ar-SA", "bn": "bn-IN", "zh-CN": "zh-CN",
    "nl": "nl-NL", "en": "en-GB", "fr": "fr-FR", "de": "de-DE",
    "el": "el-GR", "gu": "gu-IN", "hi": "hi-IN", "id": "id-ID",
    "it": "it-IT", "ja": "ja-JP", "kn": "kn-IN", "ko": "ko-KR",
    "ml": "ml-IN", "mr": "mr-IN", "ne": "ne-NP", "pa": "pa-IN",
    "fa": "fa-IR", "pt": "pt-PT", "ru": "ru-RU", "es": "es-ES",
    "sw": "sw-KE", "ta": "ta-IN", "te": "te-IN", "th": "th-TH",
    "tr": "tr-TR", "uk": "uk-UA", "ur": "ur-PK", "vi": "vi-VN"
}

LANGUAGES = {
    "af": "Afrikaans", "ar": "Arabic", "bn": "Bengali",
    "zh-CN": "Chinese (Simplified)", "nl": "Dutch", "en": "English",
    "fr": "French", "de": "German", "el": "Greek", "gu": "Gujarati",
    "hi": "Hindi", "id": "Indonesian", "it": "Italian", "ja": "Japanese",
    "kn": "Kannada", "ko": "Korean", "ml": "Malayalam", "mr": "Marathi",
    "ne": "Nepali", "pa": "Punjabi", "fa": "Persian", "pt": "Portuguese",
    "ru": "Russian", "es": "Spanish", "sw": "Swahili", "ta": "Tamil",
    "te": "Telugu", "th": "Thai", "tr": "Turkish", "uk": "Ukrainian",
    "ur": "Urdu", "vi": "Vietnamese"
}

# The UI keeps the same dark, neon-lime style and Translator/String Generator tabs
# from the original design. Translation itself is handled by the Python backend.
HTML_PAGE = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Translator &amp; String Generator</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <script src="https://cdn.jsdelivr.net/npm/lucide@0.263.0/dist/umd/lucide.min.js"></script>
  <link href="https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&amp;family=DM+Sans:wght@400;500;700&amp;display=swap" rel="stylesheet">
  <style>
    html, body { min-height: 100%; margin: 0; }
    .font-heading { font-family: 'Space Mono', monospace; }
    .font-body { font-family: 'DM Sans', sans-serif; }
    @keyframes fadeUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
    .fade-up { animation: fadeUp 0.5s ease forwards; }
    .tab-active { border-bottom: 3px solid; }
    textarea:focus, input:focus, select:focus { outline: none; }
    .copy-toast { animation: fadeUp 0.3s ease forwards; }
    .route-hidden { display: none; }
    .lang-select { background:#1a1a1a;color:#f0f0f0;border:1px solid #333; }
    button:disabled { opacity:.55;cursor:wait; }
  </style>
</head>
<body class="font-body" style="background:#0f0f0f;color:#f0f0f0;">
<div id="app" class="min-h-screen w-full overflow-auto" style="background:#0f0f0f;">
  <header class="px-6 py-5 border-b" style="border-color:#1e1e1e;">
    <h1 id="app-title" class="font-heading text-2xl font-bold tracking-tight" style="color:#e0ff4f;">⚡ Translator</h1>
    <p class="mt-1 text-xs" style="color:#666;">Full text translation • Translator &amp; String Generator</p>
  </header>

  <nav class="flex gap-6 px-6 pt-4" style="border-bottom:1px solid #1e1e1e;">
    <button id="tab-translator" onclick="switchTab('translator')" class="pb-3 font-heading text-sm font-bold tracking-wide tab-active" style="color:#e0ff4f;border-color:#e0ff4f;">TRANSLATOR</button>
    <button id="tab-generator" onclick="switchTab('generator')" class="pb-3 font-heading text-sm font-bold tracking-wide" style="color:#666;border-color:transparent;">STRING GENERATOR</button>
  </nav>

  <section id="panel-translator" class="p-6 fade-up">
    <div class="rounded-xl p-5 mb-4" style="background:#1a1a1a;">
      <label for="source-text" class="block text-xs font-bold uppercase tracking-widest mb-2" style="color:#888;">Text to translate</label>
      <textarea id="source-text" rows="6" class="w-full bg-transparent text-lg resize-y" style="color:#f0f0f0;" placeholder="Enter a word, sentence, paragraph, or longer text..."></textarea>
      <div class="mt-2 text-xs" style="color:#555;">Tip: You can paste complete paragraphs. Keep very long text in smaller sections if a service rejects it.</div>
    </div>

    <div class="flex flex-wrap items-center gap-3 mb-4">
      <div class="flex items-center gap-2">
        <label for="source-lang" class="text-xs font-bold uppercase tracking-widest" style="color:#888;">From</label>
        <select id="source-lang" class="lang-select rounded-lg px-3 py-2 text-sm"></select>
      </div>
      <button onclick="swapLanguages()" class="rounded-lg px-3 py-2 text-sm" title="Swap languages" style="background:#222;color:#e0ff4f;border:1px solid #333;">⇄ Swap</button>
      <div class="flex items-center gap-2">
        <label for="target-lang" class="text-xs font-bold uppercase tracking-widest" style="color:#888;">To</label>
        <select id="target-lang" class="lang-select rounded-lg px-3 py-2 text-sm"></select>
      </div>
      <button id="translate-button" onclick="translateText()" class="ml-auto rounded-lg px-5 py-2 font-bold text-sm transition-transform hover:scale-105" style="background:#e0ff4f;color:#0f0f0f;">Translate <i data-lucide="arrow-right" style="width:14px;height:14px;display:inline;vertical-align:middle;"></i></button>
    </div>

    <div class="rounded-xl p-5 relative" style="background:#1a1a1a;min-height:130px;">
      <label class="block text-xs font-bold uppercase tracking-widest mb-2" style="color:#888;">Translation</label>
      <div id="translation-output" class="text-lg whitespace-pre-wrap break-words" style="color:#f0f0f0;">Your translation will appear here...</div>
      <button onclick="copyText('translation-output')" class="absolute top-4 right-4 p-2 rounded-lg hover:opacity-80" style="color:#666;" title="Copy translation"><i data-lucide="copy" style="width:16px;height:16px;"></i></button>
    </div>
    <p id="engine-used" class="mt-3 text-xs" style="color:#555;">Translation engine will be shown here. Internet connection is required for online translation services.</p>
    <p class="mt-2 text-xs" style="color:#555;">Note: This app uses free-to-access online translation services through Python libraries. Availability, usage limits, and translation quality may vary; this is not an official Google API.</p>
  </section>

  <section id="panel-generator" class="p-6 hidden">
    <div class="rounded-xl p-5 mb-5" style="background:#1a1a1a;">
      <label class="block text-xs font-bold uppercase tracking-widest mb-3" style="color:#888;">Options</label>
      <div class="flex flex-wrap gap-4 items-center mb-4">
        <div>
          <label for="str-length" class="text-xs mb-1 block" style="color:#aaa;">Length</label>
          <input type="range" id="str-length" min="4" max="64" value="16" oninput="document.getElementById('len-val').textContent=this.value;generate()" class="accent-[#e0ff4f]">
          <span id="len-val" class="text-sm ml-2" style="color:#e0ff4f;">16</span>
        </div>
      </div>
      <div class="flex flex-wrap gap-3">
        <label class="flex items-center gap-2 text-sm cursor-pointer" style="color:#ccc;"><input type="checkbox" id="opt-upper" checked onchange="generate()" class="accent-[#e0ff4f]"> Uppercase</label>
        <label class="flex items-center gap-2 text-sm cursor-pointer" style="color:#ccc;"><input type="checkbox" id="opt-lower" checked onchange="generate()" class="accent-[#e0ff4f]"> Lowercase</label>
        <label class="flex items-center gap-2 text-sm cursor-pointer" style="color:#ccc;"><input type="checkbox" id="opt-numbers" checked onchange="generate()" class="accent-[#e0ff4f]"> Numbers</label>
        <label class="flex items-center gap-2 text-sm cursor-pointer" style="color:#ccc;"><input type="checkbox" id="opt-symbols" onchange="generate()" class="accent-[#e0ff4f]"> Symbols</label>
      </div>
    </div>
    <div class="rounded-xl p-5 relative" style="background:#1a1a1a;">
      <label class="block text-xs font-bold uppercase tracking-widest mb-2" style="color:#888;">Generated String</label>
      <div id="gen-output" class="font-heading text-xl break-all" style="color:#e0ff4f;"></div>
      <div class="flex gap-2 mt-4">
        <button onclick="generate()" class="rounded-lg px-4 py-2 font-bold text-sm" style="background:#e0ff4f;color:#0f0f0f;">↻ Regenerate</button>
        <button onclick="copyText('gen-output')" class="rounded-lg px-4 py-2 text-sm font-bold" style="background:#2a2a2a;color:#ccc;">Copy</button>
      </div>
    </div>
    <div id="gen-history" class="mt-5">
      <h3 class="text-xs font-bold uppercase tracking-widest mb-2" style="color:#888;">History</h3>
      <div id="history-list" class="space-y-2"></div>
    </div>
  </section>

  <div id="toast" class="fixed bottom-6 left-1/2 -translate-x-1/2 hidden rounded-lg px-4 py-2 text-sm font-bold copy-toast" style="background:#e0ff4f;color:#0f0f0f;">Copied!</div>
</div>

<script>
const languages = {{ languages_json|safe }};
const sourceSelect = document.getElementById('source-lang');
const targetSelect = document.getElementById('target-lang');

for (const [code, name] of Object.entries(languages)) {
  sourceSelect.add(new Option(name, code));
  targetSelect.add(new Option(name, code));
}
sourceSelect.value = 'en';
targetSelect.value = 'te';

function switchTab(tab) {
  const isTranslator = tab === 'translator';
  document.getElementById('panel-translator').classList.toggle('hidden', !isTranslator);
  document.getElementById('panel-generator').classList.toggle('hidden', isTranslator);
  const t = document.getElementById('tab-translator');
  const g = document.getElementById('tab-generator');
  t.classList.toggle('tab-active', isTranslator);
  g.classList.toggle('tab-active', !isTranslator);
  t.style.color = isTranslator ? '#e0ff4f' : '#666';
  g.style.color = isTranslator ? '#666' : '#e0ff4f';
  t.style.borderColor = isTranslator ? '#e0ff4f' : 'transparent';
  g.style.borderColor = isTranslator ? 'transparent' : '#e0ff4f';
  if (!isTranslator) generate();
}

function swapLanguages() {
  const oldSource = sourceSelect.value;
  sourceSelect.value = targetSelect.value;
  targetSelect.value = oldSource;
}

async function translateText() {
  const text = document.getElementById('source-text').value.trim();
  const source = sourceSelect.value;
  const target = targetSelect.value;
  const output = document.getElementById('translation-output');
  const engine = document.getElementById('engine-used');
  const button = document.getElementById('translate-button');

  if (!text) {
    output.textContent = 'Please enter text to translate.';
    return;
  }
  if (source === target) {
    output.textContent = text;
    engine.textContent = 'Source and target languages are the same.';
    return;
  }

  output.textContent = 'Translating your text... Please wait.';
  engine.textContent = '';
  button.disabled = true;

  try {
    const response = await fetch('/translate', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text, source, target})
    });
    const data = await response.json();
    if (!response.ok || data.error) throw new Error(data.error || 'Translation request failed.');
    output.textContent = data.translation;
    engine.textContent = 'Translated via: ' + data.engine;
  } catch (error) {
    output.textContent = 'Translation failed: ' + error.message;
    engine.textContent = 'Check your internet connection or try a shorter text.';
  } finally {
    button.disabled = false;
  }
}

let generatorHistory = [];
function generate() {
  const length = Number(document.getElementById('str-length').value);
  document.getElementById('len-val').textContent = length;
  let chars = '';
  if (document.getElementById('opt-upper').checked) chars += 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  if (document.getElementById('opt-lower').checked) chars += 'abcdefghijklmnopqrstuvwxyz';
  if (document.getElementById('opt-numbers').checked) chars += '0123456789';
  if (document.getElementById('opt-symbols').checked) chars += '!@#$%^&*()_+-=[]{}|;:,.<>?';
  if (!chars) chars = 'abcdefghijklmnopqrstuvwxyz';

  let result = '';
  const randomValues = new Uint32Array(length);
  if (window.crypto && crypto.getRandomValues) {
    crypto.getRandomValues(randomValues);
    for (let i = 0; i < length; i++) result += chars[randomValues[i] % chars.length];
  } else {
    for (let i = 0; i < length; i++) result += chars[Math.floor(Math.random() * chars.length)];
  }

  document.getElementById('gen-output').textContent = result;
  generatorHistory.unshift(result);
  generatorHistory = generatorHistory.slice(0, 5);
  renderHistory();
}
function renderHistory() {
  const list = document.getElementById('history-list');
  list.innerHTML = '';
  generatorHistory.forEach(value => {
    const row = document.createElement('div');
    row.className = 'rounded-lg px-3 py-2 font-heading text-xs break-all flex justify-between items-center';
    row.style.cssText = 'background:#111;color:#aaa;';
    const span = document.createElement('span');
    span.textContent = value;
    const button = document.createElement('button');
    button.textContent = 'Copy';
    button.className = 'ml-2 hover:opacity-80';
    button.style.color = '#666';
    button.onclick = () => copyDirect(value);
    row.append(span, button);
    list.appendChild(row);
  });
}
async function copyText(elId) {
  const text = document.getElementById(elId).textContent;
  try {
    await navigator.clipboard.writeText(text);
    showToast();
  } catch (e) {
    const range = document.createRange();
    range.selectNodeContents(document.getElementById(elId));
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    showToast('Select the text and copy it.');
  }
}
function copyDirect(text) {
  navigator.clipboard.writeText(text).then(showToast).catch(() => {});
}
function showToast(message='Copied!') {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.classList.remove('hidden');
  setTimeout(() => toast.classList.add('hidden'), 1300);
}
generate();
if (window.lucide) lucide.createIcons();
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(
        HTML_PAGE,
        languages_json=__import__("json").dumps(LANGUAGES, ensure_ascii=False)
    )

@app.route("/translate", methods=["POST"])
def translate():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    source = data.get("source", "en")
    target = data.get("target", "te")

    if not text:
        return jsonify({"error": "Please enter text to translate."}), 400
    if source not in LANGUAGES or target not in LANGUAGES:
        return jsonify({"error": "Unsupported source or target language."}), 400
    if len(text) > 4500:
        return jsonify({
            "error": "This text is too long for one request. Please split it into smaller paragraphs (up to about 4,500 characters)."
        }), 413
    if source == target:
        return jsonify({"translation": text, "engine": "No translation needed"})

    # Try GoogleTranslator first. It uses an online web endpoint via deep-translator,
    # not an official Google Cloud API key. It may be rate-limited or unavailable.
    try:
        translated = GoogleTranslator(source=source, target=target).translate(text)
        if translated:
            return jsonify({"translation": translated, "engine": "GoogleTranslator (deep-translator)"})
    except Exception:
        pass

    # MyMemory fallback. Some language pairs/codes are not supported by this service.
    try:
        mm_source = MYMEMORY_CODES.get(source, source)
        mm_target = MYMEMORY_CODES.get(target, target)
        translated = MyMemoryTranslator(source=mm_source, target=mm_target).translate(text)
        if translated:
            return jsonify({"translation": translated, "engine": "MyMemory fallback"})
    except Exception as exc:
        return jsonify({
            "error": "Both translation services failed. They may be unavailable, rate-limited, or may not support this language pair. Details: " + str(exc)
        }), 502

    return jsonify({"error": "No translation was returned by either service."}), 502

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
