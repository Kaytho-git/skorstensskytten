#!/usr/bin/env python3
"""Provar spelet i ett osynligt fönster (QtWebEngine).

1. Kollar att varje takt i sången är sex åttondelar.
2. Letar fram ett skott som träffar för vart och ett av husen i flera byar.
3. Spelar igenom en hel by med de skotten och kollar protokollet.
4. Sparar skärmbilder i mappen som anges.

Körs i tre delar som kan gå samtidigt:
  tools/prova.py banor
  tools/prova.py barnbanor
  tools/prova.py spel <mapp för bilder>
"""
import json, os, sys
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QEventLoop, QPoint, Qt, QTimer, QUrl
from PySide6.QtTest import QTest
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

del_ = sys.argv[1] if len(sys.argv) > 1 else "spel"
ut = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/skytten"); ut.mkdir(parents=True, exist_ok=True)
app = QApplication(sys.argv[:1]); fel = []

class Sida(QWebEnginePage):
    def javaScriptConsoleMessage(self, niva, text, rad, kalla):
        print("konsol:", rad, text)
        if niva == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel: fel.append(text)

v = QWebEngineView(); v.setPage(Sida(v)); v.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False); v.resize(1280, 720); v.show()

def vanta(ms):
    l = QEventLoop(); QTimer.singleShot(ms, l.quit); l.exec()
def js(kod):
    l = QEventLoop(); svar = []
    v.page().runJavaScript("JSON.stringify((()=>{" + kod + "})())", lambda r: (svar.append(r), l.quit()))
    l.exec(); return json.loads(svar[0]) if svar[0] else None
def bild(namn): vanta(250); v.grab().save(str(ut / f"{namn}.png"))

v.load(QUrl.fromLocalFile(str(Path(__file__).resolve().parent.parent / "index.html"))); vanta(1500)

assert js("return SKYTTEN.TAKT.length===24&&SKYTTEN.TAKT.every(t=>t.reduce((a,n)=>a+n[1],0)===6)"), "takterna"

LETA = """
window.leta=(by,i)=>{const K=SKYTTEN,u=by.hus[i];let b=null,antal=0;
 for(let v=-1.35;v<.1;v+=.03)for(let k=.2;k<=1;k+=.01){const p={x:u.bx+20,y:u.by-34,vx:Math.cos(v)*k*K.VMAX,vy:Math.sin(v)*k*K.VMAX},s=[p.vx,p.vy];let r='';
  for(let n=0;n<1200&&!r;n++)r=K.steg(p,by,u);for(const q of by.gubbar)q.traff=0;
  if(r==='mal'){antal++;if(!b||p.d<b.d)b={d:p.d,s}}}
 return b&&{...b,antal}};"""
js(LETA + "return 1")
for barn in {"banor": ["false"], "barnbanor": ["true"]}.get(del_, []):
    r = js("const ut=[];for(let f=0;f<8;f++){const by=SKYTTEN.byggBy('prov'+f,%s);for(let i=0;i<24;i++){const b=leta(by,i);ut.push(b?b.antal:0)}}return ut" % barn)
    print("barnläge" if barn == "true" else "vanligt", "– träffande skott per hus: minst", min(r), "median", sorted(r)[len(r)//2], "omöjliga", r.count(0))
    if 0 in r: fel.append(f"omöjliga hus, barn={barn}: {[(i//24, i%24) for i, n in enumerate(r) if not n]}")

def klart():
    print("FEL:" if fel else "Allt gick bra.", *fel, sep="\n  ", flush=True); os._exit(bool(fel))
if del_ != "spel": klart()

bild("start")
# Riktig mus: starta med knappen, dra bakåt och släpp. Ljudet ska gå under tiden.
js("document.getElementById('dagens').click()"); vanta(3000)
duk = v.focusProxy(); QTest.mousePress(duk, Qt.LeftButton, pos=QPoint(600, 300))
for n in range(1, 11): QTest.mouseMove(duk, QPoint(600 - 12 * n, 300 + 6 * n)); vanta(20)
sikte = js("return SKYTTEN.S.sikte"); QTest.mouseRelease(duk, Qt.LeftButton, pos=QPoint(480, 360)); vanta(150)
lage = js("return [SKYTTEN.S.lage,SKYTTEN.L.ctx&&SKYTTEN.L.ctx.state,SKYTTEN.L.takt]"); print("mus:", sikte, lage)
if not sikte or sikte["vx"] <= 0 or sikte["vy"] >= 0 or lage[0] != "flyg": fel.append("musen skjuter inte")
if lage[1] != "running" or lage[2] < 1: fel.append("musiken går inte")
# Hela spelet, snabbspolat genom spelets egen uppdatering
r = js("""const K=SKYTTEN,S=K.S;K.borja('prov1',false);const logg=[];let varv=0;
 while(S.pilar.length<24&&varv++<90000){if(S.lage==='sikta'){const u=S.by.hus[S.i];S.gt=0;S.bal.y=u.by;const b=leta(S.by,S.i);
   if(S.i===2&&!S.miss)K.skjut(900,-100);else K.skjut(b.s[0],b.s[1])}K.uppdatera(1/60)}
 return S.pilar""")
print("protokoll:", [("X" if p["x"] else p["p"]) for p in r])
if len(r) != 24: fel.append(f"spelet tog slut vid {len(r)}")
js("for(let i=0;i<60*8&&SKYTTEN.S.lage!=='final';i++)SKYTTEN.uppdatera(1/60);for(let i=0;i<60*22;i++)SKYTTEN.uppdatera(1/60)"); bild("final")
# Finalen följer ljudets klocka: flytta starten bakåt i stället för att vänta 45 sekunder
js("if(SKYTTEN.S.finalStart!=null)SKYTTEN.S.finalStart-=60;for(let i=0;i<60*40&&SKYTTEN.S.lage!=='slut';i++)SKYTTEN.uppdatera(1/60)"); bild("protokoll")
if js("return SKYTTEN.S.lage") != "slut": fel.append("protokollet kom aldrig")

def visa(hus, namn, barn="false"):
    js("SKYTTEN.borja('prov1',%s,{pilar:Array.from({length:%d},(_,i)=>({p:9,x:i%%5==0})),miss:0});for(let i=0;i<150;i++)SKYTTEN.uppdatera(1/60);const b=leta(SKYTTEN.S.by,%d);SKYTTEN.S.sikte={vx:b.s[0],vy:b.s[1],k:.7}" % (barn, hus, hus)); bild(namn)
for h, n in ((0, "hus01"), (8, "kvarn"), (11, "kyrka"), (17, "fyr"), (18, "uggla"), (20, "slott"), (23, "tomten")): visa(h, n)
v.resize(390, 780); vanta(400); visa(5, "mobil", "true")
js("document.getElementById('meny').click()"); bild("mobilstart")
klart()
