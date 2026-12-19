_HTML = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mert Engine — Video Üretici</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#09090f;
  --surface:rgba(255,255,255,0.04);
  --border:rgba(255,255,255,0.08);
  --border-focus:rgba(124,106,247,0.5);
  --accent:#7c6af7;
  --accent-2:#a78bfa;
  --accent-glow:rgba(124,106,247,0.25);
  --text:#f1f0f9;
  --text-2:#a09bbf;
  --text-3:#6b657f;
  --radius:14px;
  --radius-sm:8px;
}
html{background:var(--bg)}
body{
  font-family:'Inter',system-ui,sans-serif;
  background:
    radial-gradient(ellipse 80% 60% at 50% -10%,rgba(124,106,247,.13) 0%,transparent 70%),
    radial-gradient(ellipse 50% 40% at 80% 80%,rgba(167,139,250,.07) 0%,transparent 60%),
    var(--bg);
  color:var(--text);min-height:100vh;
  display:flex;align-items:flex-start;justify-content:center;
  padding:32px 20px 60px;
}
.wrap{width:100%;max-width:580px}

/* ── Header ── */
.header{margin-bottom:28px;text-align:center}
.logo{display:inline-flex;align-items:center;gap:10px;margin-bottom:4px}
.logo-icon{
  width:38px;height:38px;border-radius:11px;
  background:linear-gradient(135deg,var(--accent),var(--accent-2));
  display:flex;align-items:center;justify-content:center;font-size:19px;
  box-shadow:0 4px 20px var(--accent-glow);
}
.logo-text{font-size:1.1rem;font-weight:700;color:var(--text);letter-spacing:-.02em}
.logo-version{
  font-size:.68rem;font-weight:600;color:var(--accent-2);
  background:rgba(167,139,250,.12);border:1px solid rgba(167,139,250,.22);
  border-radius:4px;padding:1px 6px;vertical-align:middle;margin-left:4px;
}

/* ── Card ── */
.card{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:var(--radius);
  padding:26px 28px;
  backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
  box-shadow:0 1px 0 rgba(255,255,255,.05) inset,0 24px 48px rgba(0,0,0,.4);
  position:relative;overflow:hidden;
}
.card::before{
  content:'';position:absolute;inset:0;pointer-events:none;
  background:radial-gradient(ellipse 60% 40% at 50% 0%,rgba(124,106,247,.06) 0%,transparent 70%);
}
.card+.card{margin-top:12px}

/* ── Form base ── */
.field{margin-bottom:18px}.field:last-child{margin-bottom:0}
label.lbl{display:block;font-size:.8rem;font-weight:500;color:var(--text-2);margin-bottom:8px;letter-spacing:.01em}

textarea{
  width:100%;background:rgba(255,255,255,.03);
  border:1px solid var(--border);border-radius:var(--radius-sm);
  color:var(--text);padding:12px 14px;
  font-size:.9rem;font-family:inherit;line-height:1.6;
  transition:border-color .15s,box-shadow .15s;outline:none;resize:vertical;min-height:104px;
}
textarea:focus{border-color:var(--border-focus);box-shadow:0 0 0 3px var(--accent-glow)}
textarea::placeholder{color:var(--text-3)}

/* ── Section label ── */
.sec{font-size:.7rem;font-weight:700;color:var(--accent);text-transform:uppercase;letter-spacing:.09em;margin-bottom:16px}

/* ── Divider ── */
.divider{border:none;border-top:1px solid var(--border);margin:22px 0}

/* ── Toggle (AI enhance) ── */
.toggle-row{display:flex;align-items:center;gap:10px;cursor:pointer;user-select:none}
.toggle-track{
  width:42px;height:24px;border-radius:12px;
  background:rgba(255,255,255,.1);border:1px solid var(--border);
  position:relative;transition:background .2s,border-color .2s,box-shadow .2s;flex-shrink:0;
}
.toggle-track::after{
  content:'';position:absolute;top:4px;left:4px;
  width:14px;height:14px;border-radius:50%;background:#fff;
  transition:transform .22s cubic-bezier(.4,0,.2,1),box-shadow .2s;
  box-shadow:0 1px 4px rgba(0,0,0,.35);
}
input[type=checkbox]{display:none}
input[type=checkbox]:checked+.toggle-track{
  background:linear-gradient(135deg,var(--accent),var(--accent-2));
  border-color:transparent;
  box-shadow:0 0 0 3px var(--accent-glow);
}
input[type=checkbox]:checked+.toggle-track::after{
  transform:translateX(18px);
  box-shadow:0 1px 4px rgba(0,0,0,.3),0 0 8px var(--accent-glow);
}
.toggle-label{font-size:.87rem;color:var(--text-2);transition:color .2s}
input[type=checkbox]:checked~.toggle-label{color:var(--text)}
.toggle-badge{
  font-size:.68rem;font-weight:700;color:var(--accent);
  background:rgba(124,106,247,.12);border:1px solid rgba(124,106,247,.22);
  border-radius:4px;padding:1px 6px;letter-spacing:.02em;
}

