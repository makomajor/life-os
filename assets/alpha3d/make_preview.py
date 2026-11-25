"""Bundle the actual WebGL renderer and GLB into a local, offline QA page."""
from pathlib import Path
import base64

root = Path(__file__).resolve().parent
renderer = (root / 'alpha-avatar3d.js').read_text()
model = base64.b64encode((root / 'alpha-avatar.glb').read_bytes()).decode()
html = '''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ALPHA — 3D asset QA</title><style>
*{box-sizing:border-box}body{margin:0;padding:24px;background:#030906;color:#c7ddcd;font:15px/1.5 system-ui}main{max-width:1440px;margin:auto}h1{font-size:22px;margin:0 0 8px}p{margin:8px 0 18px;color:#91ae9b}.views{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.card{border:1px solid #20452e;border-radius:10px;overflow:hidden;background:#06110a}.card h2{font-size:13px;padding:10px 16px;margin:0;letter-spacing:.12em}canvas{width:100%;height:520px;display:block}button{background:#0b2113;color:#d6e6d9;border:1px solid #31563b;padding:9px 14px;margin:12px 6px 0 0;cursor:pointer}#status{color:#83b691}button:focus-visible{outline:2px solid #a6e0ae}@media(max-width:700px){.views{grid-template-columns:1fr}canvas{height:460px}}
</style><main><h1>ALPHA / Настоящая low-poly геометрия</h1><p id="status">Загрузка GLB…</p>
<div class="views"><section class="card"><h2>СПЕРЕДИ</h2><canvas id="front" aria-label="ALPHA спереди"></canvas></section><section class="card"><h2>СБОКУ</h2><canvas id="side" aria-label="ALPHA сбоку"></canvas></section><section class="card"><h2>СЗАДИ</h2><canvas id="back" aria-label="ALPHA сзади"></canvas></section></div>
<button id="turn">Повернуть на 45°</button><button id="zoom">Приблизить</button><button id="reset">Исходные виды</button>
<p>Один кадр на действие. Без анимации, внешних библиотек и сетевых ресурсов.</p></main><script>'''+renderer+'''</script><script>
const uri="data:application/octet-stream;base64,'''+model+'''";
const viewers=['front','side','back'].map(id=>AlphaAvatar3D.create(document.getElementById(id),{url:uri}));
window.previewViewers=viewers;
Promise.all(viewers.map(v=>v.ready)).then(()=>{viewers[1].rotate(-Math.PI/2,0);viewers[2].rotate(Math.PI,0);document.getElementById('status').textContent='GLB загружен: три настоящих ракурса одной модели';window.previewReady=true;}).catch(e=>{document.getElementById('status').textContent=e.message;window.previewError=e.message;});
document.getElementById('turn').onclick=()=>viewers.forEach(v=>v.rotate(Math.PI/4,0));
document.getElementById('zoom').onclick=()=>viewers.forEach(v=>v.zoom(.13));
document.getElementById('reset').onclick=()=>{viewers.forEach(v=>v.reset());viewers[1].rotate(-Math.PI/2,0);viewers[2].rotate(Math.PI,0);};
window.addEventListener('resize',()=>viewers.forEach(v=>v.resize()));
window.addEventListener('pagehide',()=>viewers.forEach(v=>v.destroy()),{once:true});
</script></html>'''
(root / 'preview.html').write_text(html)
print(root / 'preview.html')
