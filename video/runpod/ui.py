_HTML = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wan2.1 Video Üretici</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,sans-serif;background:#0f0f0f;color:#e0e0e0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}
.card{background:#1a1a1a;border-radius:12px;padding:32px;width:100%;max-width:620px;box-shadow:0 4px 24px #0008}
h1{font-size:1.4rem;margin-bottom:24px;color:#fff}
label{display:block;font-size:.85rem;color:#aaa;margin-bottom:6px}
textarea,select{width:100%;background:#262626;border:1px solid #333;border-radius:8px;color:#e0e0e0;padding:10px 12px;font-size:.95rem;resize:vertical}
textarea{min-height:80px}
.row{margin-bottom:16px}
.range-row{display:flex;align-items:center;gap:12px}
input[type=range]{flex:1;accent-color:#7c6af7}
#dur-val{min-width:40px;text-align:right;color:#fff;font-weight:600}
select{cursor:pointer}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.check-row{display:flex;align-items:center;gap:8px}
.check-row input{accent-color:#7c6af7;width:16px;height:16px}
.check-row label{margin:0;color:#ccc;font-size:.85rem}
button{width:100%;padding:12px;background:#7c6af7;border:none;border-radius:8px;color:#fff;font-size:1rem;font-weight:600;cursor:pointer;transition:background .2s}
button:hover{background:#6a58e0}
button:disabled{background:#444;cursor:not-allowed}
#status{margin-top:16px;min-height:24px;font-size:.9rem;color:#aaa;text-align:center}
.progress-bar{margin-top:12px;height:8px;background:#333;border-radius:4px;overflow:hidden;display:none}
.progress-fill{height:100%;background:#7c6af7;border-radius:4px;width:0%;transition:width .5s ease}
#result{margin-top:20px;text-align:center;display:none}
video{width:100%;border-radius:8px;max-height:400px}
.elapsed{margin-top:8px;font-size:.8rem;color:#666}
.enhanced{margin-top:8px;font-size:.8rem;color:#9d8fff;text-align:left;word-break:break-word}
.sep{border-top:1px solid #2a2a2a;margin:18px 0 16px}
.sec-title{font-size:.8rem;color:#7c6af7;font-weight:700;margin-bottom:12px;text-transform:uppercase;letter-spacing:.05em}
</style>
</head>
<body>
<div class="card">
  <h1>&#127916; Wan2.1 Video Üretici</h1>

  <div class="row">
    <label for="prompt">Prompt</label>
    <textarea id="prompt" placeholder="Kısa Türkçe ya da İngilizce fikir... (örn: karda koşan tilki)"></textarea>
  </div>
  <div class="row check-row">
    <input type="checkbox" id="enhance" checked>
    <label for="enhance">✨ Promptu otomatik geliştir (Türkçe destekli)</label>
  </div>
  <div class="row">
    <label>Süre: <span id="dur-val">5</span> sn</label>
    <div class="range-row">
      <input type="range" id="duration" min="5" max="30" value="5">
    </div>
  </div>
  <div class="row">
    <label for="res">Çözünürlük</label>
    <select id="res">
      <option value="small">480x272 (en hızlı)</option>
      <option value="480p">480p (hızlı)</option>
      <option value="720p">720p (yavaş)</option>
      <option value="1080p">1080p 60fps (en yavaş, ESRGAN+RIFE)</option>
    </select>
  </div>

  <div class="sep"></div>
  <div class="sec-title">&#127908; Konuşma (isteğe bağlı)</div>

  <div class="row">
    <label for="speech">Konuşma konusu veya metni (kısa konu yazarsan genişletilir, tam metin aynen okunur; boşsa sessiz, maks 400 karakter)</label>
    <textarea id="speech" style="min-height:60px" placeholder="Türkçe metin... (örn: Merhaba, bu bir deneme cümlesidir.) [maks 400 karakter]"></textarea>
  </div>
  <div class="row cols2">
    <div>
      <label for="voice">Ses</label>
      <select id="voice">
        <option value="nötr">Nötr</option>
        <option value="erkek">Erkek</option>
        <option value="kadın">Kadın</option>
      </select>
    </div>
    <div>
      <label for="emotion">Duygu</label>
      <select id="emotion">
        <option value="nötr">Nötr</option>
        <option value="duygulu">Duygulu</option>
        <option value="sinirli">Sinirli</option>
        <option value="sakin">Sakin</option>
        <option value="rahat">Rahat / Relax</option>
      </select>
    </div>
  </div>

  <button id="btn" onclick="generate()">Üret</button>
  <div class="progress-bar" id="pbar"><div class="progress-fill" id="pfill"></div></div>
  <div id="status"></div>
  <div id="result">
    <video id="vid" controls></video>
    <div class="elapsed" id="elapsed"></div>
    <div class="enhanced" id="enhanced" style="display:none"></div>
  </div>
</div>
<script>
document.getElementById('duration').addEventListener('input',function(){
  document.getElementById('dur-val').textContent=this.value;
});
let _prevUrl=null;
let _jobId=null;
let _pollTimer=null;
async function generate(){
  const prompt=document.getElementById('prompt').value.trim();
  if(!prompt){alert('Prompt giriniz');return;}
  const speechEl=document.getElementById('speech');
  const speechVal=speechEl.value.trim();
  if(speechVal.length>400){alert('Konuşma metni 400 karakteri aşamaz');return;}
  const duration=parseInt(document.getElementById('duration').value);
  const resolution=document.getElementById('res').value;
  const enhance=document.getElementById('enhance').checked;
  const speech=speechVal||null;
  const voice=document.getElementById('voice').value;
  const emotion=document.getElementById('emotion').value;
  const btn=document.getElementById('btn');
  const status=document.getElementById('status');
  const result=document.getElementById('result');
  const enhancedEl=document.getElementById('enhanced');
  const pbar=document.getElementById('pbar');
  const pfill=document.getElementById('pfill');
  if(_pollTimer){clearInterval(_pollTimer);_pollTimer=null;}
  btn.disabled=true;
  result.style.display='none';
  enhancedEl.style.display='none';
  pbar.style.display='none';
  pfill.style.width='0%';
  status.textContent='İş kuyruğa alınıyor...';
  try{
    const body={prompt,resolution,duration,enhance,seed:Math.floor(Math.random()*99999)};
    if(speech){body.topic=speech;body.voice=voice;body.emotion=emotion;}
    const resp=await fetch('/jobs/generate',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify(body)
    });
    if(!resp.ok){const e=await resp.json();throw new Error(e.detail||resp.statusText);}
    const data=await resp.json();
    _jobId=data.job_id;
    pbar.style.display='block';
    let msg='Üretim başladı...';
    if(speech) msg+=' (ses + dudak senkronu dahil)';
    status.textContent=msg;
    _pollStatus(btn,status,result,enhancedEl,pbar,pfill);
  }catch(e){
    status.textContent='Hata: '+e.message;
    btn.disabled=false;
  }
}
function _pollStatus(btn,status,result,enhancedEl,pbar,pfill){
  _pollTimer=setInterval(async()=>{
    try{
      const resp=await fetch('/status/'+_jobId);
      if(!resp.ok){
        clearInterval(_pollTimer);_pollTimer=null;
        status.textContent='Durum sorgulanamadi ('+resp.status+')';
        btn.disabled=false;
        return;
      }
      const data=await resp.json();
      pfill.style.width=data.progress+'%';
      status.textContent=(data.stage||'...')+(data.elapsed?' — '+data.elapsed+'s geçti':'');
      if(data.status==='done'){
        clearInterval(_pollTimer);_pollTimer=null;
        pfill.style.width='100%';
        const lipsyncWarn=data.lipsync_warning||'';
        status.textContent='Hazır! ('+data.elapsed+' sn)'+(lipsyncWarn?' ⚠️ Ses eklendi — '+lipsyncWarn:'');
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
            enhancedEl.textContent='✨ Kullanılan prompt: '+ep;
            enhancedEl.style.display='block';
          }
          result.style.display='block';
          btn.disabled=false;
        }).catch(e=>{
          status.textContent='Video indirme hatası: '+e.message;
          btn.disabled=false;
        });
      }else if(data.status==='error'){
        clearInterval(_pollTimer);_pollTimer=null;
        status.textContent='Hata: '+data.error;
        btn.disabled=false;
      }
    }catch(e){
      clearInterval(_pollTimer);_pollTimer=null;
      status.textContent='Ağ hatası: '+e.message;
      btn.disabled=false;
    }
  },3000);
}
</script>
</body>
</html>"""