/* ── Duration pills ── */
.dur-pills{display:flex;gap:7px;flex-wrap:wrap}
.dur-pill{
  flex:1;min-width:52px;
  display:flex;flex-direction:column;align-items:center;gap:2px;
  padding:10px 6px 9px;
  background:rgba(255,255,255,.03);
  border:1px solid var(--border);
  border-radius:10px;
  cursor:pointer;user-select:none;
  transition:border-color .15s,background .15s,box-shadow .15s,transform .1s;
}
.dur-pill:hover{background:rgba(255,255,255,.055);border-color:rgba(124,106,247,.3);transform:translateY(-1px)}
.dur-pill.active{
  background:rgba(124,106,247,.12);
  border-color:var(--accent);
  box-shadow:0 0 0 1px var(--accent),0 4px 16px rgba(124,106,247,.2);
  transform:translateY(-1px);
}
.dur-pill input{display:none}
.dur-num{font-size:1rem;font-weight:700;color:var(--text);line-height:1}
.dur-unit{font-size:.65rem;font-weight:500;color:var(--text-3);text-transform:uppercase;letter-spacing:.06em}
.dur-pill.active .dur-num{color:var(--accent-2)}
.dur-pill.active .dur-unit{color:var(--accent)}

/* ── Voice chips (Ses Tınısı) ── */
.voice-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:7px}
.voice-chip{
  display:flex;align-items:center;gap:8px;
  padding:9px 12px;
  background:rgba(255,255,255,.03);
  border:1px solid var(--border);
  border-radius:10px;
  cursor:pointer;user-select:none;
  font-size:.82rem;color:var(--text-2);
  transition:border-color .15s,background .15s,box-shadow .15s,color .15s,transform .1s;
}
.voice-chip:hover{background:rgba(255,255,255,.055);border-color:rgba(124,106,247,.3);transform:translateY(-1px)}
.voice-chip.active{
  background:rgba(124,106,247,.12);
  border-color:var(--accent);
  box-shadow:0 0 0 1px var(--accent),0 4px 16px rgba(124,106,247,.2);
  color:var(--text);
}
.voice-chip-ico{
  width:20px;height:20px;border-radius:50%;flex-shrink:0;
  display:flex;align-items:center;justify-content:center;
  background:rgba(255,255,255,.06);font-size:.72rem;font-weight:700;color:var(--text-3);
}
.voice-chip.active .voice-chip-ico{background:linear-gradient(135deg,var(--accent),var(--accent-2));color:#fff}

/* ── Resolution cards ── */
.res-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:9px}
.res-card{
  display:flex;flex-direction:column;gap:6px;
  padding:14px 16px;
  background:rgba(255,255,255,.03);
  border:1px solid var(--border);
  border-radius:10px;
  cursor:pointer;user-select:none;
  transition:border-color .15s,background .15s,box-shadow .15s,transform .1s;
  position:relative;overflow:hidden;
}
.res-card::before{
  content:'';position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(135deg,rgba(124,106,247,.06) 0%,transparent 60%);
  opacity:0;transition:opacity .2s;
}
.res-card:hover{background:rgba(255,255,255,.05);border-color:rgba(124,106,247,.25);transform:translateY(-1px)}
.res-card:hover::before{opacity:1}
.res-card.active{
  background:rgba(124,106,247,.1);
  border-color:var(--accent);
  box-shadow:0 0 0 1px var(--accent),0 4px 20px rgba(124,106,247,.18);
  transform:translateY(-1px);
}
.res-card.active::before{opacity:1}
.res-card input{display:none}
.res-top{display:flex;align-items:center;justify-content:space-between}
.res-name{font-size:.9rem;font-weight:700;color:var(--text)}
.res-check{
  width:16px;height:16px;border-radius:50%;
  background:var(--accent);border:none;
  display:flex;align-items:center;justify-content:center;
  opacity:0;transform:scale(.5);transition:opacity .15s,transform .15s;
  font-size:.6rem;color:#fff;flex-shrink:0;
}
.res-card.active .res-check{opacity:1;transform:scale(1)}
.res-desc{font-size:.72rem;color:var(--text-3)}
/* Speed dots */
.speed-dots{display:flex;gap:3px;margin-top:2px}
.sdot{width:5px;height:5px;border-radius:50%;background:rgba(255,255,255,.12);transition:background .2s}
.res-card.active .sdot.on{background:var(--accent-2)}
.res-card:not(.active) .sdot.on{background:rgba(255,255,255,.35)}

