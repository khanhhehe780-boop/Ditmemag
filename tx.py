#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BAOKHANH TOOL - Flask app
- Serve index.html (nhúng trong code)
- Proxy API tele68.com (tránh CORS)
- Chạy được trên Termux & Render
"""

import os
import requests
from flask import Flask, Response, jsonify, request

app = Flask(__name__)

# ============ CẤU HÌNH ============
TARGET_API = "https://wtxmd52.tele68.com/v1/txmd5/sessions"
TIMEOUT = 10

# ============ HTML (nhúng) ============
INDEX_HTML = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>BAOKHANH</title>
<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box;user-select:none}
body{font-family:'Roboto',sans-serif;background:#000;overflow:hidden;height:100vh}
#game-frame{width:100vw;height:100vh;border:none;position:fixed;top:0;left:0;z-index:1;display:block}
#zukan-root{position:fixed;top:100px;left:20px;z-index:9999999;display:flex;align-items:center;touch-action:none;cursor:move}
.robot-icon{width:105px;height:auto;margin-right:-15px;z-index:10;filter:drop-shadow(0 0 5px rgba(255,255,255,.2))}
.frosted-panel{background:rgba(255,255,255,.15);backdrop-filter:blur(12px) saturate(150%);-webkit-backdrop-filter:blur(12px) saturate(150%);border:1px solid rgba(255,255,255,.3);border-radius:20px;padding:12px 25px 12px 30px;box-shadow:0 8px 32px rgba(0,0,0,.3);min-width:230px}
.text-row{color:#fff;font-size:17px;line-height:1.5;font-weight:500;text-shadow:1px 1px 2px rgba(0,0,0,.3)}
.label{opacity:.9}
.val{font-weight:700}
.title-row{color:#00f2ff;font-size:13px;font-weight:700;letter-spacing:1px;text-align:center;margin-bottom:8px;text-shadow:0 0 8px rgba(0,242,255,.6)}
.warn-row{color:#ffcc00;font-size:12px;font-style:italic;text-align:center;margin-top:8px;line-height:1.4;opacity:.9}
.reveal-anim{animation:revealPop .45s cubic-bezier(.175,.885,.32,1.275) both}
@keyframes revealPop{0%{opacity:0;transform:scale(.7)}100%{opacity:1;transform:scale(1)}}
</style>
</head>
<body>

<iframe id="game-frame" src="https://play.lc79v.vin/"></iframe>

<div id="zukan-root">
<img src="https://files.catbox.moe/u9pf9n.gif" class="robot-icon" alt="Bot">
<div class="frosted-panel">
<div class="title-row">⚡ Tools By Nguyễn Bảo Khanh ⚡</div>
<div id="info-rows">
<div class="text-row"><span class="label">#phiên : </span><span id="session-id" class="val">-------</span></div>
<div class="text-row"><span class="label">Dự Đoán : </span><span id="prediction-text" class="val">Đang quét...</span></div>
</div>
<div id="waiting-row" class="text-row" style="display:none"><span id="waiting-text" class="val">Đang phân tích</span></div>
<div class="warn-row">⚠️ Kết quả sẽ có tỉ lệ không đúng, đừng quá lạm dụng.</div>
</div>
</div>

<script>
const dragRoot=document.getElementById('zukan-root');
let isDragging=false,startX,startY,iX,iY;
dragRoot.onmousedown=dragRoot.ontouchstart=function(e){isDragging=true;const cx=e.touches?e.touches[0].clientX:e.clientX;const cy=e.touches?e.touches[0].clientY:e.clientY;startX=cx;startY=cy;iX=dragRoot.offsetLeft;iY=dragRoot.offsetTop;};
document.onmousemove=document.ontouchmove=function(e){if(!isDragging)return;const cx=e.touches?e.touches[0].clientX:e.clientX;const cy=e.touches?e.touches[0].clientY:e.clientY;dragRoot.style.left=(iX+(cx-startX))+'px';dragRoot.style.top=(iY+(cy-startY))+'px';};
document.onmouseup=document.ontouchend=()=>{isDragging=false;};

function buildRuns(r){if(!r.length)return[];const o=[];let c=r[0],n=1;for(let i=1;i<r.length;i++){if(r[i]===c)n++;else{o.push({val:c,len:n});c=r[i];n=1;}}o.push({val:c,len:n});return o;}
function currentRun(r){if(!r.length)return{val:null,len:0};const v=r[r.length-1];let n=1;for(let i=r.length-2;i>=0;i--){if(r[i]===v)n++;else break;}return{val:v,len:n};}
const flip=v=>v==='T'?'X':'T';

function cauBet(r){const c=currentRun(r);if(!c.val||c.len<2)return{pred:null,conf:0};if(c.len>=2&&c.len<=4)return{pred:c.val,conf:55+c.len*3};return{pred:null,conf:0};}
function cauBetDaiBe(r){const c=currentRun(r);if(!c.val)return{pred:null,conf:0};if(c.len>=8)return{pred:flip(c.val),conf:78};if(c.len>=6)return{pred:flip(c.val),conf:70};if(c.len>=5)return{pred:flip(c.val),conf:63};return{pred:null,conf:0};}
function cau11(r){const w=r.slice(-8);if(w.length<4)return{pred:null,conf:0};const a=w.every((v,i)=>i===0||v!==w[i-1]);if(a)return{pred:flip(w[w.length-1]),conf:76};return{pred:null,conf:0};}
function cau22(r){const runs=buildRuns(r);if(runs.length<4)return{pred:null,conf:0};const l=runs.slice(-4);const a=l.every((x,i)=>i===0||x.val!==l[i-1].val);if(l.every(x=>x.len===2)&&a){const lr=runs[runs.length-1];return{pred:lr.len>=2?flip(lr.val):lr.val,conf:70};}return{pred:null,conf:0};}
function cau33(r){const runs=buildRuns(r);if(runs.length<4)return{pred:null,conf:0};const l=runs.slice(-4);const a=l.every((x,i)=>i===0||x.val!==l[i-1].val);if(l.every(x=>x.len===3)&&a){const lr=runs[runs.length-1];return{pred:lr.len>=3?flip(lr.val):lr.val,conf:67};}return{pred:null,conf:0};}
function cau12(r){const runs=buildRuns(r);if(runs.length<5)return{pred:null,conf:0};const l=runs.slice(-5);const lens=l.map(x=>x.len);const a=l.every((x,i)=>i===0||x.val!==l[i-1].val);if(!a)return{pred:null,conf:0};const p1=[1,2,1,2,1].join(),p2=[2,1,2,1,2].join();if(lens.join()===p1||lens.join()===p2){const lr=runs[runs.length-1];const e=lens[lens.length-2]===1?2:1;return{pred:lr.len>=e?flip(lr.val):lr.val,conf:65};}return{pred:null,conf:0};}
function cau21(r){const runs=buildRuns(r);if(runs.length<5)return{pred:null,conf:0};const l=runs.slice(-5);const lens=l.map(x=>x.len);const a=l.every((x,i)=>i===0||x.val!==l[i-1].val);if(!a)return{pred:null,conf:0};const p1=[2,1,2,1,2].join(),p2=[1,2,1,2,1].join();if(lens.join()===p1||lens.join()===p2){const lr=runs[runs.length-1];const e=lens[lens.length-2]===2?1:2;return{pred:lr.len>=e?flip(lr.val):lr.val,conf:65};}return{pred:null,conf:0};}
function cau31(r){const runs=buildRuns(r);if(runs.length<5)return{pred:null,conf:0};const l=runs.slice(-5);const lens=l.map(x=>x.len);const a=l.every((x,i)=>i===0||x.val!==l[i-1].val);if(!a)return{pred:null,conf:0};const p1=[3,1,3,1,3].join(),p2=[1,3,1,3,1].join();if(lens.join()===p1||lens.join()===p2){const lr=runs[runs.length-1];const e=lens[lens.length-2]===3?1:3;return{pred:lr.len>=e?flip(lr.val):lr.val,conf:64};}return{pred:null,conf:0};}
function cau13(r){const runs=buildRuns(r);if(runs.length<5)return{pred:null,conf:0};const l=runs.slice(-5);const lens=l.map(x=>x.len);const a=l.every((x,i)=>i===0||x.val!==l[i-1].val);if(!a)return{pred:null,conf:0};const p1=[1,3,1,3,1].join(),p2=[3,1,3,1,3].join();if(lens.join()===p1||lens.join()===p2){const lr=runs[runs.length-1];const e=lens[lens.length-2]===1?3:1;return{pred:lr.len>=e?flip(lr.val):lr.val,conf:63};}return{pred:null,conf:0};}
function cau23(r){const runs=buildRuns(r);if(runs.length<5)return{pred:null,conf:0};const l=runs.slice(-5);const lens=l.map(x=>x.len);const a=l.every((x,i)=>i===0||x.val!==l[i-1].val);if(!a)return{pred:null,conf:0};const p1=[2,3,2,3,2].join(),p2=[3,2,3,2,3].join();if(lens.join()===p1||lens.join()===p2){const lr=runs[runs.length-1];const e=lens[lens.length-2]===2?3:2;return{pred:lr.len>=e?flip(lr.val):lr.val,conf:63};}return{pred:null,conf:0};}
function cauDaoChieu(r){const runs=buildRuns(r);if(runs.length<6)return{pred:null,conf:0};const l=runs.slice(-6);const p=l.slice(0,3),c=l.slice(3);const pa=p.reduce((s,x)=>s+x.len,0)/3;const ca=c.reduce((s,x)=>s+x.len,0)/3;if(pa>=3&&ca<=1.5)return{pred:flip(runs[runs.length-1].val),conf:62};return{pred:null,conf:0};}
function markov2(r){if(r.length<8)return{pred:null,conf:0};const m={};for(let i=0;i<r.length-2;i++){const k=r[i]+r[i+1];if(!m[k])m[k]={T:0,X:0};m[k][r[i+2]]++;}const n=r.length;const k=r[n-2]+r[n-1];const e=m[k];if(!e)return{pred:null,conf:0};const t=e.T+e.X;if(!t)return{pred:null,conf:0};const pred=e.T>=e.X?'T':'X';return{pred,conf:Math.round(100*Math.max(e.T,e.X)/t)};}
function markov1(r){if(r.length<5)return{pred:null,conf:0};const tr={TT:0,TX:0,XT:0,XX:0};for(let i=0;i<r.length-1;i++)tr[r[i]+r[i+1]]++;const last=r[r.length-1];const tT=last==='T'?tr.TT:tr.XT;const tX=last==='T'?tr.TX:tr.XX;const t=tT+tX;if(!t)return{pred:null,conf:0};return{pred:tT>=tX?'T':'X',conf:Math.round(100*Math.max(tT,tX)/t)};}
function cauChuKy(r){if(r.length<10)return{pred:null,conf:0};const n=r.length;for(let p=2;p<=10;p++){if(n<p*3)continue;const c=Math.min(p*3,n-p);let h=0;for(let i=0;i<c;i++)if(r[n-1-i]===r[n-1-i-p])h++;if(h/c>=0.82)return{pred:r[n-p],conf:68+Math.round(p/2)};}return{pred:null,conf:0};}
function cauMatCanBang(r){const w=r.slice(-15);if(w.length<10)return{pred:null,conf:0};const t=w.filter(x=>x==='T').length;const rt=t/w.length;if(rt>=0.73)return{pred:'X',conf:68};if(rt<=0.27)return{pred:'T',conf:68};return{pred:null,conf:0};}
function cauMomentum(r){const w=r.slice(-10);if(w.length<5)return{pred:null,conf:0};let tS=0,xS=0;w.forEach((x,i)=>{const wt=(i+1)/w.length;x==='T'?tS+=wt:xS+=wt;});const tot=tS+xS;const pred=tS>=xS?'T':'X';return{pred,conf:Math.min(Math.round(54+42*Math.abs(tS-xS)/tot),73)};}
function cauStreakVsAvg(r){const runs=buildRuns(r);if(runs.length<5)return{pred:null,conf:0};const lr=runs[runs.length-1];const h=runs.slice(0,-1).filter(x=>x.val===lr.val);if(!h.length)return{pred:null,conf:0};const avg=h.reduce((s,x)=>s+x.len,0)/h.length;return lr.len>=avg?{pred:flip(lr.val),conf:64}:{pred:lr.val,conf:57};}
function cauGuong(r){if(r.length<12)return{pred:null,conf:0};const w=r.slice(-12);let m=0;for(let i=0;i<6;i++)if(w[i]!==w[11-i])m++;if(m<=1){const idx=11-(r.length%12);if(idx>=0&&idx<12)return{pred:w[idx],conf:61};}return{pred:null,conf:0};}
function cauNhip4(r){if(r.length<12)return{pred:null,conf:0};const n=r.length;let h=0;for(let i=0;i<8;i++)if(r[n-1-i]===r[n-5-i])h++;if(h>=6)return{pred:r[n-4],conf:66};return{pred:null,conf:0};}
function cauDoiNghich(r){const w=r.slice(-10);if(w.length<8)return{pred:null,conf:0};const a=w.every((v,i)=>i===0||v!==w[i-1]);if(a&&w.length>=8)return{pred:w[w.length-1],conf:60};return{pred:null,conf:0};}

function ensemblePredict(results){
    if(results.length<3){const cr=currentRun(results);return{prediction:cr.val||'T'};}
    const methods=[
        {weight:1.8,...markov2(results)},{weight:1.6,...markov1(results)},
        {weight:1.5,...cauChuKy(results)},{weight:1.4,...cau11(results)},
        {weight:1.4,...cau22(results)},{weight:1.3,...cau33(results)},
        {weight:1.3,...cauBetDaiBe(results)},{weight:1.2,...cau12(results)},
        {weight:1.2,...cau21(results)},{weight:1.2,...cau31(results)},
        {weight:1.2,...cau13(results)},{weight:1.1,...cau23(results)},
        {weight:1.1,...cauStreakVsAvg(results)},{weight:1.1,...cauNhip4(results)},
        {weight:1.0,...cauMatCanBang(results)},{weight:1.0,...cauMomentum(results)},
        {weight:0.9,...cauDaoChieu(results)},{weight:0.9,...cauGuong(results)},
        {weight:0.8,...cauBet(results)},{weight:0.7,...cauDoiNghich(results)},
    ];
    let tS=0,xS=0;
    for(const m of methods){if(!m.pred||m.conf<50)continue;const s=m.conf*m.weight;m.pred==='T'?tS+=s:xS+=s;}
    if(tS===0&&xS===0){const cr=currentRun(results);return{prediction:cr.val||'T'};}
    return{prediction:tS>=xS?'T':'X'};
}

const sessionEl=document.getElementById('session-id'),predictEl=document.getElementById('prediction-text'),infoRows=document.getElementById('info-rows'),waitingRow=document.getElementById('waiting-row'),waitingTxt=document.getElementById('waiting-text');
let lastSessionId=null,pendingPred=null,revealTimer=null,dotTimer=null,isWaiting=false;
function showWaiting(){isWaiting=true;infoRows.style.display='none';waitingRow.style.display='block';if(dotTimer)clearInterval(dotTimer);let d=0;waitingTxt.textContent='Đang phân tích';dotTimer=setInterval(()=>{d=(d+1)%4;waitingTxt.textContent='Đang phân tích'+'.'.repeat(d);},420);}
function revealPrediction(pred,sessId){isWaiting=false;if(dotTimer){clearInterval(dotTimer);dotTimer=null;}waitingRow.style.display='none';infoRows.style.display='block';sessionEl.textContent=sessId;predictEl.className='val';void predictEl.offsetWidth;predictEl.classList.add('reveal-anim');predictEl.textContent=pred==='T'?'TÀI':'XỈU';}

// Dùng proxy nội bộ để tránh CORS
const API_URL='/api/sessions';
async function updateRobot(){
    try{
        const res=await fetch(`${API_URL}?_=${Date.now()}`,{cache:'no-store'});
        if(!res.ok)throw new Error('HTTP '+res.status);
        const data=await res.json();
        if(!data.list||!data.list.length)throw new Error('empty');
        const sorted=[...data.list].sort((a,b)=>Number(a.id)-Number(b.id));
        const results=sorted.map(s=>Number(s.point)>10?'X':'T');
        const nextSessId=Number(data.list[0].id)+1;
        if(isNaN(nextSessId))return;
        if(nextSessId!==lastSessionId){
            lastSessionId=nextSessId;
            const {prediction}=ensemblePredict(results);
            pendingPred=prediction;
            if(revealTimer){clearTimeout(revealTimer);revealTimer=null;}
            showWaiting();
            const delay=8000+Math.random()*2000;
            revealTimer=setTimeout(()=>revealPrediction(pendingPred,nextSessId),delay);
        }
    }catch(e){
        if(!isWaiting&&!lastSessionId){predictEl.className='val';predictEl.textContent='Lỗi kết nối';}
    }
}
setInterval(updateRobot,3500);
updateRobot();
document.oncontextmenu=e=>e.preventDefault();
</script>
</body>
</html>
"""

# ============ ROUTES ============
@app.route("/")
def index():
    return Response(INDEX_HTML, mimetype="text/html; charset=utf-8")

@app.route("/api/sessions")
def api_sessions():
    """Proxy sang tele68.com để tránh CORS."""
    try:
        r = requests.get(
            TARGET_API,
            params={"_": request.args.get("_", "")},
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
            timeout=TIMEOUT,
        )
        return Response(
            r.content,
            status=r.status_code,
            mimetype="application/json",
            headers={"Access-Control-Allow-Origin": "*"},
        )
    except Exception as e:
        return jsonify({"error": str(e), "list": []}), 502

@app.route("/health")
def health():
    return jsonify({"status": "ok"})

# ============ MAIN ============
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"🚀 BAOKHANH tool chạy tại http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)