/* ── Button ── */
.btn{
  width:100%;padding:15px;
  background:linear-gradient(135deg,var(--accent),var(--accent-2));
  border:none;border-radius:11px;
  color:#fff;font-size:.95rem;font-weight:600;font-family:inherit;
  cursor:pointer;position:relative;overflow:hidden;
  box-shadow:0 4px 20px var(--accent-glow);
  transition:opacity .15s,transform .1s,box-shadow .15s;
}
.btn::before{content:'';position:absolute;inset:0;background:linear-gradient(to bottom,rgba(255,255,255,.1),transparent)}
.btn::after{
  content:'';position:absolute;top:0;left:-100%;width:60%;height:100%;
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.18),transparent);
  transform:skewX(-20deg);transition:left .5s;pointer-events:none;
}
.btn:hover:not(:disabled)::after{left:150%}
.btn:hover:not(:disabled){opacity:.93;box-shadow:0 6px 30px rgba(124,106,247,.45);transform:translateY(-1px)}
.btn:active:not(:disabled){transform:translateY(0);opacity:1}
.btn:disabled{background:rgba(255,255,255,.08);box-shadow:none;cursor:not-allowed;color:var(--text-3)}
.btn-inner{position:relative;display:flex;align-items:center;justify-content:center;gap:8px}
.btn-spinner{width:17px;height:17px;border:2px solid rgba(255,255,255,.3);border-top-color:#fff;border-radius:50%;animation:spin .7s linear infinite;display:none}
@keyframes spin{to{transform:rotate(360deg)}}

/* ── Progress ── */
.progress-wrap{margin-top:16px;display:none}
.progress-bar{height:3px;background:rgba(255,255,255,.08);border-radius:2px;overflow:hidden}
.progress-fill{
  height:100%;background:linear-gradient(90deg,var(--accent),var(--accent-2));
  border-radius:2px;width:0%;
  transition:width .6s cubic-bezier(.4,0,.2,1);
  box-shadow:0 0 8px var(--accent-glow);
}

/* ── Status ── */
.status-area{margin-top:14px;min-height:20px;text-align:center}
.status-text{font-size:.85rem;color:var(--text-2);line-height:1.5}
.status-text.error{color:#f87171}

/* ── Result ── */
.result-wrap{margin-top:20px;display:none}
.result-card{background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:12px;overflow:hidden}
video{width:100%;display:block}
.result-footer{padding:12px 16px;display:flex;flex-direction:column;gap:6px}
.elapsed{font-size:.78rem;color:var(--text-3)}
.enhanced-prompt{font-size:.78rem;color:var(--accent-2);line-height:1.5;word-break:break-word}

/* ── Prompt hint ── */
.prompt-hint{margin-top:7px;display:flex;align-items:flex-start;gap:6px;font-size:.74rem;color:var(--text-3);line-height:1.5}
.hint-icon{flex-shrink:0;width:16px;height:16px;border-radius:50%;background:rgba(124,106,247,.15);display:inline-flex;align-items:center;justify-content:center;font-size:.62rem;color:var(--accent-2);margin-top:1px}
</style>
</head>
<body>
<div class="wrap">

  <!-- Header -->
  <div class="header">
    <div class="logo">
      <div class="logo-icon">&#127916;</div>
      <div>
        <span class="logo-text">Mert</span>
        <span class="logo-version">v1.1.0</span>
      </div>
    </div>
  </div>

  <!-- Main card -->
  <div class="card">
    <div class="sec">Prompt</div>

    <div class="field">
      <label class="lbl" for="prompt">Video açıklaması</label>
      <textarea id="prompt"
        placeholder="Ne görmek istiyorsun? İstersen konuşma da ekle — örn: &quot;Merhaba!&quot; diyen karda koşan bir tilki, rüzgar sesi"
        rows="4"></textarea>
      <div class="prompt-hint">
        <span class="hint-icon">✦</span>
        <span>Tek prompttan konuşma, ses efekti ve görsel içerik otomatik ayrıştırılır. Türkçe &amp; İngilizce desteklenir.</span>
      </div>
    </div>

    <div class="field">
      <label class="toggle-row" for="enhance">
        <input type="checkbox" id="enhance" checked>
        <span class="toggle-track"></span>
        <span class="toggle-label">Promptu otomatik geliştir</span>
        <span class="toggle-badge">AI</span>
      </label>
    </div>

    <!-- Format (16:9 Yatay / 9:16 Shorts) -->
    <div class="field">
      <label class="lbl">Format</label>
      <div class="dur-pills" id="format-row">
        <label class="dur-pill active" data-val="yatay"><input type="radio" name="format" value="yatay" checked><span class="dur-num" style="font-size:.8rem">16:9 Yatay</span></label>
        <label class="dur-pill" data-val="dikey"><input type="radio" name="format" value="dikey"><span class="dur-num" style="font-size:.8rem">9:16 Shorts</span></label>
      </div>
    </div>

    <hr class="divider">
    <div class="sec">Ayarlar</div>

    <!-- Duration pills -->
    <div class="field">
      <label class="lbl">Süre</label>
      <div class="dur-pills" id="dur-pills">
        <label class="dur-pill" data-val="5">
          <input type="radio" name="dur" value="5">
          <span class="dur-num">5</span><span class="dur-unit">sn</span>
        </label>
        <label class="dur-pill active" data-val="10">
          <input type="radio" name="dur" value="10" checked>
          <span class="dur-num">10</span><span class="dur-unit">sn</span>
        </label>
        <label class="dur-pill" data-val="15">
          <input type="radio" name="dur" value="15">
          <span class="dur-num">15</span><span class="dur-unit">sn</span>
        </label>
        <label class="dur-pill" data-val="20">
          <input type="radio" name="dur" value="20">
          <span class="dur-num">20</span><span class="dur-unit">sn</span>
        </label>
        <label class="dur-pill" data-val="30">
          <input type="radio" name="dur" value="30">
          <span class="dur-num">30</span><span class="dur-unit">sn</span>
        </label>
      </div>
    </div>

    <!-- Resolution cards -->
    <div class="field">
      <label class="lbl">Çözünürlük</label>
      <div class="res-grid" id="res-grid">
        <label class="res-card" data-val="720p">
          <input type="radio" name="res" value="720p">
          <div class="res-top">
            <span class="res-name">720p 60fps</span>
            <span class="res-check">✓</span>
          </div>
          <div class="res-desc">HD · Yavaş</div>
          <div class="speed-dots">
            <span class="sdot on"></span><span class="sdot on"></span><span class="sdot on"></span><span class="sdot"></span>
          </div>
        </label>
        <label class="res-card active" data-val="1080p">
          <input type="radio" name="res" value="1080p" checked>
          <div class="res-top">
            <span class="res-name">1080p 60fps</span>
            <span class="res-check">✓</span>
          </div>
          <div class="res-desc">ESRGAN + RIFE</div>
          <div class="speed-dots">
            <span class="sdot on"></span><span class="sdot on"></span><span class="sdot on"></span><span class="sdot on"></span>
          </div>
        </label>
        <label class="res-card" data-val="4k">
          <input type="radio" name="res" value="4k">
          <div class="res-top">
            <span class="res-name">4K 60fps</span>
            <span class="res-check">✓</span>
          </div>
          <div class="res-desc">ESRGAN + RIFE · En yavaş</div>
          <div class="speed-dots">
            <span class="sdot on"></span><span class="sdot on"></span><span class="sdot on"></span><span class="sdot on"></span>
          </div>
        </label>
      </div>
    </div>

    <!-- Üretim modu -->
    <div class="field">
      <label class="lbl">Üretim modu</label>
      <div class="dur-pills" id="mod-row">
        <label class="dur-pill active" data-val="turbo" data-desc="4 adım, hızlı (LightX2V + SageAttention)"><input type="radio" name="mod" value="turbo" checked><span class="dur-num" style="font-size:.8rem">Turbo</span></label>
        <label class="dur-pill" data-val="sinema" data-desc="20 adım, en yüksek kalite, çok daha yavaş (insan/hareket sahneleri)"><input type="radio" name="mod" value="sinema"><span class="dur-num" style="font-size:.8rem">Sinema</span></label>
      </div>
      <div class="res-desc" id="mod-aciklama" style="margin-top:6px">4 adım, hızlı (LightX2V + SageAttention)</div>
    </div>

    <!-- Karakter LoRA -->
    <div class="field">
      <label class="lbl">Karakter</label>
      <select id="lora-secim" style="width:100%;background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:var(--radius-sm);color:var(--text);padding:10px 12px;font-size:.9rem;font-family:inherit;outline:none;cursor:pointer;appearance:none;-webkit-appearance:none">
        <option value="" style="background:#1a1a2e">Yok (varsayılan)</option>
      </select>
    </div>
  </div>

  <!-- Başlık & Altyazı -->
  <div class="card">
    <div class="sec">💬 Başlık &amp; Altyazı</div>

    <div class="field">
      <label class="lbl" for="baslik">Sahne başlığı <span style="color:var(--text-3);font-weight:400">(isteğe bağlı, en fazla 80 karakter)</span></label>
      <input type="text" id="baslik" maxlength="80" placeholder="örn: SABAH 08:00"
        style="width:100%;background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:var(--radius-sm);color:var(--text);padding:10px 12px;font-size:.9rem;font-family:inherit;outline:none">
    </div>

    <div class="field">
      <label class="toggle-row" for="altyazi">
        <input type="checkbox" id="altyazi">
        <span class="toggle-track"></span>
        <span class="toggle-label">Otomatik altyazı</span>
      </label>
      <div class="prompt-hint">
        <span class="hint-icon">i</span>
        <span>Başlık ve altyazı yalnız 1080p/4K'da uygulanır; altyazı için promptta konuşma (replik) olmalı.</span>
      </div>
    </div>

    <div class="field">
      <label class="lbl" for="muzik-turu">Fon müziği</label>
      <select id="muzik-turu" style="width:100%;background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:var(--radius-sm);color:var(--text);padding:10px 12px;font-size:.9rem;font-family:inherit;outline:none;cursor:pointer;appearance:none;-webkit-appearance:none">
        <option value="" style="background:#1a1a2e">Yok (varsayılan)</option>
        <option value="oto" style="background:#1a1a2e">Otomatik (prompttan)</option>
        <option value="komik_neseli" style="background:#1a1a2e">Komik / Neşeli</option>
        <option value="sinematik_epik" style="background:#1a1a2e">Sinematik / Epik</option>
        <option value="gerilim_gizem" style="background:#1a1a2e">Gerilim / Gizem</option>
        <option value="sakin_ambiyans" style="background:#1a1a2e">Sakin Ambiyans</option>
      </select>
    </div>
  </div>

  <!-- Ses Ayarları -->
  <div class="card" id="ses-kart">
    <div class="sec">🎙 Ses Ayarları</div>

    <div class="field">
      <label class="lbl">TTS Motoru</label>
      <div class="dur-pills" id="motor-row">
        <label class="dur-pill active" data-val="oto"><input type="radio" name="motor" value="oto" checked><span class="dur-num" style="font-size:.8rem">Oto</span></label>
        <label class="dur-pill" data-val="voxcpm2"><input type="radio" name="motor" value="voxcpm2"><span class="dur-num" style="font-size:.8rem">VoxCPM2</span></label>
        <label class="dur-pill" data-val="trendyol"><input type="radio" name="motor" value="trendyol"><span class="dur-num" style="font-size:.8rem">Trendyol</span></label>
        <label class="dur-pill" data-val="chatterbox"><input type="radio" name="motor" value="chatterbox"><span class="dur-num" style="font-size:.8rem">Chatterbox</span></label>
      </div>
    </div>

    <div class="field">
      <label class="lbl">Ses Profili <span style="color:var(--text-3);font-weight:400">(kendi kaydettiğin ses)</span></label>
      <select id="ses-profil" style="width:100%;background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:var(--radius-sm);color:var(--text);padding:10px 12px;font-size:.9rem;font-family:inherit;outline:none;cursor:pointer;appearance:none;-webkit-appearance:none">
        <option value="" style="background:#1a1a2e">Varsayılan (nötr)</option>
      </select>
    </div>

    <div class="field">
      <label class="lbl">Ses Tınısı <span style="color:var(--text-3);font-weight:400">(isteğe bağlı, hazır karakterler)</span></label>
      <div class="voice-grid" id="ses-tini-grid" data-val="yok">
        <div class="voice-chip active" data-val="yok"><span class="voice-chip-ico">∅</span><span>Yok</span></div>
        <div class="voice-chip" data-val="ince_kadin"><span class="voice-chip-ico">♀</span><span>İnce Kadın</span></div>
        <div class="voice-chip" data-val="kalin_kadin"><span class="voice-chip-ico">♀</span><span>Kalın Kadın</span></div>
        <div class="voice-chip" data-val="akici_kadin"><span class="voice-chip-ico">♀</span><span>Akıcı Kadın</span></div>
        <div class="voice-chip" data-val="huzurlu_kadin"><span class="voice-chip-ico">♀</span><span>Huzurlu Kadın</span></div>
        <div class="voice-chip" data-val="asmr_kadin"><span class="voice-chip-ico">♀</span><span>ASMR Kadın</span></div>
        <div class="voice-chip" data-val="ince_erkek"><span class="voice-chip-ico">♂</span><span>İnce Erkek</span></div>
        <div class="voice-chip" data-val="kalin_erkek"><span class="voice-chip-ico">♂</span><span>Kalın Erkek</span></div>
        <div class="voice-chip" data-val="akici_erkek"><span class="voice-chip-ico">♂</span><span>Akıcı Erkek</span></div>
        <div class="voice-chip" data-val="huzurlu_erkek"><span class="voice-chip-ico">♂</span><span>Huzurlu Erkek</span></div>
        <div class="voice-chip" data-val="asmr_erkek"><span class="voice-chip-ico">♂</span><span>ASMR Erkek</span></div>
        <div class="voice-chip" data-val="enerjik_kadin"><span class="voice-chip-ico">♀</span><span>Enerjik Kadın</span></div>
        <div class="voice-chip" data-val="enerjik_erkek"><span class="voice-chip-ico">♂</span><span>Enerjik Erkek</span></div>
      </div>
    </div>

    <div class="field" id="stil-alan" style="display:none">
      <label class="lbl">Stil <span style="color:var(--text-3);font-weight:400">(isteğe bağlı)</span></label>
      <input type="text" id="tts-stil" placeholder="örn: sakin belgesel, heyecanlı anlatım…"
        style="width:100%;background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:var(--radius-sm);color:var(--text);padding:10px 12px;font-size:.9rem;font-family:inherit;outline:none">
    </div>

    <hr class="divider">
    <div class="field">
      <label class="lbl">Ses Profili Yükle <span style="color:var(--text-3);font-weight:400">(wav/mp3/m4a · 5-30 sn)</span></label>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        <input type="text" id="ses-ad" placeholder="profil-adı (harf/rakam/_/-)" maxlength="32"
          style="flex:1;min-width:120px;background:rgba(255,255,255,.03);border:1px solid var(--border);border-radius:var(--radius-sm);color:var(--text);padding:10px 12px;font-size:.85rem;font-family:inherit;outline:none">
        <label style="cursor:pointer;padding:10px 14px;background:rgba(124,106,247,.12);border:1px solid rgba(124,106,247,.3);border-radius:var(--radius-sm);font-size:.85rem;color:var(--accent-2);white-space:nowrap">
          📂 Seç
          <input type="file" id="ses-dosya" accept=".wav,.mp3,.m4a,.ogg" style="display:none">
        </label>
        <button onclick="sesProfilYukle()" style="padding:10px 16px;background:var(--accent);border:none;border-radius:var(--radius-sm);color:#fff;font-size:.85rem;font-family:inherit;cursor:pointer;white-space:nowrap">Yükle</button>
      </div>
      <div id="ses-dosya-ad" style="font-size:.78rem;color:var(--text-3);margin-top:5px"></div>
      <div id="ses-yukle-durum" style="font-size:.8rem;color:var(--text-2);margin-top:6px;display:none"></div>
    </div>
  </div>

  <!-- Action -->
  <div style="margin-top:12px">
    <button class="btn" id="btn" onclick="generate()">
      <span class="btn-inner">
        <span class="btn-spinner" id="spinner"></span>
        <span id="btn-text">&#9654;&#xFE0F;&nbsp; Üret</span>
      </span>
    </button>
  </div>

  <!-- Progress + status -->
  <div class="progress-wrap" id="pbar-wrap">
    <div class="progress-bar"><div class="progress-fill" id="pfill"></div></div>
  </div>
  <div class="status-area">
    <div class="status-text" id="status"></div>
  </div>

  <!-- Result -->
  <div class="result-wrap" id="result">
    <div class="result-card">
      <video id="vid" controls playsinline></video>
      <div class="result-footer">
        <div class="elapsed" id="elapsed"></div>
        <div class="enhanced-prompt" id="enhanced" style="display:none"></div>
      </div>
    </div>
  </div>
</div>

<script>
(function(){
  // Duration pills
  document.querySelectorAll('#dur-pills .dur-pill').forEach(pill=>{
    pill.addEventListener('click',()=>{
      document.querySelectorAll('#dur-pills .dur-pill').forEach(p=>p.classList.remove('active'));
      pill.classList.add('active');
    });
  });

  // Format pills (16:9 Yatay / 9:16 Shorts)
  document.querySelectorAll('#format-row .dur-pill').forEach(pill=>{
    pill.addEventListener('click',()=>{
      document.querySelectorAll('#format-row .dur-pill').forEach(p=>p.classList.remove('active'));
      pill.classList.add('active');
    });
  });

  // Üretim modu pills (Turbo / Sinema)
  document.querySelectorAll('#mod-row .dur-pill').forEach(pill=>{
    pill.addEventListener('click',()=>{
      document.querySelectorAll('#mod-row .dur-pill').forEach(p=>p.classList.remove('active'));
      pill.classList.add('active');
      document.getElementById('mod-aciklama').textContent=pill.dataset.desc||'';
    });
  });

  // Motor pills
  document.querySelectorAll('#motor-row .dur-pill').forEach(pill=>{
    pill.addEventListener('click',()=>{
      document.querySelectorAll('#motor-row .dur-pill').forEach(p=>p.classList.remove('active'));
      pill.classList.add('active');
      document.getElementById('stil-alan').style.display=
        (pill.dataset.val==='voxcpm2')?'block':'none';
    });
  });

  // Ses tınısı chips (Faz: Ses Çeşitliliği — ses_profili)
  document.querySelectorAll('#ses-tini-grid .voice-chip').forEach(chip=>{
    chip.addEventListener('click',()=>{
      document.querySelectorAll('#ses-tini-grid .voice-chip').forEach(c=>c.classList.remove('active'));
      chip.classList.add('active');
      document.getElementById('ses-tini-grid').dataset.val=chip.dataset.val;
    });
  });

  // Resolution cards
  document.querySelectorAll('.res-card').forEach(card=>{
    card.addEventListener('click',()=>{
      document.querySelectorAll('.res-card').forEach(c=>c.classList.remove('active'));
      card.classList.add('active');
    });
  });

  // Show selected filename
  document.getElementById('ses-dosya').addEventListener('change',function(){
    const ad=document.getElementById('ses-dosya-ad');
    ad.textContent=this.files[0]?'📄 '+this.files[0].name:'';
  });

  // Load voice profiles into dropdown
  async function loadVoices(){
    try{
      const r=await fetch('/tts/voices');
      if(!r.ok) return;
      const d=await r.json();
      const sel=document.getElementById('ses-profil');
      while(sel.options.length>1) sel.remove(1);
      Object.entries(d.voices||{}).forEach(([ad,info])=>{
        const opt=document.createElement('option');
        opt.value=ad;
        opt.textContent=ad+(info.type==='kullanici'?' ✦':'')+' ('+info.size_kb+'KB)';
        opt.style.background='#1a1a2e';
        sel.appendChild(opt);
      });
    }catch(_){}
  }
  loadVoices();

  // Load character LoRA list into dropdown (sabit Turbo/I2V hızlandırma LoRA'ları hariç)
  async function loadLoras(){
    try{
      const r=await fetch('/loras');
      if(!r.ok) return;
      const d=await r.json();
      const sel=document.getElementById('lora-secim');
      while(sel.options.length>1) sel.remove(1);
      (d.loras||[]).filter(l=>!/lightx2v/i.test(l.name)).forEach(l=>{
        const opt=document.createElement('option');
        opt.value=l.name;
        opt.textContent=l.name.replace(/\.(safetensors|pt|bin)$/i,'')+' ('+l.size_mb+'MB)';
        opt.style.background='#1a1a2e';
        sel.appendChild(opt);
      });
    }catch(_){}
  }
  loadLoras();

  window.sesProfilYukle=async function(){
    const ad=document.getElementById('ses-ad').value.trim();
    const dosya=document.getElementById('ses-dosya').files[0];
    const durum=document.getElementById('ses-yukle-durum');
    if(!ad){durum.textContent='Profil adı giriniz.';durum.style.color='var(--accent)';durum.style.display='block';return;}
    if(!dosya){durum.textContent='Dosya seçiniz.';durum.style.color='var(--accent)';durum.style.display='block';return;}
    durum.textContent='Yükleniyor…';durum.style.color='var(--text-2)';durum.style.display='block';
    const fd=new FormData();
    fd.append('file',dosya);
    try{
      const r=await fetch('/tts/voices/'+encodeURIComponent(ad),{method:'POST',body:fd});
      const data=await r.json();
      if(!r.ok){durum.textContent='Hata: '+(data.detail||r.statusText);durum.style.color='#f87171';return;}
      durum.textContent='✓ '+ad+' profili yüklendi!';durum.style.color='#4ade80';
      document.getElementById('ses-ad').value='';
      document.getElementById('ses-dosya').value='';
      document.getElementById('ses-dosya-ad').textContent='';
      await loadVoices();
      document.getElementById('ses-profil').value=ad;
    }catch(e){durum.textContent='Hata: '+e.message;durum.style.color='#f87171';}
  };

  let _prevUrl=null,_jobId=null,_pollTimer=null;

  window.generate=async function(){
    const prompt=document.getElementById('prompt').value.trim();
    if(!prompt){setStatus('Prompt giriniz.','error');return;}
    const duration=parseInt(document.querySelector('input[name="dur"]:checked')?.value||10);
    const resolution=document.querySelector('input[name="res"]:checked')?.value||'1080p';
    const enhance=document.getElementById('enhance').checked;
    const format=document.querySelector('input[name="format"]:checked')?.value||'yatay';

    const btn=document.getElementById('btn');
    const spinner=document.getElementById('spinner');
    const btnText=document.getElementById('btn-text');
    const result=document.getElementById('result');
    const enhancedEl=document.getElementById('enhanced');
    const pbarWrap=document.getElementById('pbar-wrap');
    const pfill=document.getElementById('pfill');

    if(_pollTimer){clearInterval(_pollTimer);_pollTimer=null;}
    btn.disabled=true;
    spinner.style.display='block';
    btnText.textContent='İşleniyor…';
    result.style.display='none';
    enhancedEl.style.display='none';
    pbarWrap.style.display='none';
    pfill.style.width='0%';
    setStatus('Kuyrukta…');

    try{
      const motor=document.querySelector('input[name="motor"]:checked')?.value||'oto';
      const sesProfilVal=document.getElementById('ses-profil').value;
      const sesTiniVal=document.getElementById('ses-tini-grid').dataset.val||'yok';
      const ttsStiVal=document.getElementById('tts-stil').value.trim();
      const mod=document.querySelector('input[name="mod"]:checked')?.value||'turbo';
      const loraVal=document.getElementById('lora-secim').value;
      const baslikVal=document.getElementById('baslik').value.trim();
      const altyaziVal=document.getElementById('altyazi').checked;
      const muzikVal=document.getElementById('muzik-turu').value;
      const body={prompt,resolution,duration,enhance,mod,seed:Math.floor(Math.random()*99999),
        motor, voice:sesProfilVal||'nötr',
        ...(sesTiniVal&&sesTiniVal!=='yok'&&{ses_profili:sesTiniVal}),
        ...(ttsStiVal&&{tts_stil:ttsStiVal}),
        ...(loraVal&&{lora_path:loraVal}),
        ...(baslikVal&&{baslik:baslikVal}),
        ...(altyaziVal&&{altyazi:true}),
        ...(muzikVal&&{muzik_turu:muzikVal})};
      if(format==='dikey')body.dikey=true;  // işaretsizse sunucu prompttan anlar
      const resp=await fetch('/jobs/generate',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify(body)
      });
      if(!resp.ok){const e=await resp.json();throw new Error(e.detail||resp.statusText);}
      const data=await resp.json();
      _jobId=data.job_id;
      pbarWrap.style.display='block';
      setStatus('Üretim başladı…');
      pollStatus(btn,spinner,btnText,result,enhancedEl,pfill);
    }catch(e){
      setStatus('Hata: '+e.message,'error');
      btn.disabled=false;spinner.style.display='none';btnText.textContent='▶️  Üret';
    }
  };

  function setStatus(msg,cls){
    const el=document.getElementById('status');
    el.textContent=msg;
    el.className='status-text'+(cls?' '+cls:'');
  }

  function pollStatus(btn,spinner,btnText,result,enhancedEl,pfill){
    let _netErrCount=0;
    _pollTimer=setInterval(async()=>{
      try{
        const resp=await fetch('/status/'+_jobId);
        if(!resp.ok){
          if(resp.status===404){
            clearInterval(_pollTimer);_pollTimer=null;
            setStatus('İş kaydı bulunamadı — sunucu yeniden başlatıldı. Tekrar üretin.','error');
            resetBtn(btn,spinner,btnText);return;
          }
          if(resp.status===503){
            setStatus('Sunucu hazırlanıyor, bekleniyor…');return;
          }
          clearInterval(_pollTimer);_pollTimer=null;
          setStatus('Durum sorgulanamadı ('+resp.status+')','error');
          resetBtn(btn,spinner,btnText);return;
        }
        _netErrCount=0;
        const data=await resp.json();
        pfill.style.width=data.progress+'%';
        setStatus((data.stage||'…')+(data.elapsed?' — '+data.elapsed+' sn':''));
        if(data.status==='done'){
          clearInterval(_pollTimer);_pollTimer=null;
          pfill.style.width='100%';
          const warn=(data.lipsync_warning?'  ⚠ Ses eklendi':'')+(data.warning?'  ⚠ '+data.warning:'');
          setStatus('Hazır! ('+data.elapsed+' sn)'+warn);
          fetch('/video/'+data.result).then(r=>{
            if(!r.ok) throw new Error('Video indirilemedi');
            return r.blob();
          }).then(blob=>{
            if(_prevUrl) URL.revokeObjectURL(_prevUrl);
            _prevUrl=URL.createObjectURL(blob);
            document.getElementById('vid').src=_prevUrl;
            document.getElementById('elapsed').textContent='Üretim süresi: '+data.elapsed+' sn';
            if(data.enhanced_prompt){
              let ep=data.enhanced_prompt;
              try{ep=decodeURIComponent(ep);}catch(_){}
              enhancedEl.textContent='✦ Kullanılan prompt: '+ep;
              enhancedEl.style.display='block';
            }
            result.style.display='block';
            resetBtn(btn,spinner,btnText);
          }).catch(e=>{
            setStatus('Video indirme hatası: '+e.message,'error');
            resetBtn(btn,spinner,btnText);
          });
        }else if(data.status==='error'){
          clearInterval(_pollTimer);_pollTimer=null;
          setStatus('Hata: '+data.error,'error');
          resetBtn(btn,spinner,btnText);
        }
      }catch(e){
        _netErrCount++;
        if(_netErrCount>=4){
          clearInterval(_pollTimer);_pollTimer=null;
          setStatus('Ağ hatası: '+e.message,'error');
          resetBtn(btn,spinner,btnText);
        }else{
          setStatus('Bağlantı bekleniyor… ('+_netErrCount+'/4)');
        }
      }
    },3000);
  }

  function resetBtn(btn,spinner,btnText){
    btn.disabled=false;spinner.style.display='none';btnText.textContent='▶️  Üret';
  }
})();
</script>
</body>
</html>"""
