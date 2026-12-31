"""HTML/CSS/JS frontend bundle for the cs2cam Release WebUI Studio (stdlib-only, zero CDN).

Visual system grounded in dsh-guizang-design v0.1.4 (op7418/dsh-guizang-design):
- Magazine editorial themes (midnight-ink default for cinematic CS2 dark room, ink-classic,
  indigo-porcelain, forest-ink, kraft-paper, dune)
- Swiss international themes (ikb, safety-orange) with crisp 0px geometry and hairline grids
- Typography hierarchy, bracket eyebrows, numbered section rules, tabular-nums, editorial motion
- Humanizer-zh copywriting (natural, concise, zero boilerplate AI phrasing)
- Product-grade craft: zero decorative gradients/glow, unified 24x24 SVG line icons,
  scrollbar-gutter stability, 5-step type scale, right-aligned tabular numerals,
  precision live-only status dots, unified accessible .toggle switches
"""
from __future__ import annotations

STUDIO_HTML = r"""<!doctype html>
<html lang="zh-CN" data-theme="midnight-ink" data-family="magazine">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CS2 INSIGHT Studio · Release1.0.0</title>
<style>
/* ===== Guizang Design System Tokens (from dsh-guizang-design v0.1.4) ===== */
:root{
  --font-display:'Source Serif 4','Noto Serif SC','Source Han Serif SC','Songti SC','STSong',Georgia,serif;
  --font-serif:'Source Serif 4','Noto Serif SC','Source Han Serif SC','Songti SC','STSong',Georgia,serif;
  --font-sans:'Geist','DM Sans','PingFang SC','Hiragino Sans GB','Noto Sans SC','Microsoft YaHei UI',system-ui,sans-serif;
  --fs-xs:12px;--fs-sm:13px;--fs-base:14px;--fs-lg:16px;--fs-xl:20px;
  --font-mono:'IBM Plex Mono','JetBrains Mono','PingFang SC','Microsoft YaHei UI','Noto Sans SC',ui-monospace,'SF Mono',Consolas,Menlo,monospace;
  --sp-1:2px;--sp-2:4px;--sp-3:8px;--sp-4:12px;--sp-5:16px;--sp-6:24px;--sp-7:32px;--sp-8:40px;--sp-9:48px;--sp-10:64px;
  --r-ui:3px;--r-btn:3px;--r-pill:999px;
  --fw-head:500;--ls-head:.02em;--ff-head:var(--font-serif);
  --ease-standard:cubic-bezier(.2,0,.38,.9);
  --ease-editorial:cubic-bezier(.22,1,.36,1);
  --dur-fast:110ms;--dur-mod:180ms;--dur-slow:340ms;
  --ok:#4aa87a;--warn:#d4a04a;--bad:#d46a5a;
}
[data-family="swiss"]{
  --r-ui:0px;--r-btn:0px;--r-pill:0px;
  --fw-head:300;--ls-head:-.025em;--ff-head:var(--font-sans);
  --font-mono:'JetBrains Mono','IBM Plex Mono','PingFang SC','Microsoft YaHei UI','Noto Sans SC',ui-monospace,Consolas,monospace;
}
/* Magazine · 午夜墨（默认，电影感暗室） */
[data-theme="midnight-ink"]{
  --paper:#0e0d0c;--paper-2:#171412;--surface:#1c1916;--ink:#ece2cf;--muted:#9a8c75;
  --accent:#d4a04a;--accent-soft:rgba(212,160,74,.14);--accent-on:#0e0d0c;--accent-ink:#e0ab56;
  --text-primary:#ece2cf;--text-body:#d5ccbb;--text-secondary:#b9b2a3;--text-helper:#9a8c75;
  --line-strong:#67635b;--line:#373430;--line-subtle:#25221f;
  --ok:#63b98c;--warn:#e0ab56;--bad:#e07868;--radar-other:#d96f5f;
  color-scheme:dark;
}
/* Magazine · 墨水经典 */
[data-theme="ink-classic"]{
  --paper:#f1efea;--paper-2:#e8e5de;--surface:#f7f5f0;--ink:#0a0a0b;--muted:#68625a;
  --accent:#1a1a1a;--accent-soft:rgba(17,17,17,.08);--accent-on:#f1efea;--accent-ink:#111111;
  --text-primary:#0a0a0b;--text-body:#2c2b2c;--text-secondary:#404040;--text-helper:#68625a;
  --line-strong:#7e7d7b;--line:#b7b5b2;--line-subtle:#d5d2cc;
  --ok:#226e4d;--warn:#8a5a12;--bad:#a3372b;--radar-other:#b54434;
  color-scheme:light;
}
/* Magazine · 靛蓝瓷 */
[data-theme="indigo-porcelain"]{
  --paper:#f1f3f5;--paper-2:#e4e8ec;--surface:#f7f9fa;--ink:#0a1f3d;--muted:#5f6d78;
  --accent:#315d93;--accent-soft:rgba(49,93,147,.11);--accent-on:#f1f3f5;--accent-ink:#244875;
  --text-primary:#0a1f3d;--text-body:#2e415c;--text-secondary:#43546d;--text-helper:#5f6d78;
  --line-strong:#808d9e;--line:#b8c0ca;--line-subtle:#d2d7dd;
  --ok:#246a52;--warn:#8d5a16;--bad:#a93c32;--radar-other:#b9493d;
  color-scheme:light;
}
/* Magazine · 森林墨 */
[data-theme="forest-ink"]{
  --paper:#f5f1e8;--paper-2:#ece7da;--surface:#faf7f0;--ink:#1a2e1f;--muted:#5d665d;
  --accent:#2e6b4f;--accent-soft:rgba(46,107,79,.11);--accent-on:#f5f1e8;--accent-ink:#22533c;
  --text-primary:#1a2e1f;--text-body:#3d4d3e;--text-secondary:#515f51;--text-helper:#5d665d;
  --line-strong:#8b9386;--line:#c0c2b7;--line-subtle:#d8d7cd;
  --ok:#2e6b4f;--warn:#8d5e14;--bad:#a13a2e;--radar-other:#b5493a;
  color-scheme:light;
}
/* Magazine · 牛皮纸 */
[data-theme="kraft-paper"]{
  --paper:#eedfc7;--paper-2:#e0d0b6;--surface:#f5ead8;--ink:#2a1e13;--muted:#755f49;
  --accent:#9b5a2e;--accent-soft:rgba(155,90,46,.14);--accent-on:#eedfc7;--accent-ink:#804212;
  --text-primary:#2a1e13;--text-body:#493c2f;--text-secondary:#5b4e3f;--text-helper:#755f49;
  --line-strong:#8f816f;--line:#bfb09b;--line-subtle:#d4c5af;
  --ok:#2f6845;--warn:#804212;--bad:#9b3528;--radar-other:#ab3f2e;
  color-scheme:light;
}
/* Magazine · 沙丘 */
[data-theme="dune"]{
  --paper:#f0e6d2;--paper-2:#e3d7bf;--surface:#f6efe0;--ink:#1f1a14;--muted:#6f6557;
  --accent:#8f7650;--accent-soft:rgba(143,118,80,.14);--accent-on:#f0e6d2;--accent-ink:#705833;
  --text-primary:#1f1a14;--text-body:#3e362c;--text-secondary:#52483c;--text-helper:#6f6557;
  --line-strong:#8b8173;--line:#c2b7a5;--line-subtle:#d7ceb9;
  --ok:#2f6845;--warn:#705833;--bad:#9a3b2e;--radar-other:#aa4535;
  color-scheme:light;
}
/* Swiss · 克莱因蓝 */
[data-theme="ikb"]{
  --paper:#fafaf8;--paper-2:#f0f0ee;--surface:#fafaf8;--ink:#0a0a0a;--muted:#666666;
  --accent:#002FA7;--accent-soft:rgba(0,47,167,.09);--accent-on:#fafaf8;--accent-ink:#002FA7;
  --text-primary:#0a0a0a;--text-body:#252524;--text-secondary:#525252;--text-helper:#737373;
  --line-strong:#8f8f8f;--line:#d4d4d2;--line-subtle:#e2e2df;
  --ok:#166534;--warn:#a16207;--bad:#b91c1c;--radar-other:#dc2626;
  color-scheme:light;
}
/* Swiss · 安全橙 */
[data-theme="safety-orange"]{
  --paper:#fafaf8;--paper-2:#f0f0ee;--surface:#fafaf8;--ink:#0a0a0a;--muted:#666666;
  --accent:#FF6B35;--accent-soft:rgba(255,107,53,.11);--accent-on:#0a0a0a;--accent-ink:#c2410c;
  --text-primary:#0a0a0a;--text-body:#252524;--text-secondary:#525252;--text-helper:#737373;
  --line-strong:#8f8f8f;--line:#d4d4d2;--line-subtle:#e2e2df;
  --ok:#166534;--warn:#b45309;--bad:#b91c1c;--radar-other:#dc2626;
  color-scheme:light;
}

*{box-sizing:border-box}
html{scrollbar-gutter:stable}html,body{margin:0;padding:0;height:100%}
body{
  background:var(--paper-2);
  color:var(--text-primary);
  font:14px/1.62 var(--font-sans);
  overflow:hidden;
  -webkit-font-smoothing:antialiased;
  font-variant-numeric:tabular-nums;
}
code,pre,.mono{font-family:var(--font-mono)}
.mono{font-size:var(--fs-xs);letter-spacing:.08em;text-transform:uppercase;color:var(--text-helper)}
em,i{font-style:normal} /* 中文不使用伪斜体（Guizang design-rules v0.17） */
a{color:inherit}

/* ===== Shell Grid ===== */
.shell{position:fixed;inset:0;width:100vw;height:100vh;overflow:hidden;display:grid;grid-template-columns:236px minmax(0,1fr) 336px;transition:grid-template-columns var(--dur-mod) var(--ease-standard)}
.shell.chat-collapsed{grid-template-columns:236px minmax(0,1fr) 0px}
.shell.chat-collapsed .chat{border-left:0;overflow:hidden;visibility:hidden}

/* ===== Left Navigation Rail ===== */
.rail{
  background:var(--paper);
  border-right:1px solid var(--line-subtle);
  display:flex;flex-direction:column;
  padding:20px 14px 14px;
  overflow-y:auto;
}
.brand{display:flex;align-items:center;gap:11px;padding:0 6px 14px;border-bottom:1px solid var(--line);margin-bottom:14px}
.brand-mark{
  width:24px;height:24px;flex:none;display:grid;grid-template-columns:1fr 1fr;gap:2px;
}
.brand-mark span:nth-child(1){background:var(--accent)}
.brand-mark span:nth-child(2){background:var(--ink)}
.brand-mark span:nth-child(3){background:var(--line-strong)}
.brand-mark span:nth-child(4){background:var(--accent);opacity:.45}
.brand .t{font-family:var(--ff-head);font-weight:600;font-size:var(--fs-lg);letter-spacing:.02em;line-height:1.15;color:var(--ink)}
.brand .sub{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper);margin-top:2px;letter-spacing:.06em}
.nav-group{font-family:var(--font-mono);font-size:var(--fs-xs);letter-spacing:.12em;text-transform:uppercase;color:var(--text-helper);padding:14px 8px 5px}
.nav-group:first-of-type{padding-top:2px}
.rail nav{display:flex;flex-direction:column;gap:2px}
.rail nav button{
  background:transparent;color:var(--text-secondary);
  border:1px solid transparent;border-radius:var(--r-btn);
  padding:8px 10px;text-align:left;cursor:pointer;
  font:500 13px/1.3 var(--font-sans);
  display:flex;align-items:center;justify-content:space-between;gap:8px;
  transition:background var(--dur-fast) var(--ease-standard),color var(--dur-fast) var(--ease-standard),border-color var(--dur-fast) var(--ease-standard);
}
.rail nav button:hover{background:var(--paper-2);color:var(--ink)}
.rail nav button.on{background:var(--ink);color:var(--paper);font-weight:600}
.rail nav button.on .nav-tag{color:var(--paper);opacity:.78}
.nav-tag{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper);letter-spacing:.05em}
.rail-foot{margin-top:auto;padding-top:12px;border-top:1px solid var(--line-subtle);display:flex;flex-direction:column;gap:10px}
.rail-foot label{font-family:var(--font-mono);font-size:var(--fs-xs);letter-spacing:.1em;text-transform:uppercase;color:var(--text-helper);display:block;margin-bottom:4px}
.swatches{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.sw{
  width:20px;height:20px;border:1px solid var(--line-strong);border-radius:var(--r-ui);
  cursor:pointer;padding:0;position:relative;transition:transform var(--dur-fast) var(--ease-standard);
}
.sw:hover{transform:translateY(-1px)}
.sw.on{outline:2px solid var(--ink);outline-offset:2px}
.sw-dot{position:absolute;right:2px;bottom:2px;width:6px;height:6px;border-radius:0}

/* ===== Main Column & Topbar ===== */
.main{display:flex;flex-direction:column;min-width:0;overflow:hidden;background:var(--paper-2)}
.topbar{
  display:flex;align-items:center;justify-content:space-between;gap:12px;
  padding:11px 24px;border-bottom:1px solid var(--line-subtle);
  background:var(--paper);flex:none;
}
.topbar-l{display:flex;align-items:center;gap:12px;min-width:0}
.topbar h1{margin:0;font-family:var(--ff-head);font-size:var(--fs-lg);font-weight:var(--fw-head);letter-spacing:var(--ls-head);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.badges{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.pill{
  display:inline-flex;align-items:center;gap:5px;
  padding:3px 9px;border-radius:var(--r-ui);
  font-family:var(--font-mono);font-size:var(--fs-xs);letter-spacing:.04em;
  background:var(--paper-2);color:var(--text-secondary);
  border:1px solid var(--line);white-space:nowrap;
}
.pill.ok{border-color:var(--ok);color:var(--ok);background:transparent}
.pill.warn{border-color:var(--warn);color:var(--accent-ink);background:var(--accent-soft)}
.pill.bad{border-color:var(--bad);color:var(--bad);background:transparent}
.pill.accent{border-color:var(--accent);color:var(--accent-ink);background:var(--accent-soft)}
.pill.solid{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.dot-live{width:7px;height:7px;border-radius:50%;background:var(--ok);display:none;flex:none}
.dot-live.busy,.dot-live.running{display:inline-block;background:var(--ok);animation:gzPulse 1.4s ease-in-out infinite}
@keyframes gzPulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.4;transform:scale(.78)}}
@keyframes gzReveal{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}

.stage{flex:1;overflow-y:auto;padding:24px 28px 64px;scroll-behavior:smooth}
.stage-inner{max-width:1120px;margin:0 auto;animation:gzReveal var(--dur-slow) var(--ease-editorial)}

/* ===== Editorial Typography & Bracket Eyebrow ===== */
.eyebrow{
  display:inline-block;position:relative;padding:2px 9px;
  font-family:var(--font-mono);font-size:var(--fs-xs);letter-spacing:.12em;text-transform:uppercase;
  color:var(--text-secondary);
}
.eyebrow::before,.eyebrow::after{content:'';position:absolute;top:0;bottom:0;width:5px;border:1px solid var(--ink)}
.eyebrow::before{left:0;border-right:0}
.eyebrow::after{right:0;border-left:0}
.hero{margin-bottom:24px;padding-bottom:18px;border-bottom:1px solid var(--line)}
.hero h2{margin:12px 0 8px;font-family:var(--ff-head);font-size:var(--fs-xl);font-weight:var(--fw-head);letter-spacing:var(--ls-head);line-height:1.22;color:var(--ink)}
.hero p{margin:0;color:var(--text-secondary);font-size:var(--fs-base);line-height:1.75;max-width:52em}
.hero-meta{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:14px}

/* Shared-hairline stat strip (Guizang gallery .stats) */
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border:1px solid var(--line-subtle);border-radius:var(--r-ui);background:var(--paper);margin-bottom:24px}
.stat{padding:16px 18px;border-left:1px solid var(--line-subtle)}
.stat:first-child{border-left:0}
.stat .k{font-family:var(--font-mono);font-size:var(--fs-xs);letter-spacing:.1em;text-transform:uppercase;color:var(--text-helper)}
.stat .v{margin-top:10px;font-family:var(--ff-head);font-size:var(--fs-xl);font-weight:var(--fw-head);line-height:1.05;color:var(--ink);font-variant-numeric:tabular-nums}
.stat .s{margin-top:5px;font-size:var(--fs-xs);color:var(--text-helper)}

/* Numbered editorial section header */
.sec-block{margin-top:30px;margin-bottom:10px}
.sec-block:first-child{margin-top:0}
.sec-head{
  display:flex;align-items:baseline;gap:14px;
  padding-bottom:10px;margin-bottom:16px;
  border-bottom:1px solid var(--line);
}
.sec-head .num{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--accent-ink);letter-spacing:.08em}
.sec-head h3{margin:0;font-family:var(--ff-head);font-size:var(--fs-lg);font-weight:600;letter-spacing:.01em;color:var(--ink)}
.sec-head .hint{margin-left:auto;font-size:var(--fs-xs);color:var(--text-helper)}

/* ===== Panels, Cards, Grid ===== */
.panel{background:var(--paper);border:1px solid var(--line-subtle);border-radius:var(--r-ui);padding:20px 22px;margin-bottom:20px}
.panel h2,.panel h3,.panel h4{margin:0 0 10px;font-family:var(--ff-head);font-weight:600;color:var(--ink)}
.panel h3{font-size:var(--fs-base)}
.card{background:var(--surface);border:1px solid transparent;border-radius:var(--r-ui);padding:14px 16px}
.card .k{font-family:var(--font-mono);font-size:var(--fs-xs);letter-spacing:.08em;text-transform:uppercase;color:var(--text-helper)}
.card .v{font-size:var(--fs-xl);font-weight:500;margin-top:4px;color:var(--ink)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin-bottom:14px}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.row-between{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.kv{display:flex;justify-content:space-between;gap:12px;padding:6px 0;border-bottom:1px dashed var(--line-subtle);font-size:var(--fs-sm)}
.kv:last-child{border-bottom:none}
.muted{color:var(--text-helper);font-size:var(--fs-xs);line-height:1.6}

/* ===== Forms & Buttons ===== */
select,input[type="text"],input[type="password"],input[type="url"],input[type="number"],input:not([type]),textarea{
  background:var(--paper-2);color:var(--text-primary);
  border:1px solid var(--line);border-radius:var(--r-btn);
  padding:8px 11px;font:13px/1.45 var(--font-sans);width:100%;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
select:focus,input:focus,textarea:focus{outline:none;border-color:var(--ink);background:var(--paper)}
textarea{resize:vertical;min-height:76px}
textarea.code-ed{font-family:var(--font-mono);font-size:var(--fs-xs);line-height:1.55}

/* ===== Global Settings Modal & Dual-API Cards ===== */
.api-pill-btn{
  display:inline-flex;align-items:center;gap:6px;cursor:pointer;
  font:500 12px/1 var(--font-mono);letter-spacing:.02em;
  padding:6px 11px;border-radius:var(--r-ui);
  border:1px solid var(--line-strong);background:var(--paper-2);color:var(--text-primary);
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard),color var(--dur-fast) var(--ease-standard);
}
.api-pill-btn:hover{border-color:var(--accent);color:var(--accent-ink);background:var(--accent-soft)}
.api-pill-btn.ok{border-color:rgba(99,185,140,.45);background:rgba(99,185,140,.10);color:var(--ok)}
.api-pill-btn.warn{border-color:var(--accent);background:var(--accent-soft);color:var(--accent-ink)}
.api-cfg-cta{
  display:inline-flex;align-items:center;gap:6px;cursor:pointer;min-height:32px;
  font:500 12px/1 var(--font-sans);padding:6px 12px;border-radius:var(--r-btn);
  border:1px solid var(--line-strong);background:var(--surface);color:var(--ink);
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.api-cfg-cta:hover{opacity:.88;}
.api-cfg-cta:active{transform:translateY(1px)}
.modal-backdrop{
  position:fixed;inset:0;z-index:90;display:none;
  background:rgba(10,9,8,.66);backdrop-filter:blur(3px);
  align-items:center;justify-content:center;padding:20px;
}
.modal-backdrop.open{display:flex;animation:rise var(--dur-mod) var(--ease-editorial)}
.modal-win{
  width:min(1080px,96vw);max-height:92vh;display:flex;flex-direction:column;
  background:var(--paper);border:1px solid var(--line-strong);border-radius:var(--r-ui);
  overflow:hidden;
}
.modal-head{
  padding:14px 20px;border-bottom:1px solid var(--line-subtle);
  display:flex;align-items:center;justify-content:space-between;gap:12px;background:var(--surface);
}
.modal-head h2{font-family:var(--ff-head);font-size:var(--fs-lg);font-weight:var(--fw-head);color:var(--ink)}
.modal-body{padding:18px 20px;overflow-y:auto;flex:1;display:flex;flex-direction:column;gap:14px}
.modal-foot{
  padding:12px 20px;border-top:1px solid var(--line-subtle);background:var(--surface);
  display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;
}
.combo-bar{
  display:flex;flex-wrap:wrap;gap:8px;align-items:center;
  padding:11px 13px;background:var(--accent-soft);
  border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:var(--r-ui);
}
.api-card{
  background:var(--surface);border:1px solid var(--line);border-radius:var(--r-ui);
  padding:14px 15px;display:flex;flex-direction:column;gap:10px;
}
.api-card.ready{border-color:rgba(99,185,140,.42)}
.api-card-head{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
.api-card-title{font-family:var(--ff-head);font-size:var(--fs-lg);font-weight:600;color:var(--ink)}
.api-role-bar{
  font-size:var(--fs-xs);color:var(--text-secondary);padding:6px 9px;
  background:var(--paper-2);border-left:2px solid var(--accent);line-height:1.5;
}
.preset-chips{display:flex;flex-wrap:wrap;gap:6px}
.preset-chip{
  display:inline-flex;align-items:center;gap:4px;cursor:pointer;
  padding:4px 8px;font:500 12px/1.2 var(--font-sans);
  background:var(--paper-2);color:var(--text-secondary);
  border:1px solid var(--line);border-radius:var(--r-ui);
  transition:border-color var(--dur-fast) var(--ease-standard),color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.preset-chip:hover,.preset-chip.on{border-color:var(--accent);color:var(--ink);background:var(--accent-soft)}
.preset-chip .ptag{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--accent-ink)}
.key-row{display:flex;gap:6px;align-items:center}
.key-row input{flex:1;min-width:0;font-family:var(--font-mono);font-size:var(--fs-xs)}
.probe-box{
  min-height:22px;padding:7px 9px;border-radius:var(--r-ui);
  border:1px dashed var(--line);background:var(--paper-2);
  font:12px/1.5 var(--font-mono);color:var(--text-helper);word-break:break-word;
}
.probe-box.ok{border-style:solid;border-color:rgba(99,185,140,.45);background:rgba(99,185,140,.08);color:var(--ok)}
.probe-box.bad{border-style:solid;border-color:rgba(217,111,95,.45);background:rgba(217,111,95,.09);color:var(--bad)}
.routing-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.routing-item{
  display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:9px 12px;background:var(--paper-2);border:1px solid transparent;border-radius:var(--r-ui);
}
.routing-item .rl{font-size:var(--fs-xs);font-weight:600;color:var(--text-primary)}
.routing-item .rd{font-size:var(--fs-xs);color:var(--text-helper)}
.routing-item select{width:170px;flex:none;padding:5px 8px;font-size:var(--fs-xs)}
.review-box{
  margin-top:12px;padding:11px 13px;border-radius:var(--r-ui);
  border:1px solid var(--line);background:var(--paper-2);font-size:var(--fs-xs);line-height:1.55;
}
.review-issue{padding:5px 0;border-bottom:1px dashed var(--line-subtle)}
.review-issue:last-child{border-bottom:none}

button.act,button.sec,button.ghost,button.danger,button.chip-btn{
  display:inline-flex;align-items:center;justify-content:center;gap:6px;
  cursor:pointer;border-radius:var(--r-btn);
  font:600 13px/1.2 var(--font-sans);
  transition:background var(--dur-fast) var(--ease-standard),color var(--dur-fast) var(--ease-standard),border-color var(--dur-fast) var(--ease-standard),transform var(--dur-fast) var(--ease-standard);
}
button.act:active,button.sec:active,button.ghost:active{transform:translateY(1px)}
button:disabled{opacity:.52;cursor:not-allowed}
button.act{background:var(--accent);color:var(--accent-on);border:1px solid var(--accent);padding:9px 16px}
button.act:hover:not(:disabled){opacity:.88;}
button.act.lg{padding:11px 22px;font-size:var(--fs-base)}
button.ink{
  display:inline-flex;align-items:center;justify-content:center;gap:6px;cursor:pointer;
  background:var(--ink);color:var(--paper);border:1px solid var(--ink);
  border-radius:var(--r-btn);padding:9px 16px;font:600 13px/1.2 var(--font-sans);
  transition:background var(--dur-fast) var(--ease-standard),color var(--dur-fast) var(--ease-standard),border-color var(--dur-fast) var(--ease-standard);
}
button.ink:hover:not(:disabled){background:var(--accent);border-color:var(--accent);color:var(--accent-on)}
button.ink.lg{padding:11px 22px;font-size:var(--fs-base)}
button.sec{background:var(--paper);color:var(--ink);border:1px solid var(--line-strong);padding:8px 13px;font-weight:500;font-size:var(--fs-xs)}
button.sec:hover:not(:disabled){border-color:var(--ink);background:var(--paper-2)}
button.sec.on{background:var(--ink);color:var(--paper);border-color:var(--ink)}
button.ghost{background:transparent;color:var(--text-secondary);border:1px solid var(--line);padding:6px 10px;font-weight:500;font-size:var(--fs-xs)}
button.ghost:hover:not(:disabled){color:var(--ink);border-color:var(--ink)}
button.danger{background:transparent;color:var(--bad);border:1px solid var(--bad);padding:7px 12px;font-size:var(--fs-xs);font-weight:500}
button.danger:hover:not(:disabled){background:var(--bad);color:var(--paper)}
button.chip-btn{
  background:var(--paper-2);color:var(--text-secondary);border:1px solid var(--line);
  padding:5px 10px;font-size:var(--fs-xs);font-weight:400;
}
button.chip-btn:hover{border-color:var(--ink);color:var(--ink);background:var(--paper)}

/* ===== 01 Dropzone Import ===== */
.dropzone{
  border:1.5px dashed var(--line-strong);
  background:var(--surface);
  border-radius:var(--r-ui);
  padding:22px 20px;
  display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;
  cursor:pointer;
  transition:border-color var(--dur-mod) var(--ease-standard),background var(--dur-mod) var(--ease-standard);
}
.dropzone:hover,.dropzone.drag{border-color:var(--accent);background:var(--accent-soft)}
.dropzone-main{display:flex;align-items:center;gap:14px;min-width:0}
.dropzone-ico{
  width:42px;height:42px;border:1px solid var(--line-strong);background:var(--paper);
  display:grid;place-items:center;color:var(--accent-ink);flex:none;
}
.dropzone-title{font-weight:600;font-size:var(--fs-base);color:var(--ink)}
.dropzone-sub{font-size:var(--fs-xs);color:var(--text-helper);margin-top:2px}
.import-bar{margin-top:12px;padding-top:12px;border-top:1px dashed var(--line-subtle);display:grid;grid-template-columns:1fr auto auto;gap:8px;align-items:center}

/* ===== 02 Shot Checklist ===== */
.shot-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;margin-top:12px}
.shot-card{
  border:1px solid var(--line);background:var(--surface);border-radius:var(--r-ui);
  padding:11px 12px;cursor:pointer;display:flex;flex-direction:column;gap:6px;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
  user-select:none;
}
.shot-card:hover{border-color:var(--ink)}
.shot-card.sel{border-color:var(--accent);background:var(--accent-soft)}
.shot-card-top{display:flex;align-items:center;gap:8px;justify-content:space-between}
.shot-check{
  width:16px;height:16px;border:1.5px solid var(--line-strong);background:var(--paper);
  display:grid;place-items:center;flex:none;font-size:var(--fs-xs);color:var(--accent-on);
}
.shot-card.sel .shot-check{background:var(--accent);border-color:var(--accent)}
.shot-id{font-family:var(--font-mono);font-size:var(--fs-xs);font-weight:600;color:var(--ink)}
.shot-desc{font-size:var(--fs-sm);font-weight:500;color:var(--text-primary);line-height:1.4}
.shot-meta{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper);display:flex;gap:8px;flex-wrap:wrap}

/* Collapsible Advanced Drawer (default collapsed) */
details.adv{
  margin-top:14px;border:1px solid var(--line);background:var(--surface);border-radius:var(--r-ui);
}
details.adv > summary{
  list-style:none;cursor:pointer;padding:11px 14px;
  display:flex;align-items:center;justify-content:space-between;gap:10px;
  font-size:var(--fs-sm);font-weight:600;color:var(--text-secondary);
  transition:color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
details.adv > summary::-webkit-details-marker{display:none}
details.adv > summary:hover{color:var(--ink);background:var(--paper)}
details.adv > summary::after{content:'+ 展开';font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper);font-weight:400}
details.adv[open] > summary{border-bottom:1px solid var(--line-subtle);color:var(--ink)}
details.adv[open] > summary::after{content:'− 收起'}
.adv-body{padding:14px 16px;display:flex;flex-direction:column;gap:12px}
.field label{display:block;font-family:var(--font-mono);font-size:var(--fs-xs);letter-spacing:.08em;text-transform:uppercase;color:var(--text-helper);margin-bottom:4px}
.grid4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}

/* ===== 03 One-Click Preview Stage ===== */
.tabs{display:flex;gap:0;border-bottom:1px solid var(--line);margin-bottom:14px;overflow-x:auto}
.tab-btn{
  background:transparent;border:0;border-bottom:2px solid transparent;
  padding:9px 15px;cursor:pointer;font:500 13px/1.2 var(--font-sans);
  color:var(--text-helper);white-space:nowrap;margin-bottom:-1px;
  transition:color var(--dur-fast) var(--ease-standard),border-color var(--dur-fast) var(--ease-standard);
}
.tab-btn:hover{color:var(--ink)}
.tab-btn.on{color:var(--ink);border-bottom-color:var(--accent);font-weight:600}
.player-wrap{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(260px,1fr);gap:16px;align-items:start}
.radar-canvas-box{position:relative;border:1px solid var(--line);background:#12100e;border-radius:var(--r-ui);overflow:hidden}
.radar-canvas-box canvas{display:block;width:100%;height:340px}
.radar-legend{position:absolute;left:10px;top:10px;display:flex;gap:10px;flex-wrap:wrap;background:rgba(14,13,12,.78);padding:5px 9px;border:1px solid rgba(236,226,207,.18);font-family:var(--font-mono);font-size:var(--fs-xs);color:#ece2cf}
.radar-legend span{display:inline-flex;align-items:center;gap:4px}
.radar-legend i{width:8px;height:8px;display:inline-block}
.scrubber-bar{display:flex;align-items:center;gap:10px;padding:10px 12px;border:1px solid var(--line);border-top:0;background:var(--surface)}
.scrubber-bar input[type="range"]{flex:1;accent-color:var(--accent);padding:0;border:0;background:transparent}
.telemetry{border:1px solid var(--line);background:var(--surface);padding:13px 14px;border-radius:var(--r-ui)}
.tel-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px}
.tel-cell{background:var(--paper-2);border:1px solid transparent;border-radius:var(--r-ui);padding:9px 11px}
.tel-cell .k{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper)}
.tel-cell .v{font-family:var(--font-mono);font-size:var(--fs-base);font-weight:600;color:var(--ink);margin-top:2px}
.seg-pills{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.clip-list{display:flex;flex-direction:column;gap:6px;max-height:360px;overflow-y:auto}
.clip-item{
  border:1px solid var(--line-subtle);background:var(--surface);padding:9px 11px;cursor:pointer;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.clip-item:hover,.clip-item.on{border-color:var(--accent);background:var(--accent-soft)}
video{width:100%;max-height:380px;background:#0e0d0c;border:1px solid var(--line);display:block}
img.sheet{max-width:100%;border:1px solid var(--line);display:block}

/* ===== 04 Iterations Timeline & Diff ===== */
.iter-timeline{display:flex;gap:8px;overflow-x:auto;padding:4px 0 10px}
.iter-node{
  min-width:190px;max-width:240px;flex:none;
  border:1px solid var(--line);background:var(--surface);border-radius:var(--r-ui);
  padding:10px 12px;cursor:pointer;display:flex;flex-direction:column;gap:5px;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.iter-node:hover{border-color:var(--ink)}
.iter-node.active{border-color:var(--accent);background:var(--accent-soft)}
.iter-top{display:flex;justify-content:space-between;align-items:center;gap:6px}
.iter-vid{font-family:var(--font-mono);font-size:var(--fs-xs);font-weight:700;color:var(--ink)}
.iter-prompt{font-size:var(--fs-xs);color:var(--text-body);line-height:1.4;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.iter-foot{display:flex;justify-content:space-between;align-items:center;font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper)}
.delta-pos{color:var(--ok);font-weight:600}
.delta-neg{color:var(--bad);font-weight:600}

/* ===== Bars, Tables, Sliders, Pre ===== */
.bar-wrap{height:9px;background:var(--paper-2);border:1px solid var(--line-subtle);overflow:hidden}
.bar-fill{height:100%;background:var(--accent)}
[data-family="magazine"] .bar-fill{background:var(--accent)}
table{width:100%;border-collapse:collapse;font-size:var(--fs-sm)}
th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line-subtle);vertical-align:top}
th{font-family:var(--font-mono);font-size:var(--fs-xs);text-transform:uppercase;letter-spacing:.08em;color:var(--text-helper);border-bottom:1px solid var(--ink)}
tr:hover td{background:var(--accent-soft)}
.shot{cursor:pointer;padding:5px 7px;border:1px solid transparent;border-radius:var(--r-ui)}
.shot:hover{background:var(--accent-soft);border-color:var(--line)}
.cand-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-ui);padding:11px 12px;cursor:pointer;transition:border-color var(--dur-fast) var(--ease-standard)}
.cand-card:hover,.cand-card.sel{border-color:var(--accent);background:var(--accent-soft)}
.radar-svg{width:100%;height:240px;background:#12100e;border:1px solid var(--line);border-radius:var(--r-ui);display:block}
pre.json{
  background:var(--paper-2);border:1px solid var(--line);border-radius:var(--r-ui);
  padding:11px 12px;overflow:auto;max-height:280px;
  font:12px/1.5 var(--font-mono);color:var(--text-body);margin:8px 0 0;
}
.slider-row{display:grid;grid-template-columns:138px 1fr 60px;gap:10px;align-items:center;margin:8px 0;font-size:var(--fs-xs);color:var(--text-secondary)}
.slider-row input[type="range"]{accent-color:var(--accent);padding:0;border:0;background:transparent}
.empty{padding:26px 20px;border:1px dashed var(--line-strong);background:var(--surface);color:var(--text-helper);text-align:center;font-size:var(--fs-sm);line-height:1.7}

/* ===== Direct Render Modal & Live Progress Banner ===== */
.btn-render{
  background:var(--accent);color:var(--accent-on);border-color:var(--accent);font-weight:600;
}
.btn-render:hover{opacity:.9;border-color:var(--accent);color:var(--accent-on)}
.render-banner{
  margin-top:14px;padding:13px 15px;border:1px solid var(--line-strong);border-left:3px solid var(--accent);
  background:var(--surface);border-radius:var(--r-ui);
}
.render-banner.ok{border-left-color:var(--ok)}
.render-banner.bad{border-left-color:var(--bad)}
.render-bar{height:8px;background:var(--paper-2);border:1px solid var(--line-subtle);border-radius:var(--r-ui);overflow:hidden;margin:9px 0}
.render-bar-fill{
  height:100%;background:var(--accent);
  transition:width .35s var(--ease-editorial);
}
.render-banner.ok .render-bar-fill{background:var(--ok)}
.render-banner.bad .render-bar-fill{background:var(--bad)}
.notice-list{display:flex;flex-direction:column;gap:8px;margin-top:10px}
.notice-item{
  padding:10px 12px;background:var(--surface);border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:var(--r-ui);
}
.notice-item.critical{border-left-color:var(--bad);background:color-mix(in srgb,var(--bad) 7%,var(--surface))}
.notice-item.safety{border-left-color:var(--ok);background:color-mix(in srgb,var(--ok) 6%,var(--surface))}
.notice-item .nt{font-size:var(--fs-sm);font-weight:600;color:var(--ink);display:flex;align-items:center;gap:6px}
.notice-item .nd{font-size:var(--fs-xs);color:var(--text-secondary);margin-top:3px;line-height:1.55}
.check-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px}
.check-row{
  display:flex;align-items:flex-start;gap:8px;padding:9px 12px;background:var(--paper-2);
  border:1px solid transparent;border-radius:var(--r-ui);font-size:var(--fs-xs);
}
.check-row.ok{border-color:color-mix(in srgb,var(--ok) 40%,var(--line))}
.check-row.bad{border-color:color-mix(in srgb,var(--bad) 55%,var(--line));background:color-mix(in srgb,var(--bad) 7%,var(--paper-2))}
.check-ico{font-weight:700;line-height:1.3}
.check-row.ok .check-ico{color:var(--ok)}
.check-row.bad .check-ico{color:var(--bad)}
.ack-box{
  margin-top:14px;padding:11px 13px;background:var(--accent-soft);border:1px solid var(--accent);
  border-radius:var(--r-ui);display:flex;align-items:flex-start;gap:9px;cursor:pointer;
}
.ack-box input{width:auto;margin-top:3px;accent-color:var(--accent)}

/* Editorial Preflight Diagnostic & Remediation Layout (de-AI-ified, failure-first hierarchy) */
.pf-header{
  display:flex;align-items:flex-start;justify-content:space-between;gap:16px;flex-wrap:wrap;
  padding:14px 16px;background:var(--paper-2);border:1px solid var(--line);border-radius:var(--r-ui);
}
.pf-verdict{display:flex;align-items:flex-start;gap:10px;min-width:0;flex:1}
.pf-dot{width:9px;height:9px;border-radius:50%;margin-top:6px;flex:none;background:var(--ok)}
.pf-dot.bad{background:var(--bad)}
.pf-title{font-family:var(--ff-head);font-size:var(--fs-lg);font-weight:600;color:var(--ink);line-height:1.35}
.pf-meta{font-size:var(--fs-xs);color:var(--text-secondary);margin-top:4px;line-height:1.5}
.pf-flags{
  margin-top:6px;display:inline-block;padding:2px 7px;border-radius:var(--r-ui);
  background:var(--surface);border:1px solid var(--line-subtle);
  font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-secondary);word-break:break-all;
}
.pf-preset-box{display:flex;flex-direction:column;gap:4px;min-width:210px}
.pf-preset-box label{font-size:var(--fs-xs);color:var(--text-helper)}
.pf-sec-head{
  display:flex;align-items:baseline;justify-content:space-between;gap:10px;
  margin-top:18px;padding-bottom:7px;border-bottom:1px solid var(--line);
}
.pf-sec-title{font-size:var(--fs-sm);font-weight:600;color:var(--ink)}
.pf-sec-sub{font-size:var(--fs-xs);color:var(--text-helper)}
.pf-issues{display:flex;flex-direction:column;border-bottom:1px solid var(--line-subtle)}
.pf-issue{
  padding:14px 14px 14px 15px;border-left:2px solid var(--bad);
  border-top:1px solid var(--line-subtle);background:color-mix(in srgb,var(--bad) 4%,var(--surface));
}
.pf-issue:first-child{border-top:0}
.pf-issue-top{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
.pf-issue-name{font-size:var(--fs-sm);font-weight:600;color:var(--ink);display:flex;align-items:center;gap:7px}
.pf-issue-name .ui-ico{color:var(--bad);flex:none}
.pf-issue-fact{font-size:var(--fs-xs);color:var(--bad);margin-top:3px;line-height:1.5;word-break:break-word}
.pf-issue-cause{font-size:var(--fs-xs);color:var(--text-secondary);margin-top:7px;line-height:1.6;max-width:74ch}
.pf-steps{
  margin:8px 0 0 0;padding-left:18px;font-size:var(--fs-xs);color:var(--text-body);
  line-height:1.65;max-width:74ch;
}
.pf-steps li{margin:2px 0}
.pf-actions{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin-top:11px}
.pf-link-btn{
  display:inline-flex;align-items:center;gap:6px;padding:6px 11px;min-height:31px;
  border-radius:var(--r-btn);border:1px solid var(--accent);background:var(--accent-soft);
  color:var(--accent-ink);font-size:var(--fs-xs);font-weight:600;text-decoration:none;
  transition:background var(--dur-fast) var(--ease-standard),border-color var(--dur-fast) var(--ease-standard);
}
.pf-link-btn:hover{background:var(--accent);color:var(--accent-on)}
.pf-passed-wrap{margin-top:14px}
.pf-passed-grid{
  display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0;
  border:1px solid var(--line-subtle);border-radius:var(--r-ui);background:var(--surface);overflow:hidden;
}
.pf-passed-row{
  display:flex;align-items:flex-start;gap:8px;padding:9px 12px;
  border-bottom:1px solid var(--line-subtle);border-right:1px solid var(--line-subtle);
}
.pf-passed-row:nth-child(2n){border-right:0}
.pf-passed-ico{color:var(--ok);margin-top:2px;flex:none}
.pf-passed-lbl{font-size:var(--fs-xs);font-weight:600;color:var(--ink);line-height:1.4}
.pf-passed-det{font-size:var(--fs-xs);color:var(--text-helper);margin-top:2px;line-height:1.45;word-break:break-word}
.pf-warn-strip{
  margin-top:12px;padding:9px 12px;border-left:2px solid var(--accent);
  background:var(--paper-2);font-size:var(--fs-xs);color:var(--text-secondary);line-height:1.6;
}
.pf-handbook{
  margin-top:14px;border:1px solid var(--line-subtle);border-radius:var(--r-ui);background:var(--surface);
}
.pf-handbook > summary{
  padding:9px 12px;cursor:pointer;font-size:var(--fs-xs);font-weight:600;color:var(--text-secondary);
  list-style:none;display:flex;align-items:center;justify-content:space-between;
}
.pf-handbook > summary:hover{color:var(--ink)}
.pf-handbook-body{padding:0 12px 12px;border-top:1px solid var(--line-subtle)}
.pf-hb-item{padding:10px 0;border-bottom:1px solid var(--line-subtle)}
.pf-hb-item:last-child{border-bottom:0;padding-bottom:0}
.pf-hb-head{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:var(--fs-xs);font-weight:600;color:var(--ink)}
.pf-hb-state{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--ok)}
.pf-hb-state.bad{color:var(--bad)}
@media(max-width:720px){.pf-passed-grid{grid-template-columns:1fr}.pf-passed-row{border-right:0}}

/* ===== Right Insight Agent Sidebar ===== */
.chat{background:var(--paper);border-left:1px solid var(--line-subtle);display:flex;flex-direction:column;height:100vh;min-width:0}
.chat-h{padding:13px 14px;border-bottom:1px solid var(--line-subtle);display:flex;align-items:center;justify-content:space-between;gap:8px}
.chat-h b{font-family:var(--ff-head);font-size:var(--fs-base);font-weight:600;color:var(--ink)}
.msgs{flex:1;overflow-y:auto;padding:12px 13px;display:flex;flex-direction:column;gap:9px}
.msg{padding:9px 11px;border-radius:var(--r-ui);font-size:var(--fs-sm);white-space:pre-wrap;word-break:break-word;line-height:1.55;border:1px solid var(--line-subtle)}
.msg.user{background:var(--accent-soft);border-color:var(--accent);align-self:flex-end;max-width:90%;color:var(--text-primary)}
.msg.bot{background:var(--surface);align-self:flex-start;max-width:96%;color:var(--text-body)}
.chips{padding:9px 12px;display:flex;gap:6px;flex-wrap:wrap;border-top:1px solid var(--line-subtle)}
.chips button{background:var(--paper-2);color:var(--text-secondary);border:1px solid var(--line);border-radius:var(--r-ui);padding:4px 9px;font-size:var(--fs-xs);cursor:pointer}
.chips button:hover{color:var(--ink);border-color:var(--ink)}
.chat-in{padding:10px 12px;border-top:1px solid var(--line-subtle);display:flex;gap:7px}

/* ===== Toast (Guizang gallery.css) ===== */
.toast{
  position:fixed;left:50%;bottom:24px;transform:translate(-50%,14px);opacity:0;pointer-events:none;
  z-index:100;padding:10px 18px;background:var(--ink);color:var(--paper);
  font-size:var(--fs-sm);font-weight:500;border-radius:var(--r-btn);
  border:1px solid var(--ink);max-width:86vw;
  transition:opacity var(--dur-mod) var(--ease-editorial),transform var(--dur-mod) var(--ease-editorial);
}
.toast.show{opacity:1;transform:translate(-50%,0)}
.toast.bad{background:var(--bad);color:#fafaf8;border-color:var(--bad)}

/* ===== Responsive ===== */
@media(max-width:1240px){
  .shell{grid-template-columns:212px minmax(0,1fr) 0px}
  .chat{visibility:hidden;border-left:0}
  .player-wrap{grid-template-columns:1fr}
  .grid4{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:880px){
  .shell{grid-template-columns:1fr}
  .rail{display:none}
  .grid2,.stats,.routing-grid{grid-template-columns:1fr}
  .stat{border-left:0;border-top:1px solid var(--line-subtle)}
  .stat:first-child{border-top:0}
  .import-bar{grid-template-columns:1fr}
}

/* ===== Product Craft System (10 Methods + 7 Installed Frontend Skills) ===== */
.rail,.stage,.modal-body,.msgs,.clip-list,.table-wrap,pre.json{
  scrollbar-gutter:stable;
  scrollbar-width:thin;
  scrollbar-color:var(--line) transparent;
}
::-webkit-scrollbar{width:6px;height:6px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:var(--line);border-radius:3px}
::-webkit-scrollbar-thumb:hover{background:var(--line-strong)}

.ui-ico{
  display:inline-block;vertical-align:-2px;flex:none;
  stroke:currentColor;fill:none;stroke-width:1.75;
  stroke-linecap:round;stroke-linejoin:round;
}
.dropzone-ico .ui-ico{vertical-align:0}
.table-wrap{width:100%;overflow-x:auto}
th.num,td.num{
  text-align:right;font-variant-numeric:tabular-nums;
  font-family:var(--font-mono);white-space:nowrap;
}
.empty{
  padding:28px 22px;border:1px solid var(--line-subtle);border-radius:var(--r-ui);
  background:var(--surface);color:var(--text-secondary);text-align:center;
  font-size:var(--fs-sm);line-height:1.7;
}
/* Unified Accessible Toggle Switch (.toggle; keeps .sw intact for theme swatches) */
.toggle{
  position:relative;display:inline-flex;align-items:center;gap:8px;cursor:pointer;
  font-size:var(--fs-xs);color:var(--text-secondary);user-select:none;line-height:1.4;
}
.toggle input[type="checkbox"]{
  position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer;z-index:1;
}
.toggle-track{
  width:32px;height:18px;border-radius:9px;flex:none;position:relative;
  background:var(--line);border:1px solid var(--line-strong);
  transition:background var(--dur-fast) var(--ease-standard),border-color var(--dur-fast) var(--ease-standard);
}
.toggle-thumb{
  position:absolute;top:2px;left:2px;width:12px;height:12px;border-radius:50%;
  background:var(--paper);
  transition:transform var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.toggle input[type="checkbox"]:checked + .toggle-track{
  background:var(--accent);border-color:var(--accent);
}
.toggle input[type="checkbox"]:checked + .toggle-track .toggle-thumb{
  transform:translateX(14px);background:var(--accent-on);
}
.toggle input[type="checkbox"]:focus-visible + .toggle-track{
  outline:2px solid var(--accent);outline-offset:2px;
}
.toggle-text{color:var(--text-secondary);font-size:var(--fs-xs)}
.toggle:hover .toggle-text{color:var(--ink)}
.ack-box.toggle{display:flex;align-items:flex-start;gap:10px}
.ack-box.toggle .toggle-track{margin-top:2px}

/* Focus-visible keyboard accessibility (Web Interface Guidelines) */
button:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible,
summary:focus-visible,a:focus-visible,[tabindex]:focus-visible{
  outline:2px solid var(--accent);outline-offset:2px;
}
select,input[type="text"],input[type="password"],input[type="url"],input[type="number"],input:not([type]){
  min-height:36px;
}
button.act,button.ink,button.sec{min-height:36px}
button.ghost,button.danger,button.chip-btn{min-height:30px}
.btn-primary{background:var(--accent);color:var(--accent-on);border:1px solid var(--accent)}

/* ===== v5 Preference Numeric Sliders, Structured Q&A Builders & Feedback Studio ===== */
.slider-row-num{
  display:grid;grid-template-columns:132px 1fr 118px 86px;gap:10px;align-items:center;
  margin:10px 0;font-size:var(--fs-xs);color:var(--text-secondary);
}
.slider-row-num input[type="range"]{accent-color:var(--accent);padding:0;border:0;background:transparent}
.slider-num-wrap{display:flex;align-items:center;gap:5px}
.slider-num-wrap input[type="number"]{
  width:92px;min-height:34px;padding:5px 8px;text-align:right;
  font-family:var(--font-mono);font-size:var(--fs-xs);font-variant-numeric:tabular-nums;
}
.slider-num-unit{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper);min-width:14px}
.slider-range-hint{font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper);text-align:right}
.variant-note-bar{
  margin-top:6px;padding:7px 10px;border:1px solid var(--line-subtle);border-left:2px solid var(--accent);
  background:var(--surface);border-radius:var(--r-ui);font-size:var(--fs-xs);color:var(--text-secondary);line-height:1.5;
}
.qa-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.qa-card{
  background:var(--surface);border:1px solid var(--line-subtle);border-radius:var(--r-ui);
  padding:13px 14px;display:flex;flex-direction:column;gap:8px;
}
.qa-q{
  display:flex;align-items:center;justify-content:space-between;gap:8px;
  font-size:var(--fs-sm);font-weight:600;color:var(--ink);
}
.qa-q .qnum{
  font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--accent-ink);
  padding:1px 6px;border:1px solid var(--accent);background:var(--accent-soft);border-radius:var(--r-ui);
}
.qa-hint{font-size:var(--fs-xs);color:var(--text-helper);line-height:1.5}
.ai-role-bar{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-bottom:16px}
.ai-role-box{
  background:var(--surface);border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:var(--r-ui);padding:12px 14px;display:flex;flex-direction:column;gap:6px;
}
.ai-role-box.vision{border-left-color:var(--ok)}
.ai-role-title{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:var(--fs-sm);font-weight:600;color:var(--ink)}
.corr-list{display:flex;flex-direction:column;gap:6px;margin:8px 0}
.corr-item{
  padding:7px 10px;border:1px solid var(--line-subtle);border-left:2px solid var(--warn);
  background:var(--surface);border-radius:var(--r-ui);font-size:var(--fs-xs);color:var(--text-body);line-height:1.5;
}
.fb-star-banner{
  background:var(--paper);border:1px solid var(--accent);border-left:4px solid var(--accent);
  border-radius:var(--r-ui);padding:18px 22px;margin-bottom:20px;
  display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;
}
.fb-star-title{font-family:var(--ff-head);font-size:var(--fs-lg);font-weight:600;color:var(--ink);line-height:1.45}
.fb-star-sub{font-size:var(--fs-xs);color:var(--text-secondary);margin-top:4px;line-height:1.6}
.fb-stamps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-bottom:14px}
.fb-stamp{
  text-align:left;padding:12px 13px;background:var(--surface);border:1px solid var(--line);
  border-radius:var(--r-ui);cursor:pointer;display:flex;flex-direction:column;gap:4px;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.fb-stamp:hover{border-color:var(--ink)}
.fb-stamp.on{border-color:var(--accent);background:var(--accent-soft)}
.fb-stamp .st-t{font-size:var(--fs-sm);font-weight:600;color:var(--ink);display:flex;align-items:center;gap:6px}
.fb-stamp .st-d{font-size:var(--fs-xs);color:var(--text-helper);line-height:1.45}
.fb-postcard{
  background:var(--surface);border:1px solid var(--line-strong);border-radius:var(--r-ui);
  padding:16px 18px;display:flex;flex-direction:column;gap:10px;
}
.fb-postcard-head{
  display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding-bottom:10px;border-bottom:1px dashed var(--line-strong);
}
.fb-mail-badge{
  font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--accent-ink);
  padding:4px 9px;border:1px solid var(--accent);background:var(--accent-soft);border-radius:var(--r-ui);
}
.fb-preview-body{
  background:var(--paper-2);border:1px solid var(--line-subtle);border-radius:var(--r-ui);
  padding:12px 13px;font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-body);
  white-space:pre-wrap;line-height:1.65;max-height:290px;overflow-y:auto;
}
.fb-faq-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.fb-faq-card{
  background:var(--surface);border:1px solid var(--line-subtle);border-radius:var(--r-ui);
  padding:14px 15px;display:flex;flex-direction:column;gap:6px;
}
.fb-faq-card b{font-size:var(--fs-sm);color:var(--ink)}
.fb-faq-card p{margin:0;font-size:var(--fs-xs);color:var(--text-secondary);line-height:1.6}
/* ===== Output Folder Quick Bar & Topbar Action ===== */
.folder-btn-top{
  display:inline-flex;align-items:center;gap:6px;
  padding:5px 11px;min-height:30px;border-radius:var(--r-btn);
  background:var(--surface);color:var(--ink);
  border:1px solid var(--line-strong);cursor:pointer;
  font-size:var(--fs-xs);font-weight:500;white-space:nowrap;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard),color var(--dur-fast) var(--ease-standard);
}
.folder-btn-top:hover{border-color:var(--accent);background:var(--accent-soft);color:var(--accent-ink)}
.tabs-bar-row{
  display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;
  border-bottom:1px solid var(--line-subtle);margin-bottom:14px;padding-bottom:6px;
}
.tabs-bar-row .tabs{margin-bottom:0;border-bottom:0;padding-bottom:0}
.folder-bar{
  margin-top:10px;padding:10px 13px;border-radius:var(--r-ui);
  background:var(--surface);border:1px solid var(--line);border-left:3px solid var(--accent);
  display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;
}
.folder-bar-meta{display:flex;align-items:center;gap:10px;min-width:0;flex:1}
.folder-bar-ico{
  width:32px;height:32px;flex:none;border-radius:var(--r-ui);
  background:var(--accent-soft);border:1px solid var(--accent);color:var(--accent-ink);
  display:inline-flex;align-items:center;justify-content:center;
}
.folder-bar-text{min-width:0;flex:1}
.folder-bar-title{font-size:var(--fs-xs);font-weight:600;color:var(--ink);line-height:1.35}
.folder-bar-path{
  font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper);
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin-top:2px;
}
.folder-bar-actions{display:flex;align-items:center;gap:7px;flex-wrap:wrap;flex:none}
@media(max-width:1020px){
  .qa-grid,.ai-role-bar,.fb-stamps,.fb-faq-grid{grid-template-columns:1fr}
  .slider-row-num{grid-template-columns:108px 1fr 96px}
  .slider-range-hint{display:none}
}
.btn-secondary{background:var(--paper);color:var(--ink);border:1px solid var(--line-strong)}
.btn-ghost{background:transparent;color:var(--text-secondary);border:1px solid var(--line)}
.btn-danger-ghost{background:transparent;color:var(--bad);border:1px solid var(--bad)}


/* ===== v3 Warm Human Studio Redesign + Personalization + Full-Round Mode ===== */
:root{
  --panel-alpha:1;
  --bg-overlay:0.78;
  --bg-blur:4px;
  --stage-pad-y:26px;
  --stage-pad-x:32px;
  --panel-pad:22px;
}
[data-radius="sharp"]{--r-ui:0px;--r-btn:0px}
[data-radius="crisp"]{--r-ui:4px;--r-btn:4px}
[data-radius="soft"]{--r-ui:8px;--r-btn:7px}
[data-density="compact"]{--stage-pad-y:16px;--stage-pad-x:20px;--panel-pad:15px}
[data-density="comfortable"]{--stage-pad-y:26px;--stage-pad-x:32px;--panel-pad:22px}
[data-density="spacious"]{--stage-pad-y:34px;--stage-pad-x:40px;--panel-pad:26px}

/* Custom User Background Layer (zero decorative gradient; matte readability scrim) */
.ui-bg-layer{
  position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden;display:none;
}
body.has-custom-bg .ui-bg-layer{display:block}
.ui-bg-img{
  width:100%;height:100%;object-fit:cover;display:block;
  filter:blur(var(--bg-blur));transform:scale(1.03);
}
.ui-bg-layer[data-fit="contain"] .ui-bg-img{object-fit:contain;transform:none}
.ui-bg-scrim{
  position:absolute;inset:0;background:var(--paper-2);opacity:var(--bg-overlay);
}
.shell{position:relative;z-index:1;grid-template-columns:248px minmax(0,1fr) 336px}
.shell.chat-collapsed{grid-template-columns:248px minmax(0,1fr) 0px}
body.has-custom-bg .main{background:transparent}
body.has-custom-bg .rail{background:color-mix(in srgb,var(--paper) calc(var(--panel-alpha) * 100%),transparent)}
body.has-custom-bg .topbar{background:color-mix(in srgb,var(--paper) calc(var(--panel-alpha) * 100%),transparent)}
body.has-custom-bg .panel,body.has-custom-bg .stats,body.has-custom-bg .chat{
  background:color-mix(in srgb,var(--paper) calc(var(--panel-alpha) * 100%),transparent);
}
body.has-custom-bg .card,body.has-custom-bg .shot-card,body.has-custom-bg .empty,body.has-custom-bg .dropzone,
body.has-custom-bg .fr-player-card,body.has-custom-bg .mode-card{
  background:color-mix(in srgb,var(--surface) calc(var(--panel-alpha) * 100%),transparent);
}

/* Warm Human Navigation Rail & Active Left Accent Bar (replaces harsh solid black pill) */
.rail{padding:22px 16px 16px}
.rail nav button{
  padding:9px 12px;border-left:2px solid transparent;border-radius:var(--r-btn);
  font-size:var(--fs-sm);
}
.rail nav button:hover{background:var(--surface);color:var(--ink)}
.rail nav button.on{
  background:var(--accent-soft);color:var(--ink);
  border-color:transparent;border-left:3px solid var(--accent);font-weight:600;
}
.rail nav button.on .nav-tag{color:var(--accent-ink);opacity:1;font-weight:600}
.stage{padding:var(--stage-pad-y) var(--stage-pad-x) 72px}
.panel{padding:var(--panel-pad)}

/* Warm Editorial Hero + Interactive 4-Step Studio Ribbon */
.hero{
  margin-bottom:22px;padding:20px 24px;
  background:var(--paper);border:1px solid var(--line-subtle);border-radius:var(--r-ui);
}
body.has-custom-bg .hero{
  background:color-mix(in srgb,var(--paper) calc(var(--panel-alpha) * 100%),transparent);
}
.hero-top{display:flex;align-items:flex-start;justify-content:space-between;gap:16px;flex-wrap:wrap}
.hero h2{margin:10px 0 6px;font-size:var(--fs-xl);font-weight:600;line-height:1.3;color:var(--ink)}
.hero p{margin:0;color:var(--text-secondary);font-size:var(--fs-sm);line-height:1.7;max-width:56em}
.stepper-ribbon{
  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;
  margin-top:16px;padding-top:14px;border-top:1px solid var(--line-subtle);
}
.step-pill{
  display:flex;align-items:center;gap:10px;padding:9px 12px;cursor:pointer;text-align:left;
  background:var(--surface);border:1px solid transparent;border-radius:var(--r-ui);
  color:var(--text-secondary);font-size:var(--fs-xs);
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard),color var(--dur-fast) var(--ease-standard);
}
.step-pill:hover{border-color:var(--line-strong);color:var(--ink)}
.step-pill.done{border-color:color-mix(in srgb,var(--ok) 35%,var(--line-subtle))}
.step-pill .sn{
  width:22px;height:22px;border-radius:var(--r-ui);flex:none;display:grid;place-items:center;
  font-family:var(--font-mono);font-size:var(--fs-xs);font-weight:600;
  background:var(--paper-2);color:var(--text-secondary);
}
.step-pill.done .sn{background:color-mix(in srgb,var(--ok) 18%,var(--paper));color:var(--ok)}
.step-pill.hot .sn{background:var(--accent);color:var(--accent-on)}
.step-pill .st{font-weight:600;color:var(--ink);font-size:var(--fs-xs);line-height:1.25}
.step-pill .ss{color:var(--text-helper);font-size:var(--fs-xs);line-height:1.25;margin-top:1px}

/* Prominent Step 02 Dual-Mode Switcher: Kill Highlights vs Full-Round Follow */
.mode-switch-bar{
  display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;
  margin:14px 0 16px;
}
.mode-card{
  position:relative;text-align:left;cursor:pointer;
  padding:14px 16px;border-radius:var(--r-ui);
  background:var(--surface);border:1.5px solid var(--line);
  display:flex;flex-direction:column;gap:5px;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.mode-card:hover{border-color:var(--ink)}
.mode-card.on{border-color:var(--accent);background:var(--accent-soft)}
.mode-card.featured{border-color:color-mix(in srgb,var(--accent) 55%,var(--line))}
.mode-card.featured.on{border-color:var(--accent);background:var(--accent-soft)}
.mode-card-head{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
.mode-card-title{
  display:inline-flex;align-items:center;gap:7px;
  font-family:var(--ff-head);font-size:var(--fs-base);font-weight:600;color:var(--ink);
}
.mode-card-desc{font-size:var(--fs-xs);color:var(--text-secondary);line-height:1.55}
.mode-badge{
  display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:var(--r-ui);
  font-family:var(--font-mono);font-size:var(--fs-xs);font-weight:600;
  background:var(--accent);color:var(--accent-on);
}

/* Full-Round Paginated Inspector & Player Roster */
.fr-panel{
  margin-top:12px;padding:16px 18px;border-radius:var(--r-ui);
  background:var(--surface);border:1px solid var(--line);
}
.fr-toolbar{
  display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;
  padding-bottom:12px;border-bottom:1px solid var(--line-subtle);
}
.fr-page-groups{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.fr-round-strip{
  display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:7px;
  margin-top:12px;
}
.fr-round-btn{
  padding:8px 9px;border-radius:var(--r-ui);cursor:pointer;text-align:left;
  background:var(--paper);border:1px solid var(--line-subtle);
  display:flex;flex-direction:column;gap:3px;min-width:0;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.fr-round-btn:hover{border-color:var(--ink)}
.fr-round-btn.on{border-color:var(--accent);background:var(--accent-soft)}
.fr-round-btn .rn{
  display:flex;align-items:center;justify-content:space-between;gap:4px;
  font-family:var(--font-mono);font-size:var(--fs-xs);font-weight:600;color:var(--ink);
}
.fr-round-btn .rm{
  font-family:var(--font-mono);font-size:var(--fs-xs);color:var(--text-helper);
  display:flex;justify-content:space-between;gap:4px;
}
.fr-round-meta{
  display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;
  margin-top:14px;padding:11px 14px;border-radius:var(--r-ui);
  background:var(--paper);border:1px solid var(--line-subtle);
}
.fr-teams{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:12px}
.fr-team-col{display:flex;flex-direction:column;gap:8px;min-width:0}
.fr-team-head{
  display:flex;align-items:center;justify-content:space-between;
  padding:0 2px 6px;border-bottom:1px solid var(--line-subtle);
  font-family:var(--font-mono);font-size:var(--fs-xs);font-weight:600;color:var(--text-secondary);
}
.fr-player-card{
  padding:11px 13px;border-radius:var(--r-ui);cursor:pointer;text-align:left;
  background:var(--paper);border:1px solid var(--line-subtle);
  display:flex;flex-direction:column;gap:6px;min-width:0;
  transition:border-color var(--dur-fast) var(--ease-standard),background var(--dur-fast) var(--ease-standard);
}
.fr-player-card:hover{border-color:var(--ink)}
.fr-player-card.on{border-color:var(--accent);background:var(--accent-soft)}
.fr-player-top{display:flex;align-items:center;justify-content:space-between;gap:8px}
.fr-player-name{
  font-size:var(--fs-sm);font-weight:600;color:var(--ink);
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;
}
.fr-player-stats{
  display:flex;gap:10px;flex-wrap:wrap;font-family:var(--font-mono);
  font-size:var(--fs-xs);color:var(--text-helper);
}
.fr-kills-list{
  display:flex;flex-direction:column;gap:3px;padding-top:6px;
  border-top:1px dashed var(--line-subtle);
}
.fr-kill-row{
  display:flex;align-items:center;justify-content:space-between;gap:8px;
  font-size:var(--fs-xs);color:var(--text-body);
}
.fr-kill-row .kt{font-family:var(--font-mono);color:var(--text-helper);flex:none}
.fr-kill-row .kv-v{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.fr-action-box{
  margin-top:14px;padding:14px 16px;border-radius:var(--r-ui);
  background:var(--paper);border:1px solid var(--line);
  display:flex;flex-direction:column;gap:10px;
}

/* Slide-Over Personalization Studio Drawer (Live Preview While Customizing) */
.drawer-backdrop{
  position:fixed;inset:0;z-index:85;display:none;
  background:rgba(10,9,8,.36);justify-content:flex-end;
}
.drawer-backdrop.open{display:flex}
.drawer-win{
  width:min(440px,94vw);height:100vh;display:flex;flex-direction:column;
  background:var(--paper);border-left:1px solid var(--line-strong);overflow:hidden;
}
.drawer-head{
  padding:16px 20px;border-bottom:1px solid var(--line-subtle);
  display:flex;align-items:center;justify-content:space-between;gap:10px;
  background:var(--surface);
}
.drawer-head h2{margin:0;font-family:var(--ff-head);font-size:var(--fs-lg);font-weight:600;color:var(--ink)}
.drawer-body{
  flex:1;overflow-y:auto;padding:16px 20px 28px;
  display:flex;flex-direction:column;gap:18px;
  scrollbar-gutter:stable;scrollbar-width:thin;scrollbar-color:var(--line) transparent;
}
.drawer-foot{
  padding:12px 20px;border-top:1px solid var(--line-subtle);background:var(--surface);
  display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;
}
.cust-sec{display:flex;flex-direction:column;gap:10px}
.cust-sec-title{
  display:flex;align-items:center;justify-content:space-between;gap:8px;
  font-size:var(--fs-sm);font-weight:600;color:var(--ink);
  padding-bottom:6px;border-bottom:1px solid var(--line-subtle);
}
.theme-cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.theme-card{
  display:flex;align-items:center;gap:9px;padding:8px 10px;cursor:pointer;text-align:left;
  background:var(--surface);border:1px solid var(--line-subtle);border-radius:var(--r-ui);
  font-size:var(--fs-xs);color:var(--text-primary);
}
.theme-card:hover{border-color:var(--ink)}
.theme-card.on{border-color:var(--accent);background:var(--accent-soft);font-weight:600}
.theme-chip-duo{width:24px;height:18px;border-radius:var(--r-ui);border:1px solid var(--line-strong);display:grid;grid-template-columns:1fr 1fr;overflow:hidden;flex:none}
.font-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
.seg-row{display:flex;gap:6px;flex-wrap:wrap}
.seg-btn{
  flex:1;min-width:64px;padding:7px 8px;border-radius:var(--r-btn);cursor:pointer;
  background:var(--surface);color:var(--text-secondary);border:1px solid var(--line);
  font-size:var(--fs-xs);font-weight:500;text-align:center;
}
.seg-btn:hover{border-color:var(--ink);color:var(--ink)}
.seg-btn.on{background:var(--accent-soft);color:var(--ink);border-color:var(--accent);font-weight:600}
.color-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.color-field{
  display:flex;align-items:center;justify-content:space-between;gap:8px;
  padding:7px 10px;background:var(--surface);border-radius:var(--r-ui);
  font-size:var(--fs-xs);color:var(--text-secondary);
}
.color-field input[type="color"]{
  width:28px;height:24px;padding:0;border:1px solid var(--line-strong);
  background:transparent;cursor:pointer;min-height:24px;
}
.bg-preview-box{
  position:relative;height:96px;border-radius:var(--r-ui);overflow:hidden;
  border:1px dashed var(--line-strong);background:var(--surface);
  display:grid;place-items:center;color:var(--text-helper);font-size:var(--fs-xs);
}
.bg-preview-box img{width:100%;height:100%;object-fit:cover;display:block}

@media(max-width:960px){
  .stepper-ribbon,.mode-switch-bar,.fr-teams{grid-template-columns:1fr}
}


/* ===== v4 High-Visibility Live Status Bar, Floating Action Banner & 4-Step Progress Card ===== */
.topbar{position:relative}
.topbar-progress{
  position:absolute;left:0;right:0;bottom:0;height:2px;background:transparent;
  overflow:hidden;pointer-events:none;opacity:0;transition:opacity var(--dur-fast) var(--ease-standard);
}
.topbar-progress.active{opacity:1;background:var(--line-subtle)}
.topbar-progress-fill{
  height:100%;width:0%;background:var(--accent);
  transition:width 260ms var(--ease-editorial);
}
#workStatus.is-busy{
  border-color:var(--accent);background:var(--accent-soft);color:var(--ink);
  font-family:var(--font-sans);font-weight:600;padding:5px 12px;cursor:pointer;
}
#workStatus.is-done{
  border-color:var(--ok);background:color-mix(in srgb,var(--ok) 12%,var(--paper));
  color:var(--ok);font-family:var(--font-sans);font-weight:600;padding:5px 12px;
}
#workStatus .st-pct{
  font-family:var(--font-mono);color:var(--accent-ink);margin-left:2px;font-weight:600;
}

/* Floating Top-Center Action Banner ("提示性弹幕") */
.live-banner{
  position:fixed;top:62px;left:50%;transform:translate(-50%,-10px);
  z-index:95;min-width:min(560px,92vw);max-width:92vw;
  background:var(--paper);border:1px solid var(--accent);border-left:4px solid var(--accent);
  border-radius:var(--r-ui);padding:11px 16px;
  display:flex;align-items:center;justify-content:space-between;gap:12px;
  opacity:0;pointer-events:none;
  transition:opacity var(--dur-mod) var(--ease-editorial),transform var(--dur-mod) var(--ease-editorial);
}
.live-banner.show{opacity:1;transform:translate(-50%,0);pointer-events:auto}
.live-banner.done{border-color:var(--ok);border-left-color:var(--ok)}
.live-banner.err{border-color:var(--bad);border-left-color:var(--bad)}
.live-banner-main{display:flex;align-items:center;gap:10px;min-width:0;flex:1}
.live-banner-title{font-size:var(--fs-sm);font-weight:600;color:var(--ink);line-height:1.35}
.live-banner-sub{font-size:var(--fs-xs);color:var(--text-secondary);margin-top:2px;line-height:1.4}

/* Inline 4-Step Refine Progress Card directly under btnIterRefine */
.iter-live-card{
  margin-top:14px;padding:14px 16px;border-radius:var(--r-ui);
  background:var(--surface);border:1px solid var(--accent);border-left:3px solid var(--accent);
  display:flex;flex-direction:column;gap:10px;
}
.iter-live-card.done{border-color:var(--ok);border-left-color:var(--ok)}
.iter-live-card.err{border-color:var(--bad);border-left-color:var(--bad)}
.iter-live-head{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.iter-live-title{display:inline-flex;align-items:center;gap:8px;font-size:var(--fs-sm);font-weight:600;color:var(--ink)}
.iter-live-bar{height:6px;background:var(--paper-2);border-radius:var(--r-ui);overflow:hidden}
.iter-live-bar-fill{height:100%;background:var(--accent);transition:width 260ms var(--ease-editorial)}
.iter-live-card.done .iter-live-bar-fill{background:var(--ok)}
.iter-live-steps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.iter-step{
  padding:7px 9px;border-radius:var(--r-ui);background:var(--paper);
  border:1px solid var(--line-subtle);font-size:var(--fs-xs);color:var(--text-helper);
  display:flex;align-items:center;gap:6px;min-width:0;
}
.iter-step.active{border-color:var(--accent);background:var(--accent-soft);color:var(--ink);font-weight:600}
.iter-step.done{border-color:color-mix(in srgb,var(--ok) 40%,var(--line-subtle));color:var(--ok)}
@media(max-width:960px){.iter-live-steps{grid-template-columns:repeat(2,minmax(0,1fr))}}

@media(prefers-reduced-motion:reduce){
  *{animation:none!important;transition:none!important}
}
</style>
</head>
<body>
<div class="ui-bg-layer" id="uiBgLayer" data-fit="cover" aria-hidden="true"><img class="ui-bg-img" id="uiBgImg" alt=""><div class="ui-bg-scrim"></div></div>
<div class="shell" id="shell">
  <aside class="rail">
    <div class="brand">
      <div class="brand-mark" aria-hidden="true"><span></span><span></span><span></span><span></span></div>
      <div>
        <div class="t" data-no-i18n="1">CS2 INSIGHT</div>
        <div class="sub" id="verSub" data-no-i18n="1">cs2cam Release1.0.0 · 歸藏设计</div>
      </div>
    </div>

    <div class="nav-group">快速出片</div>
    <nav id="mainNav">
      <button data-view="studio" class="on"><span>一键出片台</span><span class="nav-tag">FLOW</span></button>
      <button data-view="overview"><span>总览仪表盘</span><span class="nav-tag">01</span></button>
      <div class="nav-group">导演精调</div>
      <button data-view="director"><span>导演构图台</span><span class="nav-tag">BVH</span></button>
      <button data-view="creative_presets"><span>创意导演预设</span><span class="nav-tag">DIR</span></button>
      <button data-view="recipes"><span>声明式配方工坊</span><span class="nav-tag">JSON</span></button>
      <button data-view="ai_studio"><span>AI 导演 &amp; 审片</span><span class="nav-tag">LLM</span></button>
      <button data-view="prefs"><span>偏好权重微调</span><span class="nav-tag">PREF</span></button>
      <div class="nav-group">素材与诊断</div>
      <button data-view="highlights"><span>高光列表</span><span class="nav-tag">SHOT</span></button>
      <button data-view="camera"><span>机位与变体</span><span class="nav-tag">CAM</span></button>
      <button data-view="media"><span>成片与拼图</span><span class="nav-tag">MP4</span></button>
      <button data-view="settings"><span>模型 API 与设置</span><span class="nav-tag" id="navApiTag">API</span></button>
      <button data-view="tools"><span>本地工具集</span><span class="nav-tag">CLI</span></button>
      <div class="nav-group">社区与支持</div>
      <button data-view="feedback"><span>问题反馈</span><span class="nav-tag">MAIL</span></button>
    </nav>

    <div class="rail-foot">
      <div>
        <label for="demoSel">当前 Demo</label>
        <select id="demoSel"></select>
      </div>
      <div>
        <label>歸藏主题（dsh-guizang-design）</label>
        <div class="swatches" id="themeSwatches"></div>
        <button type="button" class="ghost" id="btnRailPersonalize" style="margin-top:8px;width:100%;justify-content:center"><svg class="ui-ico" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg><span>自定义背景 / 字体 / 配色</span></button>
      </div>
    </div>
  </aside>

  <main class="main">
    <header class="topbar">
      <div class="topbar-l">
        <h1 id="pageTitle">一键出片台</h1>
        <span class="pill" id="workStatus"><i class="dot-live" id="statusDot"></i><span id="statusText">就绪</span></span>
      </div>
      <div class="badges">
        <span class="pill ok">R18 离线安全</span>
        <button class="folder-btn-top" id="btnTopOpenOutFolder" title="打开当前 Demo 渲染好的成片文件夹"><svg class="ui-ico" width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/><path d="M2 10h20"/></svg><span>打开成片目录</span></button>
        <button class="api-pill-btn warn" id="tierBadge" title="点击打开模型 API 与设置窗口">未配模型 API · 点此 10 秒填写</button>
        <button class="ghost" id="btnToggleLang" data-no-i18n="1" title="切换界面语言 / Switch UI Language"><svg class="ui-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg><span id="langBtnText">中文 / EN</span></button>
        <button class="ghost" id="btnOpenPersonalize" title="自定义背景图、字体大小、字体样式与主题配色"><svg class="ui-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="13.5" cy="6.5" r="1.2"/><circle cx="17.5" cy="10.5" r="1.2"/><circle cx="8.5" cy="7.5" r="1.2"/><circle cx="6.5" cy="12.5" r="1.2"/><path d="M12 2a10 10 0 0 0 0 20 2 2 0 0 0 2-2v-1a2 2 0 0 1 2-2h2a4 4 0 0 0 4-4 10 10 0 0 0-10-11z"/></svg><span>外观定制</span></button>
        <button class="api-cfg-cta" id="btnOpenSettingsModal" title="快速配置文本 LLM 与多模态模型 API"><svg class="ui-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.08a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.08a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg><span>模型 API 与设置</span></button>
        <button class="ghost" id="btnToggleChat" title="展开/收起右侧助手">Insight Agent</button>
      </div>
      <div class="topbar-progress" id="topbarProgress" aria-hidden="true"><div class="topbar-progress-fill" id="topbarProgressFill"></div></div>
    </header>
    <div class="stage" id="stage"><div class="stage-inner"><div class="panel">正在读取项目数据…</div></div></div>
  </main>

  <aside class="chat" id="chatPane">
    <div class="chat-h">
      <b>Insight Agent</b>
      <label class="toggle" title="启用 DSH/Tier1 文本模型润色回答"><input type="checkbox" role="switch" id="chatUseLlm"><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">DSH/Tier1 润色</span></label>
    </div>
    <div class="msgs" id="msgs">
      <div class="msg bot">可以直接问我当前 demo 的高光、机位、质检结果，或者在主界面直接用自然语言多轮改运镜。</div>
    </div>
    <div class="chips">
      <button>当前高光有哪些</button>
      <button>机位变体有哪些</button>
      <button>质检诊断</button>
      <button>AWP 开镜怎么回事</button>
    </div>
    <div class="chat-in">
      <input id="q" placeholder="问点什么，比如：shot_01 用了什么机位">
      <button class="ink" id="send">发送</button>
    </div>
  </aside>
</div>

<div class="modal-backdrop" id="settingsModal" role="dialog" aria-modal="true" aria-labelledby="settingsModalTitle">
  <div class="modal-win">
    <div class="modal-head">
      <div>
        <h2 id="settingsModalTitle">模型 API 与设置</h2>
        <div class="muted">分别填写「文本 LLM」和「多模态视觉/视频」两套 API，点预设自动填地址，直接粘贴 Key 保存即生效。</div>
      </div>
      <div class="row">
        <button class="tab-btn on" id="mTabAi" data-mtab="ai">AI 模型 API &amp; 分工</button>
        <button class="tab-btn" id="mTabEnv" data-mtab="env">本机环境 &amp; R18 自检</button>
        <button class="ghost" id="btnCloseSettingsModal" aria-label="关闭设置窗口"><svg class="ui-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg><span>关闭</span></button>
      </div>
    </div>
    <div class="modal-body" id="settingsModalBody"></div>
  </div>
</div>

<div class="modal-backdrop" id="renderModal" role="dialog" aria-modal="true" aria-labelledby="renderModalTitle">
  <div class="modal-win" style="max-width:880px">
    <div class="modal-head">
      <div>
        <h2 id="renderModalTitle">离线渲染 .mp4 — 渲染前须知与环境确认</h2>
        <div class="muted" id="renderModalSub">HLAE 启动时强制携带 -insecure +sv_lan 1 断开 Valve 服务器，请先阅读以下须知以保证高质量成片。</div>
      </div>
      <div class="row">
        <button class="ghost" id="btnRefreshPreflight"><svg class="ui-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><polyline points="21 3 21 9 15 9"/></svg><span>重新检测</span></button>
        <button class="ghost" id="btnCloseRenderModal" aria-label="关闭渲染确认窗口"><svg class="ui-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg><span>关闭</span></button>
      </div>
    </div>
    <div class="modal-body" id="renderModalBody"></div>
  </div>
</div>


<div class="drawer-backdrop" id="personalizeDrawer" role="dialog" aria-modal="true" aria-labelledby="personalizeTitle">
  <div class="drawer-win">
    <div class="drawer-head">
      <div>
        <h2 id="personalizeTitle">外观与个性定制</h2>
        <div class="muted">实时预览背景图、字号、字体与配色，点击保存后写入本地配置。</div>
      </div>
      <button type="button" class="ghost" id="btnClosePersonalize" aria-label="关闭外观定制面板">关闭</button>
    </div>
    <div class="drawer-body" id="personalizeBody"></div>
    <div class="drawer-foot">
      <button type="button" class="ghost" id="btnResetPersonalize">恢复默认</button>
      <button type="button" class="act" id="btnSavePersonalize"><svg class="ui-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg><span>保存到本地配置</span></button>
    </div>
  </div>
</div>

<div class="live-banner" id="liveBanner" role="status" aria-live="polite"></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script>
/* ===== Unified SVG Line Icons (24x24, stroke 1.75) & Standardized Data Formatters ===== */
const UI_ICONS = {
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.08a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.08a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-2.64-6.36"/><polyline points="21 3 21 9 15 9"/>',
  swap: '<polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/>',
  spark: '<path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z"/>',
  alert: '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
  bolt: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
  ban: '<circle cx="12" cy="12" r="9"/><line x1="5.6" y1="5.6" x2="18.4" y2="18.4"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  x: '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
  film: '<rect x="2" y="4" width="20" height="16" rx="2"/><line x1="7" y1="4" x2="7" y2="20"/><line x1="17" y1="4" x2="17" y2="20"/><line x1="2" y1="12" x2="22" y2="12"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/>',
  plug: '<path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8H6v4a6 6 0 0 0 12 0V8z"/>',
  shield: '<path d="M12 2l7 4v6c0 5-3.5 8.5-7 10-3.5-1.5-7-5-7-10V6l7-4z"/>',
  palette: '<circle cx="13.5" cy="6.5" r="1.2"/><circle cx="17.5" cy="10.5" r="1.2"/><circle cx="8.5" cy="7.5" r="1.2"/><circle cx="6.5" cy="12.5" r="1.2"/><path d="M12 2a10 10 0 0 0 0 20 2 2 0 0 0 2-2v-1a2 2 0 0 1 2-2h2a4 4 0 0 0 4-4 10 10 0 0 0-10-11z"/>',
  image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>',
  sliders: '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
  users: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  clock: '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/>',
  compass: '<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
  trash: '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',
  chevronLeft: '<polyline points="15 18 9 12 15 6"/>',
  chevronRight: '<polyline points="9 18 15 12 9 6"/>',
  save: '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/>',
  mail: '<rect x="2" y="4" width="20" height="16" rx="2"/><polyline points="22,6 12,13 2,6"/>',
  send: '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
  copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  plus: '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
  layers: '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
  folderOpen: '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/><path d="M2 10h20"/>',
  locate: '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>',
  globe: '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>'
};
function ico(name, size=14){
  const p = UI_ICONS[name] || UI_ICONS.target;
  return `<svg class="ui-ico" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">${p}</svg>`;
}
function fmtDate(iso){
  if(!iso) return '—';
  const s = String(iso).replace('T',' ');
  return s.length >= 16 ? s.slice(0,16) : s;
}
function fmtDur(sec){
  const n = Number(sec);
  if(!Number.isFinite(n)) return '—';
  if(n < 60) return n.toFixed(1) + 's';
  const m = Math.floor(n/60), r = (n - m*60).toFixed(1).padStart(4,'0');
  return `${String(m).padStart(2,'0')}:${r}`;
}
function fmtScore(v){const n=Number(v);return Number.isFinite(n)?n.toFixed(1):'—';}
function fmtPct(v){const n=Number(v);return Number.isFinite(n)?(n<=1?n*100:n).toFixed(1)+'%':'—';}
function fmtBytes(b){
  const n=Number(b);if(!Number.isFinite(n)||n<0)return '—';
  if(n>=1073741824)return (n/1073741824).toFixed(2)+' GB';
  if(n>=1048576)return (n/1048576).toFixed(1)+' MB';
  if(n>=1024)return (n/1024).toFixed(1)+' KB';
  return n+' B';
}
function fmtMs(ms){const n=Number(ms);return Number.isFinite(n)?Math.round(n)+' ms':'—';}
function isNumericCol(label){
  return /(评分|得分|时长|击杀|段数|大小|体积|耗时|延迟|回合|Tick|变化|占比|帧|数量|分数|版本|秒|MB|ms|%|score|dur|kills)/i.test(String(label||''));
}


// ===== Helpers & Guizang Themes =====
const $=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
const el=html=>{const d=document.createElement('div');d.innerHTML=html.trim();return d.firstChild};

const GZ_THEMES=[
  {id:'midnight-ink',family:'magazine',name:'午夜墨（默认）',paper:'#0e0d0c',accent:'#d4a04a'},
  {id:'ink-classic',family:'magazine',name:'墨水经典',paper:'#f1efea',accent:'#111111'},
  {id:'indigo-porcelain',family:'magazine',name:'靛蓝瓷',paper:'#f1f3f5',accent:'#315d93'},
  {id:'forest-ink',family:'magazine',name:'森林墨',paper:'#f5f1e8',accent:'#2e6b4f'},
  {id:'kraft-paper',family:'magazine',name:'牛皮纸',paper:'#eedfc7',accent:'#9b5a2e'},
  {id:'dune',family:'magazine',name:'沙丘',paper:'#f0e6d2',accent:'#8f7650'},
  {id:'ikb',family:'swiss',name:'瑞士 · 克莱因蓝',paper:'#fafaf8',accent:'#002FA7'},
  {id:'safety-orange',family:'swiss',name:'瑞士 · 安全橙',paper:'#fafaf8',accent:'#FF6B35'},
];
function applyTheme(tid){
  const t=GZ_THEMES.find(x=>x.id===tid)||GZ_THEMES[0];
  document.documentElement.setAttribute('data-theme',t.id);
  document.documentElement.setAttribute('data-family',t.family);
  try{localStorage.setItem('cs2cam_gz_theme',t.id)}catch{}
  const box=$('#themeSwatches');
  if(box){
    box.innerHTML=GZ_THEMES.map(x=>`<button class="sw ${x.id===t.id?'on':''}" title="${esc(x.name)}" data-tid="${x.id}" style="background:${x.paper}"><span class="sw-dot" style="background:${x.accent}"></span></button>`).join('');
    box.querySelectorAll('.sw').forEach(b=>b.onclick=()=>applyTheme(b.dataset.tid));
  }
}
try{applyTheme(localStorage.getItem('cs2cam_gz_theme')||'midnight-ink')}catch{applyTheme('midnight-ink')}

/* ===== v3 Personalization Engine (Background Image, Font Size/Style, Custom Colors, Local Config) ===== */
const FONT_PRESETS = {
  editorial: {
    label: '刊物衬线',
    desc: '衬线标题 + 无衬线正文',
    head: "'Source Serif 4','Noto Serif SC','Source Han Serif SC','Songti SC',Georgia,serif",
    sans: "'Geist','DM Sans','PingFang SC','Hiragino Sans GB','Noto Sans SC','Microsoft YaHei UI',system-ui,sans-serif"
  },
  'studio-sans': {
    label: '工作室无衬线',
    desc: '利落清晰，适合长时剪辑',
    head: "'Geist','DM Sans','PingFang SC','Hiragino Sans GB','Noto Sans SC','Microsoft YaHei UI',system-ui,sans-serif",
    sans: "'Geist','DM Sans','PingFang SC','Hiragino Sans GB','Noto Sans SC','Microsoft YaHei UI',system-ui,sans-serif"
  },
  'serif-all': {
    label: '全衬线书卷',
    desc: '复古胶片与杂志气息',
    head: "'Source Serif 4','Noto Serif SC','Source Han Serif SC','Songti SC','STSong',Georgia,serif",
    sans: "'Noto Serif SC','Source Han Serif SC','Songti SC','STSong',Georgia,serif"
  },
  'mono-craft': {
    label: '等宽导演台本',
    desc: '时间码与参数极客质感',
    head: "'IBM Plex Mono','JetBrains Mono','Noto Sans SC',ui-monospace,Consolas,monospace",
    sans: "'IBM Plex Mono','JetBrains Mono','PingFang SC','Microsoft YaHei UI',ui-monospace,Consolas,monospace"
  },
  'rounded-warm': {
    label: '温润手账体',
    desc: '柔和易读，轻松日常感',
    head: "'PingFang SC','Microsoft YaHei UI','Hiragino Sans GB','Noto Sans SC',system-ui,sans-serif",
    sans: "'PingFang SC','Microsoft YaHei UI','Hiragino Sans GB','Noto Sans SC',system-ui,sans-serif"
  }
};
const ACCENT_SWATCHES = ['#d4a04a','#c95443','#4f8a6b','#2b5cc4','#c86d3b','#7b6ca8'];

let UI_PREFS = {
  language: 'zh',
  theme: 'midnight-ink',
  font_scale: 1.0,
  font_preset: 'editorial',
  custom_font: '',
  radius_preset: 'crisp',
  density: 'comfortable',
  custom_colors_enabled: false,
  accent_color: '#d4a04a',
  paper_color: '',
  surface_color: '',
  ink_color: '',
  bg_enabled: false,
  bg_filename: '',
  has_background: false,
  bg_overlay: 0.78,
  bg_blur: 4,
  bg_fit: 'cover',
  panel_opacity: 0.94
};
let UI_BG_VER = Date.now();

let STEP2_MODE = 'kills'; // 'kills' | 'full_round'
let ROUNDS_SUMMARY = null;
let FR_SELECTED_ROUND = null;
let FR_SELECTED_PLAYER = null;
let FR_ONLY_HIGHLIGHT = false;
let FR_PAGE_IDX = 0;
let FR_THEME_PROMPT = '';
let FR_INCLUDE_POV = false;

function _contrastOn(hex){
  if(!/^#[0-9a-fA-F]{6}$/.test(hex||'')) return '#0e0d0c';
  const r=parseInt(hex.slice(1,3),16), g=parseInt(hex.slice(3,5),16), b=parseInt(hex.slice(5,7),16);
  const lum=(0.299*r+0.587*g+0.114*b)/255;
  return lum>0.55?'#0e0d0c':'#fafaf8';
}

/* ===== Bilingual UI Language Engine (zh / en; preserves critical project identifiers & raw code/JSON) ===== */
let UI_LANG = 'zh';
const _I18N_CJK_RE = /[\u4e00-\u9fff]/;
const _I18N_ORIG_TEXT = new WeakMap();
const _I18N_ORIG_ATTR = new WeakMap();
const _I18N_ORIG_VAL = new WeakMap();
const _I18N_SKIP_TAGS = new Set(['SCRIPT','STYLE','TEXTAREA','CODE','PRE','SVG','NOSCRIPT']);
let _I18N_MUTATING = false;
let _I18N_RAF = 0;

const I18N_EXACT = {
  // Navigation & sections
  '快速出片': 'Quick Studio',
  '一键出片台': 'One-Click Studio',
  '总览仪表盘': 'Overview',
  '导演精调': 'Director Craft',
  '导演构图台': 'Director Stage',
  '创意导演预设': 'Creative Presets',
  '声明式配方工坊': 'Recipe Workshop',
  'AI 导演 & 审片': 'AI Director & QC',
  '偏好权重微调': 'Preference Tuner',
  '素材与诊断': 'Assets & Diagnostics',
  '高光列表': 'Highlights',
  '机位与变体': 'Cameras & Variants',
  '成片与拼图': 'Media & Proofs',
  '模型 API 与设置': 'Model API & Settings',
  '本地工具集': 'Local Tools',
  '社区与支持': 'Community & Support',
  '问题反馈': 'Feedback',
  '当前 Demo': 'Current Demo',
  '歸藏主题（dsh-guizang-design）': 'Theme (dsh-guizang-design)',
  '自定义背景 / 字体 / 配色': 'Background / Font / Colors',

  // Top bar & common actions
  '就绪': 'Ready',
  '处理中': 'Working',
  '处理中…': 'Working...',
  '渲染中': 'Rendering',
  '已完成': 'Done',
  '失败': 'Failed',
  'R18 离线安全': 'R18 Offline Safe',
  '打开成片目录': 'Open Output Folder',
  '打开成片文件夹': 'Open Output Folder',
  '未配模型 API · 点此 10 秒填写': 'No Model API · Quick Setup',
  '外观定制': 'Appearance',
  '正在读取项目数据…': 'Loading project data...',
  'DSH/Tier1 润色': 'DSH/Tier1 Polish',
  '发送': 'Send',
  '关闭': 'Close',
  '取消': 'Cancel',
  '取消任务': 'Cancel Task',
  '查看进度': 'View Progress',
  '知道了': 'Got It',
  '收起': 'Collapse',
  '复制': 'Copy',
  '删除': 'Delete',
  '应用': 'Apply',
  '重置': 'Reset',
  '恢复默认': 'Reset Defaults',
  '保存到本地配置': 'Save to Local Config',
  '重新检测': 'Re-check',
  '刷新': 'Refresh',
  '是': 'Yes',
  '否': 'No',
  '暂无数据': 'No data yet',
  '分': 'pts',
  '双开': 'DUAL',
  '多模': 'VIS',
  '文本': 'TXT',
  '视觉': 'VIS',
  '+ 展开': '+ Expand',
  '- 收起': '- Collapse',

  // Insight Agent
  '可以直接问我当前 demo 的高光、机位、质检结果，或者在主界面直接用自然语言多轮改运镜。': 'Ask about current demo highlights, camera rigs, or QC results — or refine cinematography in natural language on the main stage.',
  '当前高光有哪些': 'List current highlights',
  '机位变体有哪些': 'List camera variants',
  '质检诊断': 'QC diagnostics',
  'AWP 开镜怎么回事': 'How is AWP scope handled?',
  '问点什么，比如：shot_01 用了什么机位': 'Ask anything, e.g. what camera did shot_01 use?',

  // Modals & Personalize Drawer
  '分别填写「文本 LLM」和「多模态视觉/视频」两套 API，点预设自动填地址，直接粘贴 Key 保存即生效。': 'Configure Text LLM and Multimodal Vision/Video APIs separately. Click a preset to fill endpoints, paste your Key, and save.',
  'AI 模型 API & 分工': 'AI Model API & Routing',
  '本机环境 & R18 自检': 'Local Env & R18 Check',
  '离线渲染 .mp4 — 渲染前须知与环境确认': 'Offline Render .mp4 — Preflight & Notice',
  '一键运镜并渲染 .mp4 — 渲染须知与预检': 'Direct & Render .mp4 — Preflight & Notice',
  '直接渲染 .mp4 成片 — 渲染须知与预检': 'Render .mp4 Clips — Preflight & Notice',
  'HLAE 启动时强制携带 -insecure +sv_lan 1 断开 Valve 服务器，请先阅读以下须知以保证高质量成片。': 'HLAE launches strictly with -insecure +sv_lan 1 (offline). Please review these notices before rendering.',
  '正在执行离线环境与 VAC 断开预检…': 'Running offline environment & VAC isolation preflight...',
  '外观与个性定制': 'Appearance & Personalization',
  '实时预览背景图、字号、字体与配色，点击保存后写入本地配置。': 'Live preview background, font scale, typography, and colors. Save to persist locally.',
  '自定义背景图片': 'Custom Background Image',
  '自动保存在本地工作区': 'Saved in local workspace',
  '尚未导入背景图 · 支持 PNG / JPG / WebP': 'No background image yet · PNG / JPG / WebP',
  '导入本地图片': 'Import Local Image',
  '移除背景': 'Remove Background',
  '启用自定义背景图': 'Enable Custom Background',
  '遮罩浓度': 'Overlay Opacity',
  '背景模糊': 'Background Blur',
  '面板不透明度': 'Panel Opacity',
  '铺满裁剪': 'Cover',
  '完整居中': 'Contain',
  '字体大小与字体样式': 'Font Size & Typography',
  '精细缩放': 'Fine Scale',
  '自定义本机字体名（可选，如 霞鹜文楷 / HarmonyOS Sans SC）': 'Custom local font family (optional)',
  '留空使用上方预设字体': 'Leave blank to use preset font above',
  '覆盖自定义调色板': 'Custom Color Palette Override',
  '主题预设与自定义调色板': 'Theme Presets & Custom Palette',
  '主强调色': 'Accent Color',
  '画布底色': 'Canvas Background',
  '卡片底色': 'Surface Color',
  '文字主色': 'Primary Ink',
  '圆角与空间节奏': 'Corner Radius & Density',
  '紧凑 90%': 'Compact 90%',
  '标准 100%': 'Standard 100%',
  '舒适 110%': 'Comfort 110%',
  '大字 120%': 'Large 120%',
  '锐利 0px': 'Sharp 0px',
  '精致 4px': 'Crisp 4px',
  '柔和 8px': 'Soft 8px',
  '紧凑高效': 'Compact',
  '舒适均衡': 'Comfortable',
  '舒展杂志': 'Spacious',
  // Theme & font names
  '午夜墨（默认）': 'Midnight Ink (Default)',
  '墨水经典': 'Ink Classic',
  '靛蓝瓷': 'Indigo Porcelain',
  '森林墨': 'Forest Ink',
  '牛皮纸': 'Kraft Paper',
  '沙丘': 'Dune',
  '瑞士 · 克莱因蓝': 'Swiss · Klein Blue',
  '瑞士 · 安全橙': 'Swiss · Safety Orange',
  '刊物衬线': 'Editorial Serif',
  '衬线标题 + 无衬线正文': 'Serif headings + sans body',
  '工作室无衬线': 'Studio Sans',
  '利落清晰，适合长时剪辑': 'Crisp & clean for long editing sessions',
  '全衬线书卷': 'Book Serif',
  '复古胶片与杂志气息': 'Editorial film & magazine tone',
  '等宽导演台本': 'Mono Script',
  '时间码与参数极客质感': 'Timecode & technical telemetry feel',
  '温润手账体': 'Warm Rounded',
  '柔和易读，轻松日常感': 'Soft & relaxed readability',

  // Studio Hero & 4 Steps
  'CS2 导演剪辑台': 'CS2 Director Studio',
  '定制背景与外观': 'Customize Appearance',
  '把录像丢进来，选一段高光或挑一个完整回合，剩下的交给导演台。': 'Drop in a .dem replay, pick highlights or a full round, and let the Director Studio handle the rest.',
  '支持直接筛选多杀高光，也可以切换到「完整回合全景跟拍」分页浏览每位玩家的击杀明细，锁定一人从开局跟拍到回合结束。界面背景、字号与配色随时按你的手感定制。': 'Filter multi-kill highlights or switch to Full-Round Tracking to follow any player from freeze-time to round end. Customize theme, font, and layout anytime.',
  '导入录像': 'Import Demo',
  '挑选高光 / 完整回合': 'Pick Highlights / Full Round',
  '雷达与成片预览': 'Radar & Clip Preview',
  '多轮迭代留档': 'Multi-Turn Iterations',
  '已分析镜头': 'Analyzed Shots',
  '已渲染成片': 'Rendered Clips',
  '当前版本': 'Current Version',
  '平均构图分': 'Avg Framing Score',
  '来自 candidates.json 实算': 'Computed from candidates.json',
  '导入本地 Demo': 'Import Local Demo',
  '支持完美 / 5E / B5 / FACEIT / 官匹五大平台自动识别或手动指定；支持拖拽上传或本机路径引用': 'Auto-detects PWA / 5E / B5 / FACEIT / Valve MM; drag-drop upload or link local file path',
  'Demo 来源平台': 'Demo Platform',
  '自动识别（推荐 · 完美 / 5E / B5 / FACEIT / 官匹）': 'Auto-Detect (Recommended · PWA / 5E / B5 / FACEIT / Valve)',
  '完美世界（Perfect World / PWA）': 'Perfect World Arena (PWA)',
  '5E 对战平台（5EPlay）': '5EPlay Arena (5E)',
  'B5 对战平台（B5CSGO）': 'B5CSGO Arena (B5)',
  'FACEIT 国际平台（含加时与教练位过滤）': 'FACEIT (Overtime & Coach Slot Filtering)',
  '官匹（Valve Official MM）': 'Valve Official Matchmaking',
  '按所选平台重解析当前 Demo': 'Re-parse Demo with Platform',
  '按所选平台重新解析当前 Demo，清除热身/刀局/赛后战绩表与 world 断线击杀': 'Re-parse current demo using selected platform rules (filters warmup, knife rounds & disconnect noise)',
  '点这里选择本地 .dem 文件，或直接拖进来': 'Click to select a local .dem file, or drag & drop here',
  '上传后自动保存到 demos/ 并解析高光；单文件 ≤ 600 MB，超大录像建议用下方路径引用。': 'Saves to demos/ and analyzes highlights automatically (≤ 600 MB; use local path below for larger files).',
  '或者粘贴本机路径，如 D:\\CS2Demos\\match_dust2.dem': 'Or paste a local path, e.g. D:\\CS2Demos\\match_dust2.dem',
  '选择本地文件': 'Choose Local File',
  '自动解析高光': 'Auto-Analyze Highlights',
  '按路径导入': 'Import by Path',
  '发现 demos/ 目录已有：': 'Found in demos/:',
  '最近导入：': 'Recent imports:',
  '一键直接运镜': 'One-Click Direct & Compile',
  '换模型': 'Switch Model',
  '想怎么拍？比如：叙事感与故事主题更强，多静态变焦与一镜双物非重叠构图；或前几段克制慢推，尾杀慢动作终结。不填则直接按当前已选镜头编译。': 'Describe how you want it shot (e.g. narrative static zoom, dual-anchor depth, restrained slow push, slow-mo final kill). Leave blank to compile selected shots directly.',
  '叙事感 · 静镜变焦+一镜双物': 'Narrative · Static Zoom + Dual Depth',
  '希区柯克变焦 · 大师影院': 'Hitchcock Vertigo · Auteur Cinema',
  '动作片美学 · 视差/急推/荷兰角': 'Action Fury · Parallax / Crash Zoom / Dutch',
  '上帝 90° 战术俯拍': "90° God's-Eye Tactical Topdown",
  '高燃 + 慢动作': 'High-Energy + Slow-Mo',
  '一键运镜包含渲染 .mp4': 'Also render .mp4 after compile',
  '一键运镜并渲染 .mp4': 'Direct & Render .mp4',
  '高光击杀筛选': 'Highlight Kills',
  '完整回合全景跟拍': 'Full-Round Tracking',
  '完整回合 · 直至结束': 'Full Round · Until End',
  '从自动筛选的多杀与精彩击杀中勾选镜头，快速编排集锦或 30s 叙事大片。': 'Select auto-ranked multi-kills & clutches to build highlight reels or 30s cinematic edits.',
  '按回合分页查看每位玩家的击杀明细，选中一人从开局跟拍至回合结束，完整呈现动作与战术意图。': 'Browse every player kill per round and follow one player from start to round end.',
  '选择要参与运镜的击杀高光镜头': 'Select Highlight Shots to Compile',
  '全选': 'Select All',
  '仅多杀': 'Multi-Kills Only',
  '反选': 'Invert',
  '清空': 'Clear',
  '当前 Demo 还没有规划高光镜头，先在上方导入并自动解析，或直接切换到右侧「完整回合全景跟拍」。': 'No highlight shots planned for this demo yet. Import & analyze above, or switch to Full-Round Tracking.',
  '当前 Demo 还没有回合数据。请先在上方「01 导入本地 Demo」导入并解析录像，系统将自动读取全部回合每位玩家的击杀明细。': 'No round data yet. Import and analyze a .dem in Step 01 above to browse per-round player kills.',
  '本回合暂无击杀，可做战术走位与道具意图全程跟拍': 'No kills in this round — available for full-round tactical movement & utility tracking',
  '含 C4 关键事件': 'Includes C4 key events',
  '点击下方任意一位玩家卡片，即可对该玩家进行完整回合全程跟进与主题分镜编排': 'Click any player card below to direct a full-round follow camera for that player',
  '按本回合击杀排序': 'Sorted by round kills',
  '该阵营本回合无轨迹': 'No tracks for this side in this round',
  '将从开局解冻一直编排至本回合结束（不限时、自动避开赛后结算界面），完整展示走位、道具意图、接敌与残局收束。': 'Directs continuously from freeze-time end to round end (unlimited duration, skipping post-match overlay).',
  '附加第一人称 POV 轨道': 'Attach Isolated POV Pass',
  '全程意图与走位': 'Full-Round Intent & Pathing',
  '残局 C4 一镜双物': 'Clutch C4 Dual-Anchor Depth',
  '静镜变焦电影纪录': 'Static Zoom Cinema Doc',
  '默认采用 narrative_story 叙事导演 · 支持在下方 03 预览与 04 多轮继续精调': 'Uses narrative_story director by default · preview in Step 03 and refine in Step 04',
  '补充这回合想突出的主题与情绪（可选）：比如「完整展示残局绕后意图、假打牵制与 C4 同框，多静镜变焦少平移」': 'Optional theme or mood for this round (e.g. highlight lurk timing, fake execute & C4 dual framing with static zoom)',
  '高级功能（预设、变体、慢动作、运动模糊、重规划）': 'Advanced Options (Preset, Variant, Slowmo, Motion Blur, Re-plan)',
  '输出预设 Preset': 'Output Preset',
  'preview · 720p30 快速': 'preview · 720p30 Fast',
  'master · 1080p60 成片': 'master · 1080p60 Production',
  '多机位变体 Variant': 'Multicam Variant',
  '导演风格 Style': 'Director Style',
  'cinematic · 电影感': 'cinematic · Balanced Cinema',
  'narrative_story · 叙事故事（静镜变焦/一镜双物S级）': 'narrative_story · Narrative Story (Static Zoom / Dual Depth)',
  'auteur_cinema · 大师影院（希区柯克/库布里克/迪金斯/180°轴线）': 'auteur_cinema · Auteur Cinema (Hitchcock / Kubrick / Deakins / 180°)',
  'action_fury · 动作片美学（中心视焦/急推冲击/上帝俯拍/荷兰角）': "action_fury · Action Fury (Center-Trace / Crash Zoom / God's-Eye / Dutch)",
  'dynamic · 高燃动感': 'dynamic · High-Energy Dynamic',
  'tactical_ob · 战术全景': 'tactical_ob · Tactical Observer',
  '击杀慢动作 Slowmo': 'Kill Slow-Mo',
  '如 0.5（留空关闭）': 'e.g. 0.5 (blank = off)',
  '运动模糊倍率': 'Motion Blur Scale',
  '关闭 (0)': 'Off (0)',
  '最少击杀过滤': 'Min Kills Filter',
  '留空不限': 'Blank = no limit',
  '最小时长 (秒)': 'Min Duration (s)',
  '如 30': 'e.g. 30',
  '聚焦选手名 (可选)': 'Focus Player (Optional)',
  '留空全员': 'Blank = all players',
  '导出 Z 深度流 (DoF 后期)': 'Export Z-Depth Stream (DoF)',
  '编译前重新规划高光': 'Re-plan Before Compile',
  '允许隔离原生 POV': 'Allow Isolated Native POV',
  '一键预览': 'Instant Preview',
  '无需启动游戏，直接回放真实雷达机位轨迹、成片与拼图': 'Preview real radar camera paths, rendered clips, and contact sheets without launching CS2',
  '雷达预览': 'Radar Preview',
  '成片回放': 'Clip Playback',
  '分镜拼图': 'Proof Sheets',
  '渲染命令': 'Render Commands',
  '多轮提示词优化 & 版本回退': 'Multi-Turn Prompt Refinement & Rollback',
  '每次提交都会调用 DSH API 分析（无 Key 则本地规则兜底）并留存独立快照': 'Uses LLM Director (or offline deterministic rules if no Key) and saves versioned snapshots',
  '对当前预览还不满意？直接说，比如：再拉近一点，把尾杀改成 0.5x 慢动作，或者向右偏 15°。（Ctrl+Enter 快速提交）': 'Want to adjust this cut? Describe changes, e.g. tighter close-up, 0.5x slow-mo on final kill, or orbit right 15° (Ctrl+Enter to submit)',
  '再拉近一点': 'Closer Framing',
  '抬高一点': 'Higher Angle',
  '尾杀慢动作': 'Final-Kill Slowmo',
  '向左偏 15°': 'Orbit Left 15°',
  '重置基线': 'Reset Baseline',
  '自动重编译': 'Auto Recompile',
  '回退到此版本': 'Rollback Here',
  '还没有版本记录。点「一键直接运镜」或提交一轮优化后会自动创建。': 'No version snapshots yet. Click One-Click Direct or submit a refinement round to create one.',
  '双版本对比 Diff': 'Version Diff',
  '对比差异': 'Compare Diff',
  '选择任意两个版本点击「对比差异」，即可查看参数、机位和分数变化。': 'Pick any two versions and click Compare Diff to inspect parameter, camera, and score changes.',
  '当前 Demo 还没有编译后的运镜数据。先在上方「02 一键直接运镜」点一次生成。': 'No compiled camera paths yet. Run Step 02 One-Click Direct above first.',
  '相机 & FOV 锥': 'Camera & FOV Cone',
  '主角': 'Hero',
  '对手': 'Opponent',
  '播放轨迹': 'Play Path',
  '暂停': 'Pause',
  '实时机位遥测': 'Live Camera Telemetry',
  '进度': 'Progress',
  '综合评分': 'Total Score',
  '主体可见 / 净空': 'Visibility / Clearance',
  '构图 / 双人 / 流畅': 'Framing / Dual / Smooth',
  '微调覆盖': 'Manual Override',
  '这个 Demo 还没有已渲染的 .mp4 成片。': 'No rendered .mp4 clips for this demo yet.',
  '点击下方按钮弹出渲染须知并一键启动离线 HLAE 渲染，完成后将自动在此播放。': 'Click below to review preflight & launch offline HLAE rendering; clips will play here automatically.',
  '输出地址：': 'Output Path:',
  '当前渲染视频所在地址': 'Current rendered clip folder',
  '在资源管理器中定位此视频': 'Reveal clip in Explorer',
  '暂无 cuts_proof_sheet / contact_sheet 拼图。': 'No cuts_proof_sheet / contact_sheet images yet.',
  '返修新版': 'Auto-Fix Version',
  '推荐直接点击右侧按钮在 WebUI 弹窗确认须知后一键渲染；也可复制以下离线隔离命令到终端手动执行：': 'Click the button on the right to run preflight and render directly in WebUI, or copy the offline CLI commands below:',
  '干跑预检（不启动游戏）': 'Dry-Run Preflight (No CS2 Launch)',
  '正式渲染 + 后处理拼接': 'Render + Post-Process Assembly',
  '提交优化并生成新版本': 'Refine & Create New Version',
  '暂无差异数据': 'No diff data',
  '指标': 'Metric',
  '变化': 'Delta',
  '参数': 'Param',
  '分段': 'Segment',
  '变更': 'Change',
  '之前': 'Before',
  '之后': 'After',
  '两个版本的分段覆盖完全一致。': 'Segment overrides are identical between both versions.',
  '这段镜头暂无雷达轨迹数据。': 'No radar track data for this segment.',

  // Overview & 6 Perspectives
  '地图': 'Map',
  '回合 / 击杀': 'Rounds / Kills',
  '高光镜头': 'Highlight Shots',
  '6 大视角覆盖': '6 Perspective Families',
  '尚未规划多机位分镜。': 'No multicam storyboard planned yet.',
  '动静节奏分布': 'Motion vs Static Rhythm',
  '参考基线：远景 <10%、特写 >70%、动静切换率 ≥0.55。': 'Reference baseline: Far <10%, Close-up >70%, Static/Dynamic switch rate ≥0.55.',
  '全景视角 (panoramic)': 'Panoramic View (panoramic)',
  '越肩视角 (over_shoulder)': 'Over-the-Shoulder (over_shoulder)',
  '静态视角 (static)': 'Static Tripod (static)',
  '动态运镜 (dynamic_motion)': 'Dynamic Motion (dynamic_motion)',
  '敌人死亡视角 (enemy_death)': 'Enemy Death Angle (enemy_death)',
  '第一视角 (first_person)': 'First-Person POV (first_person)',
  '创意导演预设（内置 + 自定义）': 'Creative Director Presets (Built-in + Custom)',
  '+ 创建自定义创意导演预设': '+ New Creative Preset',
  '隔离原生POV': 'Isolated Native POV',
  '零第一人称': 'Zero First-Person',
  '应用到出片台': 'Apply to Studio',

  // Built-in Creative Presets (backend CREATIVE_PRESETS)
  '多视角30s+多杀电影创意': 'Multi-Angle 30s+ Cinema',
  '严禁记录1K单杀（min_kills>=2）；所有成片输出硬性延长至>=30s；打破纯杀手围绕视角，融合特写主体优先（下调纯远景占比）、敌人被击杀纯视角、近距纯静态三脚架、首杀/末杀「螳螂捕蝉黄雀在后」一前一后双人照面动静态镜头、越肩、全景与独立Pass原生第一视角。': 'Excludes 1K single kills (min_kills>=2); extends every edit to >=30s. Blends close-up subject priority, enemy-death cuts, static close tripods, predator-prey dual-framing openers/closers, over-shoulder, panoramic establishing, and isolated native POV pass.',
  '20s+单事件分镜头': '20s+ Single-Event Storyboard',
  '单事件>=20s实景固定机位+创造性动态运镜分镜（不含单杀）。': 'Single event >=20s combining fixed map architectural angles with dynamic dolly/arc motion (no 1K single kills).',
  '叙事混剪': 'Narrative Mix',
  '主角瞄准跟拍+被击杀者多角度反打，零炫技运镜。': 'Restrained hero aim tracking paired with multi-angle victim reaction cuts — zero gimmicky camera spin.',
  '全击杀多角度分镜成片': 'All-Kills Full Storyboard',
  '覆盖指定玩家全部击杀并拼接为完整视频。': 'Covers every kill by the target player across the match and assembles a complete multi-angle montage.',
  'v1.0.0 专业影视大师混剪': 'v1.0.0 Master Cinema Mix',
  '融合好莱坞与国际大师级实拍手法：库布里克一点透视对称走廊、希区柯克 Vertigo 光学滑动变焦、斯皮尔伯格/卡隆连续长镜头环绕、迪金斯前景视差横移揭示、上帝 90° 战术俯拍、虫视史诗仰拍与荷兰角张力推进，严守 180° 轴线防跳轴与视线留白构图。': "Combines master cinematography techniques: Kubrick one-point symmetry, Hitchcock optical Vertigo Dolly Zoom, Spielberg/Cuaron oner arc, Deakins parallax trucking, 90° God's-Eye topdown, worm's-eye monument, and Dutch tilt — strictly enforcing the 180° axis rule and look-space framing.",

  // Creative Preset Workshop
  '创意导演预设工坊': 'Creative Director Preset Workshop',
  '自定义创意导演预设工坊（结构化镜头问答 + 视频模板扒谱 + AI 纠错编排）': 'Custom Creative Preset Workshop (Structured Q&A + Video Template Extraction + AI Review)',
  '无需对着空框瞎写：逐题填清镜头标准，或导入参考视频模板，系统生成标准 JSON 并交由 AI 校验冲突、修正参数后直接可用。': 'No blank-box guesswork: answer the structured shot questions or import a reference video, then let AI validate conflicts and produce a ready-to-use preset JSON.',
  '配置双模型 API': 'Configure Dual-Model API',
  'Stage 1 · 多模态视觉模型（看片扒谱）': 'Stage 1 · Multimodal Vision Model (Video Analysis)',
  '职责：观看导入的参考视频（本地文件抽 3×3 联系表 + 光流，或公网直链直接传 video_url），提取动静比、平均单镜时长、特写/远景比例、视角组合与画面情绪，自动填入下方表单。': 'Role: Analyzes the imported reference video (3x3 contact sheet + optical flow locally, or direct video_url) to extract static/dynamic ratio, shot pacing, close-up/wide ratios, perspectives & mood, auto-filling the form below.',
  'Stage 2 · 文本大语言模型（编排与纠错）': 'Stage 2 · Text LLM (Planning & Conflict Audit)',
  '职责：合并你的结构化问答 + Stage 1 视觉扒谱摘要，自动检查字段冲突（如特写+远景占比超界、需第一视角却未开隔离 Pass、风格词冲突），逐条输出纠错日志并生成标准 JSON。': 'Role: Merges your Q&A answers with Stage 1 visual notes, catches parameter conflicts (e.g. close-up + wide ratio overflow, POV without isolated pass), logs corrections, and emits clean JSON.',
  '可选：导入参考视频模板（让多模态模型先看片填表）': 'Optional: Import Reference Video Template (Auto-Fill Form via Vision AI)',
  '粘贴本机参考视频路径 (.mp4/.mov/.mkv) 或公网 .mp4 直链 URL': 'Paste local video path (.mp4/.mov/.mkv) or public .mp4 video_url',
  '上传本地视频': 'Upload Local Video',
  '多模态扒谱 + AI 填表': 'Extract Style + Auto-Fill',
  '支持 ≤120MB 本地视频一键上传，或直接填超大本地路径 / OSS 视频直链；无多模态 Key 时自动走本地光流切点提取，不报错不阻塞。': 'Upload local videos ≤120 MB or paste a large local path / OSS URL. Automatically falls back to local optical-flow cut detection if no Vision API Key is set.',
  '预设名称、ID 与导演主题定位': 'Preset Name, ID & Director Theme',
  '预设中文名称': 'Preset Display Name',
  '如：慢镜电影叙事 · 狙击仪式': 'e.g. Slow-Mo Cinema · Sniper Ritual',
  '唯一英文 ID（可留空自动生成）': 'Unique ID (optional, auto-generated)',
  '如：sniper_cinema': 'e.g. sniper_cinema',
  '核心导演主题': 'Core Director Theme',
  '电影叙事凝视': 'Cinematic Narrative Gaze',
  '高燃多杀集锦': 'High-Energy Multi-Kill Reel',
  '狙击仪式感': 'Sniper Ritual',
  '残局心理悬疑': 'Clutch Psychological Tension',
  '战术上帝纵览': 'Tactical Overhead Overview',
  '自定义主题': 'Custom Theme',
  '筛选门槛与基底方案': 'Thresholds & Base Variant',
  '最少击杀数 (1–5)': 'Min Kills (1–5)',
  '成片目标最小时长 (秒)': 'Target Min Duration (s)',
  '基础导演风格': 'Base Director Style',
  'narrative_story · 叙事静镜变焦': 'narrative_story · Static Zoom Narrative',
  'auteur_cinema · 大师影院（希区柯克/库布里克/迪金斯）': 'auteur_cinema · Auteur Cinema (Hitchcock / Kubrick / Deakins)',
  'action_fury · 动作片美学（中心视焦/急推/荷兰角）': 'action_fury · Action Fury (Center-Trace / Crash Zoom / Dutch)',
  'cinematic · 电影感均衡': 'cinematic · Balanced Cinema',
  '基底多机位变体': 'Base Multicam Variant',
  '景别比例控制（特写 vs 远景）': 'Framing Ratios (Close-up vs Wide)',
  '特写主体目标占比 (0.10–0.90)': 'Target Close-up Ratio (0.10–0.90)',
  '纯远景上限占比 (0.05–0.60)': 'Max Far-Wide Ratio (0.05–0.60)',
  '击杀慢动作建议倍率（留空关闭）': 'Suggested Kill Slow-Mo (blank = off)',
  '如 0.5 或 0.35': 'e.g. 0.5 or 0.35',
  '成片一句话简介（选填）': 'One-Line Summary (Optional)',
  '留空由 AI 按问题自动润色': 'Leave blank for AI auto-summary',
  '必须包含的视角家族': 'Required Perspective Families',
  '全景视角（交代地形与阵型）': 'Panoramic (Map Layout & Formation)',
  '静态三脚架 / 静镜光学变焦': 'Static Tripod / Optical Zoom',
  '越肩视角（贴身枪口压迫感）': 'Over-the-Shoulder (Muzzle Tension)',
  '敌人死亡反打视角': 'Enemy Death Reaction Cut',
  '隔离原生第一视角（独立 Pass）': 'Isolated Native First-Person Pass',
  '动态推进 / 弧线滑轨运镜': 'Dynamic Push / Arc Dolly Motion',
  '进阶构图与安全规则': 'Advanced Framing & Safety Rules',
  '首末杀强制双人照面': 'Dual-Framing on First/Last Kill',
  '包含零位移纯静镜': 'Include Zero-Motion Static Lock',
  '包含敌人倒地纯特写': 'Include Victim Fall Close-up',
  '允许隔离原生 POV Pass': 'Allow Isolated Native POV Pass',
  '勾选第一视角时会自动走独立隔离 Pass，严格规避 AWP 开镜错位。': 'Enabling first-person automatically uses an isolated pass to avoid AWP scope misalignment.',
  '节奏关键词与避坑禁忌': 'Pacing Keywords & Avoidances',
  '期望的运镜节奏 / 镜头情绪关键词（逗号分隔）': 'Desired Pacing / Mood Keywords (comma-separated)',
  '绝对不要出现的画面 / 避坑禁忌（逗号分隔）': 'Visual Avoidances / Taboos (comma-separated)',
  '如：零抖动, 光学变焦, 长焦压缩, 尾杀慢动作': 'e.g. zero shake, optical zoom, telephoto compression, final slow-mo',
  '如：禁止快速甩镜, 避开烟雾遮挡, 减少远景航拍': 'e.g. no whip pans, avoid smoke occlusion, fewer far aerials',
  '① 生成标准 JSON 并交由 AI 编排纠错': '1. Generate Standard JSON & AI Review',
  '② 保存预设到本地': '2. Save Preset Locally',
  '保存并立即应用到一键出片台': 'Save & Apply to Studio',
  '保存路径：': 'Save Path:',
  '标准预设 JSON（可手动微调）': 'Standard Preset JSON (Editable)',
  'AI 编排总结 & 纠错记录': 'AI Planning Summary & Corrections',
  '未检测到参数冲突，所有字段均符合安全与构图约束。': 'No parameter conflicts detected — all fields satisfy safety and framing constraints.',
  'Stage 1 视觉扒谱摘要：': 'Stage 1 Vision Extraction Summary:',
  '填写上方 Q1–Q6 问题（或先导入参考视频模板），点击「① 生成标准 JSON 并交由 AI 编排纠错」，系统会自动生成标准 JSON 并列出所有纠错与优化建议。': 'Fill in Q1–Q6 above (or import a reference video), then click "1. Generate Standard JSON & AI Review" to generate validated JSON and review notes.',
  '载入表单': 'Load into Form',

  // Recipe Workshop & 13 Built-in Recipes
  '声明式运镜配方工坊': 'Declarative Camera Recipe Workshop',
  '自然语言生成声明式配方': 'Generate Recipe from Natural Language',
  '例：贴地低机位缓推主角特写，长焦 52° 压缩': 'e.g. low-angle slow push close-up on hero, 52° telephoto compression',
  '生成 JSON': 'Generate JSON',
  '生成并保存': 'Generate & Save',
  'JSON 编辑 & BVH 校验': 'JSON Editor & BVH Audit',
  'Schema + BVH 审计': 'Schema + BVH Audit',
  '保存配方': 'Save Recipe',
  '点击「Schema + BVH 审计」开始检验。': 'Click "Schema + BVH Audit" to validate.',
  '迪金斯前景视差横移揭示（Parallax Trucking）': 'Deakins Foreground Parallax Reveal (Parallax Trucking)',
  '电影摄影大师分层视差横移手法：眼平高度长焦匀速横轨（侧移 -128u→+56u），自然掠过墙角、箱体或门框等前景遮挡物，以强烈三维空间纵深“揭示”主角与对手对峙。': 'Layered eye-level telephoto lateral dolly (-128u to +56u) gliding past foreground cover (walls, crates, doorframes) to reveal hero vs opponent with strong 3D depth.',
  '一镜双物叙事景深（非重叠S级）': 'Dual-Anchor Narrative Depth (Non-Overlapping S-Tier)',
  '高阶叙事构图：零位移静态景深机位搭配平滑焦距推进（74°→54°），侧移分离前景与后景双关键物体（玩家+C4/枪械/道具/阵亡敌人）使二者清晰同框且零重叠。': 'Zero-translation static depth lock with smooth optical zoom (74°→54°), laterally separating foreground and background anchors (player + C4/weapon/victim) with zero overlap.',
  '荷兰角倾斜残局压迫（Dutch Roll）': 'Dutch Angle Clutch Tension (Dutch Roll)',
  '电影级荷兰角倾斜构图（Dutch Angle）：机位贴近低中位并引入平滑可控的水平轴倾角（-10°→+4°）同步长焦推进，用倾斜地平线放大残局不安感、偷袭突变与破点冲击力。': 'Low-mid canted horizon roll (-10°→+4°) synchronized with telephoto push-in to heighten clutch unease, ambush shock, and entry impact.',
  "上帝视角 90° 战术几何俯拍（God's-Eye）": "90° God's-Eye Tactical Geometry Topdown",
  "动作片与建筑摄影经典垂直上帝视角（God's-Eye Tracking）：悬停于战场正上方高空平缓平移并微幅旋转，把对枪走位、交叉火力与烟闪道具变成清晰的建筑几何编舞。": "Classic vertical God's-Eye tracking hovering overhead with smooth lateral drift and subtle rotation, turning duels, crossfires, and utility into crisp architectural choreography.",
  '希区柯克滑动变焦（Vertigo 空间挤压）': 'Hitchcock Dolly Zoom (Vertigo Compression)',
  '经典好莱坞滑动变焦（Vertigo / Jaws）：机位物理后拉同时镜头按严格三角光学公式反向收窄焦距，锁定主角屏幕占比几乎不变而背景建筑骤然逼近压缩，制造极强心理震撼与绝杀宿命感。': 'Physical camera pullback paired with inverse FOV narrowing via D(t)*tan(FOV/2)=const, locking subject scale while warping background architecture.',
  '贴身纯静镜三脚架': 'Intimate Static Tripod Lock',
  '零位移高主体占比静镜：把动静节奏留给选手自身的闪身与拉枪动作，适合静动切点对比。': 'Zero-motion high-prominence static lock letting player peeks and flicks drive the rhythm.',
  '库布里克一点透视对称跟拍（One-Point Steadicam）': 'Kubrick One-Point Symmetry Steadicam',
  '斯坦利·库布里克标志性一点透视对称构图：零侧偏严格居中沿走廊/瞄准轴线丝滑推进，用冷峻克制的建筑对称透视强化肃杀感与空间宿命感，极度适配长廊、中路与管道突破。': 'Strict zero-offset centered Steadicam glide along corridors and sightlines, leveraging stark architectural symmetry for mid, banana, and hall pushes.',
  '对枪侧翼匀速滑轨': 'Lateral Duel Glide',
  '沿对枪连线侧方平行滑移的电影滑轨机位，呈现闪身急停与双人拉枪对峙的空间距离感。': 'Smooth lateral slider running parallel to the duel line to showcase counter-strafing and engagement spacing.',
  '低机位紧贴推镜特写': 'Low-Angle Push Close-up',
  '贴近膝部高度的电影感缓推特写，强化主角枪口与步伐压迫感，适配爆发近战与推进瞬间。': 'Knee-height cinematic slow push-in emphasizing muzzle pressure and aggressive entry momentum.',
  '叙事静镜光学变焦': 'Narrative Static Optical Zoom',
  '电影叙事镜头语言：零位移锁定三脚架搭配平滑光学焦距推拉（82°→50°），取消无意义平移与抖动，强化电影叙事凝视感。': 'Zero-translation locked tripod paired with smooth optical zoom (82°→50°), eliminating idle camera drift for a focused cinematic gaze.',
  '战术斜俯视全景建立': 'Overhead Tactical Establishing Sweep',
  '精炼高空战术全景机位：控制机高避开室内顶棚，缓速扫过双方交火中点交代阵型与站位。': 'Ceiling-safe elevated establishing sweep gliding slowly over the engagement midpoint to clarify team spacing.',
  '长焦伏击双人照面（静镜）': 'Telephoto Predator-Prey Ambush (Static)',
  '「螳螂捕蝉黄雀在后」长焦压缩静镜：零位移三脚架锁在前景角色肩后侧方，同框压出前景与后景对手的对枪张力。': "Zero-motion telephoto static lock over the foreground player's shoulder compressing foreground and background duelists into one tense frame.",
  '敌人倒地特写缓推': 'Victim Fall Dramatic Push',
  '纯被击杀者视角近距特写：从前侧方贴近敌方躯干，随命中瞬间长焦微推进记录倒地冲击力。': 'Close front-side victim framing with a subtle telephoto push on impact to capture elimination weight.',

  // Preference Tuner
  '本地偏好权重微调器': 'Local Preference Weight Tuner',
  '状态': 'Status',
  '累计事件': 'Total Events',
  '切换 / 评分': 'Switches / Ratings',
  '有效样本': 'Valid Samples',
  '本地偏好权重（仅本地存储，不削弱 65 分 BVH 安全闸 · 支持滑块或键盘直接输入精准数值）': 'Local Preference Weights (stored locally; never weakens the 65-pt BVH safety gate · drag slider or type exact numbers)',
  '启用偏好权重': 'Enable Preference Weights',
  '一键拟合': 'Auto-Fit',
  '保存权重': 'Save Weights',
  '构图权重': 'Framing Weight',
  '双人同框': 'Dual Framing',
  '流畅度': 'Smoothness',
  '特写偏置': 'Close-up Bias',
  'FOV 偏置': 'FOV Bias',
  '提示：可直接在右侧输入框用键盘键入精确数字（支持小数），滑块会同步联动，点击「保存权重」立即生效。': 'Tip: Type exact numeric values (decimals supported) in the right-hand boxes to sync sliders, then click "Save Weights" to apply.',
  '构图权重数值': 'Framing weight value',
  '双人同框权重数值': 'Dual framing weight value',
  '流畅度权重数值': 'Smoothness weight value',
  '特写偏置数值': 'Close-up bias value',
  'FOV 偏置数值': 'FOV bias value',

  // Director Stage
  '暂无 candidates.json，请先在「一键出片台」点击一键直接运镜。': 'No candidates.json yet. Run One-Click Direct on the Studio page first.',
  '雷达轨迹（绿主角 · 红对手 · 金/蓝/绿 Top-3）': 'Radar Tracks (Green Hero · Red Opponent · Gold/Blue/Green Top-3)',
  'BVH 已启用': 'BVH Active',
  '微调 & 声明式配方覆盖': 'Fine-Tune & Recipe Override',
  '偏航 (yaw)': 'Yaw Offset',
  '高度 (height)': 'Height Offset',
  '视场 (FOV)': 'Field of View (FOV)',
  '绑定配方': 'Bind Recipe',
  '（沿用原模板）': '(Keep Current Template)',
  '锁定此段': 'Lock Segment',
  '保存微调': 'Save Override',
  '重编译此镜头': 'Recompile Shot',
  '可见 / 视锥 / 净空': 'Vis / Frustum / Clear',

  // AI Studio
  'AI 导演 & 视觉审片台': 'AI Director & Visual QC Studio',
  '一句话导演编排': 'One-Sentence AI Director',
  '例：前半段压抑慢推，最后一杀双人照面特写加慢动作': 'e.g. tense slow push early, then dual-framing close-up + slow-mo on the final kill',
  '生成方案': 'Generate Plan',
  '生成并应用': 'Generate & Apply',
  '等待输入…': 'Waiting for input...',
  '报错人话诊断': 'Plain-Language Error Diagnostics',
  '粘贴 console.log 或留空直接诊断当前 Demo': 'Paste console.log or leave blank to diagnose current Demo',
  '开始诊断': 'Diagnose',
  '等待诊断…': 'Waiting for diagnostics...',
  'Proof 拼图审美复核': 'Proof Sheet Visual Review',
  '暂无拼图': 'No proof sheets yet',
  '审片分析': 'Review Quality',
  '审片并返修重编译': 'Review & Auto-Fix Recompile',
  '支持百炼 Qwen / 豆包 / Gemini；无 Key 自动降级本地像素 QC。': 'Supports Bailian Qwen / Doubao / Gemini; automatically falls back to local pixel QC without an API Key.',
  '参考视频 → 配方导出（支持视频直链）': 'Reference Video → Recipe Export (video_url)',
  '本机视频路径，或公网 .mp4 / OSS / CDN 直链 URL（免下载免截图）': 'Local video path or public .mp4 / OSS / CDN direct URL',
  '配方名（可选）': 'Recipe Name (Optional)',
  '写入 recipes/': 'Save to recipes/',
  '提取并导出 JSON': 'Extract & Export JSON',
  '公网直链自动走 video_url（推荐百炼 Qwen3.8-Omni / Qwen4-35B）；本地大视频自动抽 3×3 分镜图 + 光流。': 'Public URLs use direct video_url (Qwen3.8-Omni / Qwen4-35B recommended); local videos use 3x3 storyboard frames + optical flow.',

  // Highlights & Cameras & Variants
  '高光镜头列表': 'Highlight Shot List',
  '高光镜头列表（点 ID 看明细）': 'Highlight Shots (Click ID for Details)',
  '机位方案与变体': 'Camera Rigs & Variants',
  '多机位变体（内置 + 用户自定义）': 'Multicam Variants (Built-in + Custom)',
  '每项均附清晰用途注释，方便在一键出片台精准挑选；支持直接应用或新建自己的专属机位方案。': 'Each variant includes clear usage notes for One-Click Studio. Apply directly or create your own custom 3-beat rig.',
  '+ 新建多机位方案': '+ New Multicam Variant',
  'ID / 来源': 'ID / Source',
  '用途注释': 'Usage Notes',
  '三段机位（建立 → 动作 → 收尾）': '3-Beat Rigs (Establish → Action → Reaction)',
  '设为当前变体': 'Set as Active Variant',
  '默认禁用 campath 版 pov_fp / pov_victim（AWP 开镜错位，见 docs/awp-scope-diagnosis.md）；cinema_30s 创意模式使用独立 Pass 的原生双流 native_pov（spec_mode 2 + pov 流）安全呈现第一视角。': 'Campath pov_fp / pov_victim are disabled by default (AWP scope offset — see docs/awp-scope-diagnosis.md). cinema_30s uses an isolated native_pov pass (spec_mode 2) for safe first-person cuts.',
  '经典三段跟拍（第三人称建立→自动动作→第三人称收尾，稳妥通用）': 'Classic 3-Beat Follow (Third-Person Establish → Auto Action → Third-Person Close)',
  '经典跟拍（第三人称建立→动作→收尾）': 'Classic Follow (Third-Person Establish → Action → Reaction)',
  '第二人称对峙（侧向跟拍+受害者肩后反看杀手，强化压迫感）': 'Second-Person Standoff (Lateral Track + Over-Victim-Shoulder Lookback)',
  '第二人称对峙（受害者肩后看向击杀者）': 'Second-Person Standoff (Over Victim Shoulder Looking at Killer)',
  '死亡镜头（动作后环绕倒地对手收尾，突出击杀落点）': 'Deathcam Finish (Action → Orbit Fallen Victim)',
  '死亡镜头（动作后环绕倒下的受害者）': 'Deathcam (Orbit Fallen Victim After Kill)',
  'OB 战术航拍（高空斜俯视全程纵览双方走位与阵型）': 'OB Tactical Aerial (Elevated Drone Overview Throughout)',
  'OB 航拍（高空斜俯视全程跟拍）': 'OB Aerial (Elevated Drone Follow)',
  '动感混合（侧跟切入→环绕动作→死亡镜头收尾）': 'Dynamic Hybrid (Side Track → Orbit Action → Deathcam)',
  '混合（侧跟→环绕→死亡镜头）': 'Hybrid (Side Track → Orbit → Deathcam)',
  '宿命对决（双人侧面对枪同框→阵亡最后一眼特写）': 'Fated Showdown (Side Dual-Framing → Final Death Gaze)',
  '宿命对决（侧面双人对枪→阵亡最后一眼）': 'Showdown (Lateral Duel → Final Death Gaze)',
  '战场史诗（OB 航拍建立→双人侧面对枪→阵亡最后一眼）': 'Warzone Epic (OB Aerial → Lateral Duel → Final Death Gaze)',
  '战场史诗（OB航拍→侧面双人对枪→阵亡最后一眼）': 'Warzone Epic (OB Aerial → Lateral Duel → Final Death Gaze)',
  '最后一眼（对手视角起手→环绕跟拍→阵亡特写凝视）': 'Last Look (Opponent POV Opener → Orbit → Death Gaze)',
  '最后一眼（第二人称对峙→环绕跟拍→阵亡最后一眼）': 'Last Look (Second-Person Opener → Orbit → Death Gaze)',
  '叙事混剪（主角瞄准跟拍+对手多角度反打，零炫技稳重叙事）': 'Narrative Mix (Hero Aim Follow + Multi-Angle Victim Counter-Cuts)',
  '叙事混剪（主角瞄准跟拍+被击杀者多角度机位，零炫技运镜）': 'Narrative Mix (Hero Aim + Multi-Angle Victim Cuts, Zero Gimmicks)',
  '20s+单事件分镜（地图固定景别+弧线推拉，禁单杀）': '20s+ Storyboard (Fixed Map Spots + Dolly Arc, No 1K)',
  '20s+单事件分镜头（地图实景固定机位+创造性运镜，无单杀、多杀完整）': '20s+ Storyboard (Fixed Architectural Angles + Dynamic Arc, Multi-Kills)',
  '全击杀串联成片（覆盖指定玩家全部击杀并拼接完整视频）': 'All-Kills Montage (Every Kill by Target Player Assembled)',
  '全击杀多角度分镜成片（覆盖指定玩家全部击杀，逐杀多角度切镜并拼接成完整视频）': 'All-Kills Storyboard (Every Kill by Target Player, Multi-Angle Assembly)',
  '30s+电影多视角（禁1K，全景/静镜/越肩/反打/隔离原生POV全覆盖）': '30s+ Multi-Angle Cinema (No 1K · Panoramic / Static / OTS / Death / Isolated POV)',
  '多视角30s+多杀电影创意（禁1K｜硬性>=30s｜全景+静态+越肩+敌人死亡+第一视角+动态运镜）': '30s+ Multi-Angle Cinema (No 1K | >=30s | Full 6-Perspective Mix)',
  'v1.0.0 大师影院（库布里克对称透视→希区柯克滑动变焦→虫视史诗仰拍）': "v1.0.0 Auteur Film (Kubrick Symmetry → Hitchcock Vertigo → Worm's-Eye Monument)",
  'v1.0.0 大师影院（库布里克一点透视→希区柯克滑动变焦→虫视史诗仰拍）': "v1.0.0 Auteur Film (Kubrick Symmetry → Hitchcock Vertigo → Worm's-Eye Monument)",
  'v1.0.0 动作片美学（迪金斯视差揭示→昆汀急推冲击→荷兰角倾斜收尾）': 'v1.0.0 Action Master (Deakins Parallax → Crash Zoom Impact → Dutch Tilt)',
  '选择多机位变体以查看三段机位分工说明。': 'Select a multicam variant to view its 3-beat rig breakdown.',
  '按下面 4 个具体镜头问题填好各段机位模板与参数关键词，保存后会立刻出现在「一键出片台 → 多机位变体」下拉菜单中。': 'Fill in the 4 sections below to define your 3-beat camera rigs; once saved, it appears immediately in One-Click Studio → Multicam Variant.',
  '方案名称与唯一标识': 'Variant Name & ID',
  '方案中文名': 'Variant Display Name',
  '如：静镜狙击反打方案': 'e.g. Static Sniper Counter',
  '英文 ID（可留空自动生成）': 'ID (optional, auto-generated)',
  '如：sniper_counter': 'e.g. sniper_counter',
  '下拉框简短注释（显示给用户区分用途）': 'Short Dropdown Note (Usage Hint)',
  '如：静态拉焦起手→越肩压迫击杀→敌人倒地特写收尾': 'e.g. Static zoom opener → OTS kill → victim fall close-up',
  '三段镜头机位模板指定': '3-Beat Camera Template Assignment',
  '① 建立段 Establish（起手交代空间/站位）': '1. Establish Beat (Spatial Setup)',
  '② 动作高潮段 Action（交火/拉枪主镜头）': '2. Action Beat (Main Engagement)',
  '③ 收尾反应段 Reaction（击杀落点/余韵）': '3. Reaction Beat (Elimination Beat)',
  '景别构图与动静节奏倾向': 'Framing & Rhythm Preferences',
  '景别倾向': 'Framing Bias',
  '特写主体优先（紧贴人物）': 'Close-up Subject Priority',
  '中景均衡（人物与环境兼顾）': 'Balanced Medium Framing',
  '宏大远景（战术大场面）': 'Wide Tactical Scale',
  '动静节奏': 'Motion Rhythm',
  '静镜稳重（多三脚架/变焦）': 'Calm Static (Tripod / Optical Zoom)',
  '动静交替（慢推+定格）': 'Alternating (Slow Push + Hold)',
  '高燃快切（多滑轨/环绕）': 'High-Energy (Slider / Orbit)',
  '配套推荐导演风格': 'Recommended Director Style',
  '筛选条件与机位参数关键词': 'Filters & Camera Keywords',
  '建议最小时长 (秒，0不限)': 'Min Duration (s, 0 = none)',
  '机位参数关键词标签（逗号分隔）': 'Camera Parameter Tags (comma-separated)',
  '如：低机位, 长焦压缩, 零抖动, 双人同框, 尾杀反打': 'e.g. low-angle, telephoto, zero-shake, dual-framing, counter-cut',
  '优先双人同框构图': 'Prefer Dual-Framing',
  '保存并立即应用到出片台': 'Save & Apply to Studio',
  '本地持久化于': 'Saved locally at',

  // STAGE_TEMPLATE_OPTIONS labels
  '地图固定全景 (map_fixed_panorama)': 'Fixed Map Panorama (map_fixed_panorama)',
  '地图固定侧景 (map_fixed_lateral)': 'Fixed Map Lateral (map_fixed_lateral)',
  '低机位英雄定格 (map_fixed_low_hero)': 'Low Hero Monument (map_fixed_low_hero)',
  '叙事静镜光学变焦 (narrative_static_zoom)': 'Narrative Static Zoom (narrative_static_zoom)',
  '一镜双物叙事景深 (dual_anchor_depth)': 'Dual-Anchor Depth (dual_anchor_depth)',
  '零位移纯静态特写 (static_pure_closeup)': 'Static Pure Close-up (static_pure_closeup)',
  '螳螂捕蝉静态双人 (predator_prey_static)': 'Predator-Prey Static (predator_prey_static)',
  'OB 高空斜俯航拍 (ob_drone)': 'OB Drone Aerial (ob_drone)',
  '经典第三人称跟拍 (third_person)': 'Classic Third-Person (third_person)',
  '越肩压迫跟拍 (over_shoulder)': 'Over-the-Shoulder (over_shoulder)',
  '主角瞄准轴线跟拍 (hero_aim)': 'Hero Aim-Axis Follow (hero_aim)',
  '电影弧线推拉 (dolly_arc)': 'Cinematic Dolly Arc (dolly_arc)',
  '双人侧面对枪滑轨 (duel_side)': 'Lateral Duel Slider (duel_side)',
  '侧方平行跟拍 (tracking_side)': 'Parallel Side Track (tracking_side)',
  '低机位膝高缓推 (low_side_action)': 'Low Knee-Height Push (low_side_action)',
  '环绕跟拍 (orbit_track)': 'Orbit Track (orbit_track)',
  '主角近距特写 (hero_closeup)': 'Hero Close-up (hero_closeup)',
  '对手肩后反打 (second_person)': 'Over-Victim-Shoulder (second_person)',
  '对手高空俯拍 (victim_topdown)': 'Victim Topdown (victim_topdown)',
  '对手正面反打 (victim_front)': 'Victim Front Cut (victim_front)',
  '敌人倒地纯特写 (victim_death_pure)': 'Victim Fall Close-up (victim_death_pure)',
  '阵亡最后一眼 (death_eye)': 'Final Death Gaze (death_eye)',
  '死亡环绕镜头 (death_cam)': 'Deathcam Orbit (death_cam)',
  '希区柯克滑动变焦 (dolly_zoom_vertigo)': 'Hitchcock Dolly Zoom (dolly_zoom_vertigo)',
  '荷兰角倾斜压迫推镜 (dutch_tilt_tension)': 'Dutch Tilt Tension (dutch_tilt_tension)',
  '上帝 90° 垂直俯拍 (gods_eye_topdown)': "90° God's-Eye Topdown (gods_eye_topdown)",
  '库布里克一点透视长廊 (kubrick_corridor)': 'Kubrick One-Point Corridor (kubrick_corridor)',
  '斯皮尔伯格连续长镜头 (spielberg_oner_arc)': 'Spielberg Oner Arc (spielberg_oner_arc)',
  '昆汀/赖特急推冲击变焦 (crash_zoom_impact)': 'Crash Zoom Impact (crash_zoom_impact)',
  '虫视低角史诗仰拍 (worms_eye_monument)': "Worm's-Eye Monument (worms_eye_monument)",
  '迪金斯前景视差横移揭示 (parallax_cover_reveal)': 'Deakins Parallax Reveal (parallax_cover_reveal)',
  '自动适配（多杀环绕 / 单杀侧跟）': 'Auto (Orbit for Multi-Kill / Side Track for 1K)',

  // Media & Proofs
  '成片预览与拼图': 'Rendered Media & Contact Sheets',
  '当前 Demo 还没有渲染好的 .mp4 成片；可点击上方「打开成片文件夹」查看历史文件，或在「一键出片台」启动渲染。': 'No rendered .mp4 clips for this demo yet. Click "Open Output Folder" above to browse existing files, or start a render from One-Click Studio.',
  '镜头明细入口': 'Shot Details',
  '暂无镜头': 'No shots yet',
  '尚未生成成片目录': 'Output folder not created yet',

  // Model API & Settings
  'AI 模型 API & 任务分工（文本 LLM / 多模态视觉视频）': 'AI Model API & Routing (Text LLM / Multimodal Vision)',
  '懒人一键组合': 'One-Click Presets',
  '百炼 Realtime 双模 (Qwen3.8-Omni-Flash-Realtime · WebSocket)': 'Bailian Realtime Dual-Mode (Qwen3.8-Omni-Flash-Realtime · WebSocket)',
  '阿里云百炼全套 (Qwen4-35B + Qwen3.8-Omni)': 'Alibaba Bailian Full Suite (Qwen4-35B + Qwen3.8-Omni)',
  '省钱经典 (DeepSeek + 百炼 Qwen3.8-Omni)': 'Budget Classic (DeepSeek + Bailian Qwen3.8-Omni)',
  '两端同步 API Key': 'Sync API Key Both Ways',
  'A · 文本 LLM API': 'A · Text LLM API',
  'B · 多模态模型 API（视觉 / 视频）': 'B · Multimodal Vision / Video API',
  '负责：一键运镜编排 · 多轮提示词优化 · 自然语言配方 · 报错诊断问答': 'Handles: One-Click Directing · Multi-Turn Refinement · Natural Language Recipes · Error Q&A',
  '负责：成片/拼图审美审片 · 一键视觉返修 · 参考视频直链（video_url）扒谱': 'Handles: Clip/Proof Visual QC · Auto-Fix Recompile · Reference video_url Style Extraction',
  'API Key（留空保持已存密钥，直接粘贴即可用）': 'API Key (leave blank to keep saved key, or paste new key)',
  'API Key（留空保持已存密钥，百炼可与左侧共用同一把 sk- Key）': 'API Key (leave blank to keep saved key; Bailian shares the same sk- key)',
  '启用': 'Enable',
  '显': 'Show',
  '隐': 'Hide',
  '显示/隐藏': 'Show/Hide',
  '清除': 'Clear',
  '模型名 Model': 'Model Name',
  '协议格式': 'Protocol',
  'OpenAI 兼容（DeepSeek/百炼/火山/硅基）': 'OpenAI Compatible (DeepSeek / Bailian / Ark / SiliconFlow)',
  'OpenAI 兼容（百炼 Qwen / 豆包 / 硅基）': 'OpenAI Compatible (Bailian Qwen / Doubao / SiliconFlow)',
  '阿里云百炼 Realtime WebSocket（Qwen3.8-Omni-Flash-Realtime）': 'Alibaba Bailian Realtime WebSocket (Qwen3.8-Omni-Flash-Realtime)',
  'Base URL / WSS 地址（Realtime 可留空按 Workspace 自动拼接）': 'Base URL / WSS Endpoint (blank auto-builds for Realtime)',
  'https://api.deepseek.com/v1 或留空': 'https://api.deepseek.com/v1 or leave blank',
  'https://dashscope.aliyuncs.com/compatible-mode/v1 或留空': 'https://dashscope.aliyuncs.com/compatible-mode/v1 or leave blank',
  '百炼 Workspace ID（Realtime 可选）': 'Bailian Workspace ID (Optional for Realtime)',
  '留空走公共域名，或填 ws-xxxx': 'Leave blank for public endpoint, or enter ws-xxxx',
  'Realtime 地域': 'Realtime Region',
  '华北2（北京）cn-beijing': 'China North 2 (Beijing) cn-beijing',
  '新加坡 ap-southeast-1': 'Singapore ap-southeast-1',
  '高级选项（环境变量名 / 超时时间）': 'Advanced Options (Env Var / Timeout)',
  '备用环境变量名': 'Fallback Env Var',
  '超时（秒）': 'Timeout (s)',
  '测试文本 LLM 连通性': 'Test Text LLM Connection',
  '测试多模态连通性': 'Test Multimodal Connection',
  '填完后点「测试」可立刻测延迟与排错（支持未保存草稿）。': 'Click Test right after editing to check latency and diagnose errors (works on unsaved drafts).',
  '支持直传视频 video_url（免本地逐帧截图）': 'Direct video_url input (no local frame extraction)',
  '默认 FPS': 'Default FPS',
  '任务分工路由（谁负责哪个环节）': 'Task Routing (Slot Assignment)',
  '只填了多模态 Key？可以把文本任务也切到「复用多模态模型」。': 'Only have a Multimodal Key? Switch text tasks to "Reuse Multimodal Model".',
  '把自然语言要求转成分镜方案': 'Convert natural language brief into camera plan',
  '文本 LLM 负责': 'Text LLM',
  '复用多模态模型': 'Reuse Multimodal Model',
  '仅本地规则引擎': 'Local Rules Only',
  '多轮提示词优化': 'Multi-Turn Prompt Refinement',
  '连续对话微调并留档对比': 'Iterative refinement with versioned diffs',
  '自然语言生成配方': 'Natural Language Recipe Gen',
  '生成可复用的运镜 JSON': 'Generate reusable camera recipe JSON',
  '报错诊断 & 问答': 'Error Diagnostics & Q&A',
  '人话排障与 Insight Agent': 'Plain-language troubleshooting & Insight Agent',
  '成片 / 拼图审美审片': 'Clip / Proof Visual QC',
  '看画面挑构图问题并自动返修': 'Inspect frames for framing issues & auto-fix',
  '多模态模型负责': 'Multimodal Model',
  '仅本地像素 QC': 'Local Pixel QC Only',
  '参考视频扒谱导出': 'Reference Video Style Extraction',
  '直链 video_url 或本地视频提炼': 'Extract style from video_url or local clip',
  '仅本地光流提取': 'Local Optical Flow Only',
  '保存并立即生效': 'Save & Apply',
  '一键测试全部已填 API': 'Test All Configured APIs',
  '密钥仅存本机 config.json，接口绝不回显明文；百炼请用通用 sk- 按量 Key，勿混用 sk-sp-。': 'Keys stay strictly in local config.json and are never echoed back. For Bailian use a standard sk- pay-as-you-go key.',
  '本机环境与 R18 安全探测': 'Local Environment & R18 Safety Probe',
  '工作区目录': 'Workspace Dir',
  'Steam 目录': 'Steam Dir',
  '保存本机路径': 'Save Local Paths',
  'R18 只读探测': 'R18 Read-Only Probe',
  '运行 doctor': 'Run doctor',
  '运行 experience --check': 'Run experience --check',
  '点击探测或自检查看结果。': 'Click Probe or Check to view results.',
  // LLM Provider preset chips
  'DeepSeek 官方': 'DeepSeek Official',
  '极省主力': 'Cost-Effective',
  '阿里云百炼 · Qwen4-35B': 'Alibaba Bailian · Qwen4-35B',
  '¥0.4/¥2.4 按量': 'Pay-as-you-go',
  '阿里云百炼 · Qwen3.8-Flash': 'Alibaba Bailian · Qwen3.8-Flash',
  '长上下文': 'Long Context',
  '阿里云百炼 · Qwen3.8-Omni-Realtime': 'Alibaba Bailian · Qwen3.8-Omni-Realtime',
  'Realtime WebSocket 双模': 'Realtime WS Dual',
  'Realtime WS 多模态': 'Realtime WS Vision',
  '硅基流动 SiliconFlow': 'SiliconFlow',
  '国内按量': 'CN Pay-go',
  '火山方舟 · 豆包 Seed 2.1 Pro': 'Volcengine Ark · Doubao Seed 2.1 Pro',
  '国产旗舰': 'Flagship',
  '国产旗舰 VLM': 'Flagship VLM',
  '智谱 BigModel': 'Zhipu BigModel',
  '按量': 'Pay-go',
  '聚合按量': 'Aggregator',
  '自定义 OpenAI 兼容': 'Custom OpenAI-Compat',
  '阿里云百炼 · Qwen3.8-Omni-Flash': 'Alibaba Bailian · Qwen3.8-Omni-Flash',
  '推荐·支持视频直链': 'Rec · video_url',
  '阿里云百炼 · Qwen4-35B-A3B': 'Alibaba Bailian · Qwen4-35B-A3B',
  '极省·无声视频直链': 'Budget · video_url',
  '阿里云百炼 · Qwen4-Max': 'Alibaba Bailian · Qwen4-Max',
  '旗舰多模': 'Flagship Vision',
  '硅基流动 · Qwen-VL': 'SiliconFlow · Qwen-VL',
  '自定义多模态 API': 'Custom Vision API',
  '粘贴 sk-... 密钥': 'Paste sk-... API Key',
  '粘贴 sk-... 或 AIza... 密钥': 'Paste sk-... or AIza... API Key',
  '尚未填写 API Key（无 Key 时自动降级本地引擎）': 'No API Key set (automatically uses offline engine)',

  // Local Tools (insight.py tools())
  '本地确定性工具集': 'Local Deterministic Tools',
  '地图、回合、击杀与成片概览': 'Map, rounds, kills, and rendered clips overview',
  '查看高分高光镜头及评分': 'Inspect top-ranked highlight shots and scores',
  '查看单个镜头的机位、分段与时间点': 'Inspect camera segments, rigs, and timestamps for a shot',
  '列出多机位变体与非第一人称规则': 'List multicam variants and non-first-person rules',
  '检查渲染/质检/AWP 第一人称风险': 'Check render, QC, and AWP first-person scope risks',
  '查看导演构图 Top-3 候选、雷达坐标与微调覆盖': 'Inspect Top-3 director candidates, radar tracks, and overrides',
  '按关键词检索击杀事件': 'Search kill events by keyword',
  '用自然语言提问（默认本地离线路由，可选接入 Tier 1 DeepSeek 增强）': 'Ask in natural language (offline routing by default, optional Tier 1 LLM)',
  '一句话需求 → 结构化分镜编排 JSON（Tier 1 DeepSeek / Tier 0 离线降级）': 'One-sentence brief → structured camera plan JSON (Tier 1 LLM / Tier 0 fallback)',
  '自然语言生成声明式运镜配方 recipes/*.json（自动 Schema 夹紧）': 'Generate declarative camera recipes/*.json from natural language (auto-clamped)',
  '报错人话诊断（结合 doctor/质检/HLAE 踩坑库给出中文修复步骤）': 'Plain-language diagnostics combining doctor, QC & HLAE gotchas',

  // Feedback page
  '问题反馈与支持': 'Feedback & Support',
  '如果您觉得这个工具不错的话 ⭐可以点一个star支持一下原作者⭐': 'Enjoying this tool? ⭐ Consider starring the repo on GitHub to support the author ⭐',
  'CS2 INSIGHT 完全本地离线优先、坚持 R18 Steam 零污染安全红线。你的每一颗 Star 和每一条真实反馈，都在帮这个开源工具变得更好用。': 'CS2 INSIGHT is local-first, offline-ready, and strictly follows R18 Steam zero-touch safety rules. Every Star and honest piece of feedback helps make it better.',
  '挑一枚邮票类型，写下你的想法，系统自动打包脱敏环境信息（绝不含任何 API Key 或隐私路径），一键发往': 'Pick a category and write your feedback. Sanitized diagnostics (never API Keys or private paths) are bundled automatically for',
  'Bug 抓虫': 'Bug Report',
  '画面黑屏、卡顿、按钮无响应或报错': 'Black screen, stutter, unresponsive buttons, or errors',
  '新功能许愿': 'Feature Request',
  '想要新平台、新机位或新工作流': 'New platform, camera rig, or workflow ideas',
  '运镜审美建议': 'Cinematography Feedback',
  '镜头节奏、景别构图或配方调优': 'Shot pacing, framing, or recipe tuning',
  '夸夸与作品投稿': 'Showcase & Praise',
  '分享成片体验或给作者打气': 'Share your edits or send encouragement',
  '发生模块 / 页面': 'Affected Module / Page',
  '完整回合跟拍': 'Full-Round Tracking',
  'HLAE 渲染 / 成片': 'HLAE Render / Clips',
  '其他': 'Other',
  '你的称呼或回复联系（选填）': 'Your Name or Contact (Optional)',
  '如：B站昵称 / 邮箱 / GitHub ID': 'e.g. GitHub ID / Email / Handle',
  '一句话标题': 'Short Title',
  '例：在 Dust2 第 12 回合切镜时希望镜头更贴近主角': 'e.g. Tighter hero framing during Round 12 cut on Dust2',
  '详细描述 / 复现步骤': 'Details / Steps to Reproduce',
  '发生了什么？你在哪一步点的哪个按钮？如果是许愿新功能，也欢迎直接描述你理想中的画面效果…': 'What happened and what button did you click? For feature requests, describe your ideal camera behavior...',
  '你期望的结果或补充想法（选填）': 'Expected Behavior or Notes (Optional)',
  '例：希望增加一个一键导出慢动作预设的快捷按钮': 'e.g. Add a quick button to export a slow-mo preset',
  '自动附带脱敏环境诊断信息（版本 / 地图 / BVH / AI 分层 / 主题，绝不含 Key）': 'Attach sanitized diagnostics (version / map / BVH / AI tier / theme — never Keys)',
  '收件人：': 'To:',
  '已脱敏': 'Sanitized',
  '主题：': 'Subject:',
  '一键唤起本机邮箱发送': 'Open Local Mail App',
  'Gmail 网页版一键撰写': 'Compose in Gmail Web',
  '复制完整反馈': 'Copy Full Feedback',
  '下载诊断 JSON': 'Download Diagnostics JSON',
  '提交前 30 秒速查（常见问题自助通道）': '30-Second Quick FAQ Before Submitting',
  '1. 点击渲染没弹出画面或提示 Steam 异常？': '1. Render did not open CS2 or showed a Steam warning?',
  '请确认已按 R18 规则保持离线': 'Ensure Steam is open and offline R18 rules are satisfied',
  '，先到「模型 API 与设置 → 本机环境检测」确认 CS2 与 HLAE 路径有效。': ', then verify CS2 and HLAE paths under "Model API & Settings → Local Env Check".',
  '2. 提示词优化很慢或未走大模型？': '2. Prompt refinement is slow or not using an LLM?',
  '无 API Key 时会自动走本地离线规则兜底；若想解锁自然语言导演和视频扒谱，点击右上角「配置模型 API」10 秒即可填好。': 'Without an API Key it falls back to offline rules automatically. Click "Model API & Settings" in the top bar to add a key.',
  '3. 没有装 Outlook / 本机邮箱客户端怎么发？': '3. No local email client installed?',
  '直接点上方「Gmail 网页版一键撰写」会在浏览器里自动填好收件人、主题与正文；或点「复制完整反馈」粘贴到任意邮箱发送即可。': 'Click "Compose in Gmail Web" above to pre-fill everything in your browser, or click "Copy Full Feedback" to paste into any mail client.',

  // Render Preflight Modal
  '成片画质预设': 'Render Quality Preset',
  'master · 1080p60 高画质成片（推荐）': 'master · 1080p60 High Quality (Recommended)',
  'preview · 720p30 快速预览': 'preview · 720p30 Fast Preview',
  'cinema · 4K60 ProRes 母带': 'cinema · 4K60 ProRes Master',
  '问题与修复建议': 'Issues to Fix Before Rendering',
  '已通过的预检项': 'Passed Preflight Checks',
  '查看全部环境预检排查与官方下载入口': 'View Full Preflight Troubleshooting Guide & Downloads',
  '一键 R18 只读探测并回填': 'Run R18 Read-Only Probe & Auto-Fill',
  '打开本机环境设置': 'Open Local Env Settings',
  '回到导入本地 Demo': 'Back to Import Demo',
  '渲染过程须知': 'Render Notices',
  '请逐条阅读，确保高质量成片': 'Read each item to ensure clean output',
  '全部预检已通过，可安全开始离线渲染': 'All preflight checks passed — ready for offline render',
  '我已阅读并同意上述渲染须知': 'I have read and accept the render notice above',
  '我确认：渲染开始后不会手动关闭或最小化 CS2 窗口，已关闭第三方反作弊客户端，并知晓本次运行将在 -insecure 离线模式下执行。': 'I confirm I will not close or minimize CS2 during rendering, have exited third-party anti-cheat clients, and understand it runs offline with -insecure.',
  '确认并开始渲染 .mp4': 'Confirm & Start Render .mp4',
  '仅干跑校验命令（不启动 CS2）': 'Dry-Run Command Check Only (No CS2)',
  '当前已有渲染任务正在进行中': 'A render job is already running',
  '请先解决上方红色阻断项后再点「重新检测」': 'Resolve the red blockers above, then click Re-check',
  '确认勾选后即可一键开始': 'Toggle confirmation above to start rendering',
  'HLAE 官网 (advancedfx.org)': 'HLAE Official Site (advancedfx.org)',
  'HLAE GitHub 官方下载（最新版）': 'HLAE GitHub Releases (Latest)',
  'FFmpeg 官网': 'FFmpeg Official Site',
  'Windows 静态版 (Gyan.dev)': 'Windows Static Build (Gyan.dev)',
  'HLAE 离线录制引擎（HLAE.exe + AfxHookSource2.dll）': 'HLAE Offline Recorder (HLAE.exe + AfxHookSource2.dll)',
  'Counter-Strike 2 游戏客户端（cs2.exe）': 'Counter-Strike 2 Client (cs2.exe)',
  'FFmpeg 视频封装工具（ffmpeg.exe）': 'FFmpeg Video Encoder (ffmpeg.exe)',
  'Valve / VAC 离线断开保护': 'Valve / VAC Offline Isolation',
  '桌面 Steam 运行状态': 'Desktop Steam Status',
  '第三方反作弊客户端检测': 'Third-Party Anti-Cheat Check',
  'Steam 其他游戏占用检测': 'Other Active Steam Game Check',
  '已有 CS2 / HLAE 实例检测': 'Existing CS2 / HLAE Process Check',
  '磁盘剩余空间 (≥ 20 GB)': 'Free Disk Space (≥ 20 GB)',
  '当前 Demo 录像源文件（.dem）': 'Source Demo File (.dem)',
  '已锁定 -insecure +sv_lan 1 -afxDisableSteamStorage 与独立 mmcfg 隔离': 'Locked -insecure +sv_lan 1 -afxDisableSteamStorage with isolated mmcfg',
  '未检测到 5E / 完美 / FACEIT / B5 等反作弊进程': 'No 5E / PWA / FACEIT / B5 anti-cheat processes detected',
  '当前无正在运行的 Steam 游戏': 'No active Steam game running',
  '无残留 cs2.exe / HLAE.exe 实例': 'No running cs2.exe / HLAE.exe instances',
  '未检测到运行中的 Steam，请先从桌面手动打开并登录': 'Running Steam not detected — please launch and sign in to Steam manually',
  '系统 PATH 与配置中均未检测到 ffmpeg.exe': 'ffmpeg.exe not found in PATH or config',
  '切勿手动关闭 CS2 或 HLAE 窗口': 'Do Not Manually Close CS2 or HLAE Windows',
  '开始后系统会自动拉起离线 CS2 并按运镜脚本逐段录制，录完会自动退出。中途手动关闭会导致成片缺失、黑屏或音画损坏。': 'CS2 launches offline, records each camera segment automatically, and exits when finished. Closing it early will corrupt or truncate clips.',
  '不要最小化 CS2、锁屏或切入其他全屏游戏': 'Do Not Minimize CS2, Lock Screen, or Switch to Fullscreen Games',
  '渲染期间尽量保持 CS2 窗口处于正常前台/可见渲染状态，不要锁屏、休眠或运行占满 GPU 的全屏程序，以保证 60fps 稳定出片与音画同步。': 'Keep CS2 visible and avoid locking the screen or running GPU-heavy fullscreen apps for stable 60fps A/V sync.',
  '已强制断开 Valve / VAC 服务器连接': 'Forced Offline Valve / VAC Isolation',
  '本次 HLAE 启动强制携带 -insecure +sv_lan 1 -afxDisableSteamStorage 与独立工作区 USRLOCALCSGO 隔离，仅离线回放本地 .dem，绝不连接任何在线服务器。': 'Launches strictly with -insecure +sv_lan 1 -afxDisableSteamStorage and isolated USRLOCALCSGO for local .dem playback only.',
  '提前关闭第三方对战平台与反作弊客户端': 'Exit Third-Party Anti-Cheat Clients First',
  '请确认已退出 5E、完美世界竞技平台、FACEIT、B5 等反作弊进程，避免与 HLAE 离线录屏发生冲突。': 'Ensure 5E, Perfect World Arena, FACEIT, and B5 clients are completely closed to avoid conflicts with HLAE.',
  '保持桌面 Steam 正常运行，且不要提前开着 CS2': 'Keep Steam Running, Close Existing CS2',
  '请确保桌面端 Steam 已登录运行且没有运行其他游戏；若已手动打开 CS2 或旧版 HLAE，请先关闭后再开始渲染。': 'Ensure desktop Steam is signed in with no other game running; close any open CS2 or HLAE window before starting.',
  '高质量成片建议（预设、叠加层与磁盘空间）': 'Quality Tips (Preset, Overlays & Disk Space)',
  '建议关闭显卡 OSD / 录屏叠加层（如 GeForce Experience、OBS、微星小飞机），确保磁盘剩余空间 ≥ 20 GB；正式出片选 master (1080p60)，快速验收选 preview (720p30)。': 'Disable GPU/recording overlays (GeForce Experience, OBS, Afterburner), keep ≥ 20 GB free disk space; use master (1080p60) for final output or preview (720p30) for quick checks.',
  // Preflight causes & steps
  '电脑尚未安装 HLAE，或尚未把解压后的 HLAE.exe 路径写入本机配置。': 'HLAE is not installed yet, or its extracted HLAE.exe path has not been saved in local settings.',
  'HLAE 压缩包解压不完整、下载了不支持 CS2 的旧版本，或 AfxHookSource2.dll 被安全软件/Windows Defender 误隔离。': 'Incomplete HLAE extraction, legacy non-CS2 version, or AfxHookSource2.dll was quarantined by Windows Defender/AV.',
  '点击下方官方链接进入 HLAE 官网或 GitHub Releases，下载最新正式版（推荐 hlae_*_setup.exe 或绿色压缩包）。': 'Use the official HLAE site or GitHub Releases link below to download the latest release (installer or portable zip).',
  '解压/安装到不含中文和特殊符号的目录（如 D:\\Tools\\HLAE），确认目录内存在 HLAE.exe 与 x64\\AfxHookSource2.dll。': 'Extract/install to an ASCII path (e.g. D:\\Tools\\HLAE) and verify both HLAE.exe and x64\\AfxHookSource2.dll exist.',
  '若缺少 AfxHookSource2.dll，请检查 Windows 安全中心保护历史记录并将其还原/加入排除项。': 'If AfxHookSource2.dll is missing, check Windows Security Protection History and restore/allow it.',
  '点击下方「一键 R18 只读探测」自动发现路径，或进入「本机环境设置」手动指定 HLAE.exe 后点「重新检测」。': 'Click "Run R18 Read-Only Probe & Auto-Fill" below, or set HLAE.exe manually in Local Env Settings, then Re-check.',
  '尚未安装 CS2，或游戏安装在非默认 Steam 库盘（如 D:\\SteamLibrary）尚未探测。': 'CS2 is not installed, or it resides in a non-default Steam Library folder not yet configured.',
  '确认已在 Steam 客户端完整安装 Counter-Strike 2。': 'Confirm Counter-Strike 2 is fully installed in Steam.',
  '点击下方「一键 R18 只读探测」自动从 Steam libraryfolders.vdf 识别游戏路径。': 'Click "Run R18 Read-Only Probe & Auto-Fill" to auto-detect from Steam libraryfolders.vdf.',
  '若仍未命中，打开「本机环境设置」手动填入 ...\\Counter-Strike Global Offensive\\game\\bin\\win64\\cs2.exe 并保存。': 'If still not found, open Local Env Settings and enter ...\\Counter-Strike Global Offensive\\game\\bin\\win64\\cs2.exe manually.',
  '缺少 FFmpeg 时，HLAE 录制的原始画面流与音轨无法自动封装输出为 .mp4 成片。': 'Without FFmpeg, raw video frames and audio captured by HLAE cannot be encoded into .mp4 clips.',
  '推荐在终端一键安装：winget install Gyan.FFmpeg（装完重启一下 Studio 即可生效）。': 'Recommended: run "winget install Gyan.FFmpeg" in PowerShell, then restart Studio.',
  '或点击下方链接下载 Gyan.dev Windows 静态版压缩包，解压后把 bin\\ffmpeg.exe 所在目录加入系统 PATH。': 'Or download the Gyan.dev Windows static build below and add its bin\\ folder to system PATH.',
  '完成后点击右上角「重新检测」。': 'Then click Re-check in the top-right corner.',
  'R18 安全红线强制要求所有 HLAE 回放必须运行在 -insecure 离线模式，禁止以任何方式接触 VAC 保护服务器。': 'R18 safety rules strictly require -insecure offline mode for all HLAE playback; never connect to VAC servers.',
  '打开工作区 config.json，确认并设置 "insecure": true。': 'Open workspace config.json and set "insecure": true.',
  '或在「本机环境设置」中重新保存一次配置以自动恢复离线安全锁。': 'Or re-save once in Local Env Settings to restore the offline safety lock.',
  '完成后点击「重新检测」。': 'Then click Re-check.',
  'CS2 离线回放依赖已登录的桌面 Steam；受 R18 红线约束，本工具绝不自动启动、重启或关闭你的 Steam。': 'Offline CS2 playback requires a signed-in desktop Steam client; per R18 rules this tool never starts, stops, or kills Steam.',
  '请从桌面或开始菜单手动启动 Steam 并完成账号登录（停留在后台托盘即可，无需打开 CS2）。': 'Manually launch and sign in to Steam from your desktop/Start Menu (leave it in the tray; no need to open CS2).',
  '确认 Steam 已正常在线后，点击「重新检测」。': 'Once Steam is signed in, click Re-check.',
  '对战平台反作弊驱动与 HLAE 注入器存在强冲突，同时运行可能导致拦截失败、崩溃或平台误判风险。': 'Third-party kernel anti-cheat drivers conflict with HLAE hooks and can cause crashes or false flags.',
  '右键 Windows 右下角系统托盘图标，彻底退出 5E / 完美世界竞技平台 / FACEIT / B5 等客户端。': 'Right-click system tray icons and fully exit 5E, Perfect World Arena, FACEIT, or B5 clients.',
  '按 Ctrl+Shift+Esc 打开任务管理器，确认上述进程已完全结束。': 'Open Task Manager (Ctrl+Shift+Esc) to verify those processes are completely stopped.',
  '点击「重新检测」确认无残留后继续。': 'Click Re-check to confirm clear.',
  'Steam 同时只能承载一个活跃游戏会话，其他游戏占用会导致离线 CS2 拉起失败。': 'Steam supports one active game session at a time; another running game blocks launching offline CS2.',
  '先正常保存并退出当前正在运行的 Steam 游戏。': 'Save and exit the currently running Steam game.',
  '等待 2–3 秒待 Steam 状态恢复空闲后，点击「重新检测」。': 'Wait 2-3 seconds for Steam to become idle, then click Re-check.',
  '已有打开的 CS2 游戏窗口或上次异常中断残留的 cs2.exe / HLAE.exe，重复启动会导致注入冲突或黑屏。': 'An open CS2 window or stale cs2.exe / HLAE.exe process will cause hook conflicts or black screen.',
  '若游戏窗口仍在桌面上，请先正常退出 CS2。': 'If CS2 is open on your desktop, exit it normally first.',
  '若桌面无窗口但仍提示残留，打开任务管理器结束列出的 cs2.exe / HLAE.exe（切勿结束 steam.exe）。': 'If stale background processes remain, end only cs2.exe / HLAE.exe in Task Manager (never end steam.exe).',
  'HLAE 录制高帧率画面流时临时文件体积较大，磁盘不足 20 GB 会在录制中途写入失败导致成片损坏。': 'High-fps mirv_streams capture writes large temp streams; under 20 GB free risks mid-render write failures.',
  '清理当前分区临时文件或历史录像，至少释放 20 GB 可用空间。': 'Free at least 20 GB on the target drive by clearing temporary files or old renders.',
  '或在「本机环境设置」中将工作区目录切换到剩余空间充足的硬盘分区（如 D:\\ 或 E:\\）。': 'Or switch the workspace folder in Local Env Settings to another drive with sufficient space (e.g. D:\\ or E:\\).',
  '快速验收也可先切换右上角预设为 preview (720p30) 以降低临时占用。': 'For quick checks, switch the preset above to preview (720p30) to reduce temporary disk usage.',
  '离线渲染需要 CS2 实际加载原始 .dem 文件回放；若文件被移动、重命名或删除，分析缓存无法替代原录像。': 'Offline rendering requires the original .dem file for CS2 playdemo; analysis caches cannot replace a missing .dem.',
  '关闭本弹窗回到「01 导入本地 Demo」，重新拖拽导入或重新指定该 .dem 文件路径。': 'Close this modal, return to Step 01 Import Local Demo, and re-import or link the .dem file.',
  '或将原 .dem 文件放回工作区 demos/ 目录后点击「重新检测」。': 'Or place the original .dem back into workspace demos/ and click Re-check.',

  // Shot detail & misc status labels
  '得分': 'Score',
  '时长': 'Duration',
  '回合': 'Round',
  '选手': 'Player',
  '机位分段': 'Camera Segments',
  '时间': 'Time',
  '成片预览': 'Clip Preview',
  '击杀明细': 'Kill Breakdown',
  '武器': 'Weapon',
  '受害者': 'Victim',
  '爆头': 'Headshot',
  '评分': 'Score',
  '描述': 'Description',
  '主模板': 'Primary Template',
  '操作': 'Actions',
  '成片文件': 'Output File',
  '档位': 'Preset',
  '体积': 'Size',
  '工具': 'Tool',
  '说明': 'Description',
  '← 回一键出片台': '← Back to Studio',
  '回高光列表': 'Back to Highlights',
  '进入导演构图台': 'Open Director Stage',
  '打开视频所在文件夹': 'Open Clip Folder',
  '已启用': 'Enabled',
  '未启用': 'Disabled',
  '已就绪': 'Ready',
  '未配置': 'Not Configured',
  '自定义': 'Custom',
  '内置': 'Built-in',
  '离线规则': 'Offline Rules',
  '本地像素QC': 'Local Pixel QC',
  '上一回合': 'Prev Round',
  '下一回合': 'Next Round',
  '击杀': 'Kills',
  '存活至终场': 'Survived',
  '阵亡': 'Eliminated',
  '未导入 Demo': 'No Demo Imported',
  '已启用 BVH 碰撞避障': 'BVH Collision Active',
  'NoMesh 离线模式': 'NoMesh Offline Mode',
  '离线兜底': 'Offline Fallback',
  '本地规则兜底': 'Offline Rules Fallback',
  '仅本地规则': 'Local Rules Only',
  '全部预检通过': 'All Preflight Checks Passed',
  '点击打开模型 API 与设置窗口': 'Open Model API & Settings',
  '点击打开模型 API 配置': 'Open Model API Settings',
  '打开当前 Demo 渲染好的成片文件夹': 'Open rendered output folder for current demo',
  '自定义背景图、字体大小、字体样式与主题配色': 'Customize background, font size, typography & theme',
  '快速配置文本 LLM 与多模态模型 API': 'Configure Text LLM and Multimodal APIs',
  '展开/收起右侧助手': 'Toggle Insight Agent sidebar',
  '启用 DSH/Tier1 文本模型润色回答': 'Polish answers with DSH/Tier1 Text LLM',
  '关闭设置窗口': 'Close Settings',
  '关闭渲染确认窗口': 'Close Render Preflight',
  '关闭外观定制面板': 'Close Appearance Drawer',
  '零抖动, 静态光学变焦, 特写主体优先': 'zero shake, optical zoom, close-up priority',
  '禁止剧烈晃动, 少用远景航拍': 'no heavy shake, fewer far aerials',
  // Audit pass 2: remaining exact strings across all 13 pages & 3 modals
  '当前已选': 'Selected',
  'Planner: 本地规则兜底 ·': 'Planner: Local Rules ·',
  '叙事感 · 静镜变焦一镜双物': 'Narrative · Static Zoom + Dual Depth',
  '直接渲染 .mp4': 'Render .mp4',
  '击杀事件分镜头': 'Kill Highlights',
  '完整回合全景跟拍（不限时）': 'Full-Round Tracking (Unlimited)',
  '高光片段': 'Highlight Clip',
  '自定义创意导演预设': 'Custom Creative Presets',
  '新建多机位方案': 'New Multicam Variant',
  '新建多机位机位方案（结构化参数问答）': 'Create Custom Multicam Variant (Structured Q&A)',
  '保存自定义机位方案': 'Save Custom Variant',
  '基线': 'Baseline',
  '初始基线（当前工程状态）': 'Initial baseline (current project state)',
  '无分数': 'No score',
  '全景视角 (': 'Panoramic (',
  '越肩视角 (': 'Over-the-Shoulder (',
  '静态视角 (': 'Static Tripod (',
  '动态运镜 (': 'Dynamic Motion (',
  '敌人死亡视角 (': 'Enemy Death (',
  '第一视角 (': 'First-Person POV (',
  '创建自定义创意导演预设': 'New Creative Preset',
  '本地光流兜底': 'Local Optical Flow Fallback',
  '确定性校对兜底': 'Deterministic Audit Fallback',
  'Tier 0（纯本地确定性引擎：零 API 依赖，离线全功能可用）': 'Tier 0 (100% Local Deterministic Engine: Zero API required, fully offline)',
  '文本 LLM: 离线规则': 'Text LLM: Offline Rules',
  '多模态: 本地像素QC': 'Vision: Local Pixel QC',
  'Vision: 本地像素QC': 'Vision: Local Pixel QC',
  '修改模型 API': 'Edit Model API',
  '打开原始渲染帧目录': 'Open Raw Render Dir',
  '复制路径': 'Copy Path',
  '百炼 Realtime 双模（Qwen3.8-Omni-Flash-Realtime · WebSocket）': 'Bailian Realtime Dual-Mode (Qwen3.8-Omni-Flash-Realtime · WebSocket)',
  '阿里云百炼全套（Qwen4-35B + Qwen3.8-Omni）': 'Alibaba Bailian Full Suite (Qwen4-35B + Qwen3.8-Omni)',
  '省钱经典（DeepSeek + 百炼 Qwen3.8-Omni）': 'Budget Classic (DeepSeek + Bailian Qwen3.8-Omni)',
  '未配置（自动走 Tier 0 本地规则）': 'Not Configured (Tier 0 offline rules)',
  '未配置（自动走本地像素 QC / 光流）': 'Not Configured (Local Pixel QC / Optical Flow)',
  '像素 QC': 'Pixel QC',
  '复制作者邮箱': 'Copy Author Email',
  '战地反馈明信片 · 一键直达作者邮箱': 'Feedback Postcard · Direct to Author',
  '实时邮件明信片预览': 'Live Email Preview',
  '下载脱敏诊断 JSON': 'Download Sanitized Diagnostics JSON',
  '主题风格与自定义配色': 'Theme Presets & Custom Colors',
  '静态拉焦, 越肩压迫, 反打特写': 'static zoom, OTS pressure, counter close-up'
};

const _I18N_VARIANT_SHORT = {
  classic: 'Classic 3-Beat Follow',
  duel: 'Second-Person Standoff',
  deathcam: 'Deathcam Orbit Finish',
  ob: 'OB Tactical Aerial',
  hybrid: 'Dynamic Hybrid',
  showdown: 'Fated Showdown',
  warzone: 'Warzone Epic',
  lastlook: 'Last Look Gaze',
  narrative_mix: 'Narrative Mix (Zero Gimmick)',
  storyboard: '20s+ Single-Event Storyboard',
  all_kills_storyboard: 'All-Kills Montage',
  cinema_30s: '30s+ Multi-Angle Cinema',
  auteur_film: 'v1.0.0 Auteur Cinema',
  action_master: 'v1.0.0 Action Fury'
};

// Clean regex rules for dynamic interpolated labels (never mangle substrings!)
const I18N_REGEX = [
  [/^配方库[（(](\d+)\s*条[）)]$/, 'Recipe Library ($1)'],
  [/^成片列表[（(](\d+)\s*条\s*·\s*一键播放或直达所在文件夹[）)]$/, 'Rendered Clips ($1 · Play or Open Folder)'],
  [/^Proof 拼图[（(](\d+)\s*张?[）)]$/, 'Proof Sheets ($1)'],
  [/^已渲染视频输出目录[（(]共\s*(\d+)\s*条成片\s*·\s*(\d+)\s*张分镜拼图[）)]$/, 'Rendered Output Directory ($1 clips · $2 proof sheets)'],
  [/^已保存的创意导演预设库[（(]共\s*(\d+)\s*套[）)]$/, 'Saved Creative Director Presets ($1 total)'],
  [/^共\s*(\d+)\s*个版本$/, '$1 versions'],
  [/^共\s*(\d+)\s*个快照$/, '$1 snapshots'],
  [/^当前已选\s*(\d+)\s*镜$/, 'Selected $1 shots'],
  [/^\/\s*(\d+)\s*镜\s*·\s*离线断开 Valve 服务器$/, '/ $1 shots · Offline Valve Isolation'],
  [/^(\d+)\s*个高光候选$/, '$1 highlight candidates'],
  [/^(\d+)\s*镜\s*·\s*([\d.]+s)$/, '$1 shots · $2'],
  [/^R\s*·\s*(\d+)分$/, 'R · $1 pts'],
  [/^轨迹回放\s*\((\d+)\)$/, 'Path Playback ($1)'],
  [/^成片播放\s*\((\d+)\)$/, 'Clip Playback ($1)'],
  [/^分镜拼图\s*\((\d+)\)$/, 'Proof Sheets ($1)'],
  [/^版本时间轴[（(]点击查看\s*·\s*当前激活\s*(v\d+)[）)]$/, 'Version Timeline (click to inspect · active $1)'],
  [/^(v\d+)\s*·\s*当前$/, '$1 · Active'],
  [/^·\s*(.+?)\s*｜\s*三段：$/, (_, desc) => '· ' + trText(desc.trim()) + ' | 3-Beat:'],
  [/^工单编号\s*(#CS2-\d+)$/, 'Ticket $1'],
  [/^\[([^\]]+)\]\s*CS2 INSIGHT 使用反馈\s*\((#CS2-\d+)\)$/, (_, cat, tk) => `[${cat.replace('Bug抓虫','Bug').replace('功能许愿','Feature').replace('运镜审美','Cinema').replace('赞赏投稿','Showcase').replace('反馈','Feedback')}] CS2 INSIGHT Feedback (${tk})`],
  [/^主色\s*(#[0-9a-fA-F]{6})$/, 'Accent $1'],
  [/^(.+?)\s+(\[(?:STATIC|DYNAMIC|SLOW_DRIFT)\])$/, (m, base, tag) => Object.prototype.hasOwnProperty.call(I18N_EXACT, base.trim()) ? `${I18N_EXACT[base.trim()]} ${tag}` : m],
  [/^Tier\s*([12])[（(](.+)[）)]$/, (_, t, desc) => `Tier ${t} (${desc.replace('文本','Text').replace('多模态','Vision').replace('双开','Dual-Model')})`],
  [/^变体\s+(.+)$/, 'Variant: $1'],
  [/^AI 分级\s+(.+)$/, 'AI Tier: $1'],
  [/^≥(\d+)杀$/, '≥$1K'],
  [/^(\d+)杀\b(.*)$/, (_, n, rest) => {
    const r = rest
      .replace(/残局/g, 'Clutch')
      .replace(/爆头/g, 'HS')
      .replace(/穿烟/g, 'Smoke')
      .replace(/盲狙/g, 'No-Scope')
      .replace(/穿墙/g, 'Wallbang')
      .replace(/、/g, ', ');
    return `${n}K${r}`;
  }],
  [/^(shot_\d+\s*·\s*)(\d+)杀(.*)$/, (_, pfx, n, rest) => {
    const r = rest
      .replace(/残局/g, 'Clutch')
      .replace(/爆头/g, 'HS')
      .replace(/穿烟/g, 'Smoke')
      .replace(/盲狙/g, 'No-Scope')
      .replace(/穿墙/g, 'Wallbang')
      .replace(/、/g, ', ');
    return `${pfx}${n}K${r}`;
  }],
  [/^已保存在本机 config\.json：(.+)$/, 'Saved in local config.json: $1'],
  [/^已保存\s*\((.+?)\)，留空不改$/, 'Saved ($1), leave blank to keep'],
  [/^当前读取环境变量\s*(.+)$/, 'Using env var $1'],
  [/^已就绪\s*·\s*(.+)$/, 'Ready · $1'],
  [/^AI 已就绪\s*·\s*(.+)$/, 'AI Ready · $1'],
  [/^有\s*(\d+)\s*项环境要求尚未满足，按下方步骤处理后即可开始渲染$/, '$1 environment requirements need attention before rendering'],
  [/^(\d+)\s*项待处理\s*·\s*逐条修复后点击重新检测$/, '$1 blockers · fix each item then click Re-check'],
  [/^(\d+)\s*\/\s*(\d+)\s*项就绪$/, '$1 / $2 ready'],
  [/^(\d+)\s*项说明$/, '$1 items'],
  [/^可用空间\s*([\d.]+)\s*GB(.*)$/, (_, gb, tail) => tail ? `${gb} GB free (below 20 GB threshold)` : `${gb} GB free`],
  [/^Steam 正在运行（注册表可写=(True|False|true|false)）$/, 'Steam is running (registry writable=$1)'],
  [/^已就绪：(.+?)（含 x64\\AfxHookSource2\.dll）$/, 'Ready: $1 (with x64\\AfxHookSource2.dll)'],
  [/^已就绪：(.+)$/, 'Ready: $1'],
  [/^源文件就绪：(.+)$/, 'Source ready: $1'],
  [/^未检测到 HLAE\.exe（当前配置路径：(.+)）$/, 'HLAE.exe not found (configured: $1)'],
  [/^已找到 HLAE\.exe，但缺失核心组件 x64\\AfxHookSource2\.dll（(.+)）$/, 'HLAE.exe found, but missing x64\\AfxHookSource2.dll ($1)'],
  [/^未找到 cs2\.exe（当前路径：(.+)）$/, 'cs2.exe not found (configured: $1)'],
  [/^未找到 \.dem 源文件（预期：(.+)）$/, 'Source .dem not found (expected: $1)'],
  [/^检测到冲突进程：(.+)$/, 'Conflicting processes detected: $1'],
  [/^检测到 Steam 正在运行游戏（AppID=(\d+)）$/, 'Steam is running another game (AppID=$1)'],
  [/^检测到已有进程\s*(.+)$/, 'Existing processes detected: $1'],
  [/^一键编译并渲染 \.mp4（已选\s*(\d+)\s*镜）$/, 'Compile & Render .mp4 ($1 shots selected)'],
  [/^直接渲染已编译运镜为 \.mp4（已编译\s*(\d+)\s*镜\s*·\s*预计\s*([^）]+)）$/, 'Render compiled shots to .mp4 ($1 shots · est. $2)'],
  [/^直接渲染已编译运镜为 \.mp4（尚未编译，开始时自动编译）$/, 'Render to .mp4 (not compiled yet — will auto-compile first)'],
  [/^当前已选\s*(\d+)\s*\/\s*(\d+)\s*镜$/, 'Selected $1 / $2 shots'],
  [/^已选\s*(\d+)\s*\/\s*(\d+)\s*镜$/, 'Selected $1 / $2 shots'],
  [/^共保存\s*(\d+)\s*个快照$/, '$1 snapshots saved'],
  [/^分镜拼图\s*(\d+)\s*张$/, '$1 proof sheets'],
  [/^(\d+)\s*个成片\s*·\s*实时轨迹$/, '$1 clips · Live Path'],
  [/^当前编排：(.+?)\s*(·?)$/, (_, p, dot) => 'Planner: ' + trText(p.trim()) + (dot ? ' ·' : '')],
  [/^镜头\s*(shot_\d+)$/, 'Shot $1'],
  [/^段键：(.+?)\s*｜\s*模板：(.+)$/, 'Segment: $1 | Template: $2'],
  [/^第\s*(\d+)\s*回合$/, 'Round $1'],
  [/^保存路径：(.+)$/, 'Save path: $1'],
  [/^输出地址：(.+)$/, 'Output path: $1'],
  [/^原因：(.+)$/, (_, c) => 'Cause: ' + trText(c)],
  [/^•\s*(.+)$/, (_, w) => '• ' + trText(w)],
  [/^当前 Demo 尚未编译或编译目标不一致；开始渲染前会自动为你执行一次导演编译。$/, 'Current demo is not compiled yet; rendering will auto-compile first.'],
  [/^当前为 preview \(720p30\) 快速预览预设；如需高质量最终成片，建议在上方切换为 master \(1080p60\)。$/, 'Using preview (720p30) preset; switch to master (1080p60) above for final output.'],
  [/^检测到受限沙箱环境（Steam 注册表只读），已自动启用 R18 沙箱保护模式（省略 -steam 参数并开启 PID 守卫）。$/, 'Restricted sandbox detected (Steam registry read-only); R18 sandbox protection enabled automatically.'],
  [/^(\d+)x\s*采样$/, '$1x samples'],
  [/^工单编号：(#CS2-\d+)[\s\S]*$/, (m) => m
    .replace('工单编号：', 'Ticket ID: ')
    .replace('反馈分类：', 'Category: ')
    .replace('｜ 模块：', ' | Module: ')
    .replace('[Bug抓虫]', '[Bug]')
    .replace('[功能许愿]', '[Feature]')
    .replace('[运镜审美]', '[Cinematography]')
    .replace('[赞赏投稿]', '[Showcase]')
    .replace('[反馈]', '[Feedback]')
    .replace('一键出片台', 'One-Click Studio')
    .replace('【详细描述 / 复现步骤】', '[Details / Steps to Reproduce]')
    .replace('（请在此补充具体现象或想法）', '(Add details or ideas here)')
    .replace('--- 自动附带脱敏环境信息（不含任何 API Key 或隐私路径）---', '--- Auto-Attached Sanitized Diagnostics (No API Keys or Private Paths) ---')
    .replace('版本:', 'Version:')
    .replace('地图:', 'Map:')
    .replace('回合/击杀/镜头:', 'Rounds/Kills/Shots:')
    .replace('变体/风格:', 'Variant/Style:')
    .replace('主题/视口:', 'Theme/Viewport:')
  ],
  [/^([a-z0-9_]+)\s*·\s*(.+)$/, (m, id, rest) => Object.prototype.hasOwnProperty.call(I18N_EXACT, rest.trim()) ? `${id} · ${I18N_EXACT[rest.trim()]}` : (Object.prototype.hasOwnProperty.call(_I18N_VARIANT_SHORT, id) ? `${id} · ${_I18N_VARIANT_SHORT[id]}` : m)]
];

// Safe multi-word phrase replacements ONLY (zero 2-char greedy tokens!)
const I18N_PHRASES = [
  ['个性化外观已保存到本地配置：', 'Appearance saved to local config: '],
  ['已恢复默认外观并保存到本地配置', 'Defaults restored and saved'],
  ['自定义背景已导入并保存', 'Custom background imported and saved'],
  ['已移除自定义背景图', 'Custom background removed'],
  ['已切换 Demo：', 'Switched Demo: '],
  ['多模态离线', 'Vision Offline'],
  ['（文本离线）', ' (Text Offline)'],
  ['（点此加配多模态）', ' (Add Vision API)'],
  ['· 多模态:', '· Vision:'],
  ['多模态:', 'Vision:'],
  ['发现 demos/ 目录已有：', 'Found in demos/: '],
  ['最近导入：', 'Recent: '],
  ['正在导入', 'Importing '],
  ['导入并解析完成：', 'Imported & parsed: '],
  ['导入失败：', 'Import failed: '],
  ['正在编排并编译运镜', 'Directing & compiling cameras'],
  ['运镜完成：', 'Compiled: '],
  ['运镜失败：', 'Compile failed: '],
  ['正在渲染 .mp4', 'Rendering .mp4'],
  ['渲染失败：', 'Render failed: '],
  ['已打开文件夹：', 'Opened folder: '],
  ['打开文件夹失败：', 'Failed to open folder: '],
  ['打开成片输出目录：', 'Open output folder: '],
  ['已复制到剪贴板', 'Copied to clipboard'],
  ['请求失败：', 'Request failed: '],
  ['保存失败：', 'Save failed: '],
  ['已保存并生效：', 'Saved & applied: '],
  ['加载失败：', 'Load failed: '],
  ['已套用创意导演预设：', 'Applied creative preset: '],
  ['已保存微调', 'Override saved'],
  ['重编译完成', 'Recompile complete'],
  ['审计通过', 'Audit Passed'],
  ['未通过审计', 'Audit Failed'],
  ['已保存配方', 'Recipe saved'],
  ['已保存权重配置', 'Weights saved'],
  ['已拟合权重', 'Weights fitted'],
  ['已重置', 'Reset complete'],
  ['已完成 R18 只读探测并自动回填路径，正在重新预检', 'R18 read-only probe complete & paths saved — re-checking preflight'],
  ['已完成 R18 只读探测', 'R18 read-only probe complete'],
  ['已保存本机路径配置', 'Local paths saved'],
  ['· 爆头', '· HS']
];

function trText(s){
  if(UI_LANG !== 'en' || !s || typeof s !== 'string') return s;
  if(!_I18N_CJK_RE.test(s)) return s;
  const trimmed = s.trim();
  if(Object.prototype.hasOwnProperty.call(I18N_EXACT, trimmed)){
    return s.replace(trimmed, I18N_EXACT[trimmed]);
  }
  for(const [re, rep] of I18N_REGEX){
    if(re.test(trimmed)){
      const replaced = trimmed.replace(re, rep);
      return s.replace(trimmed, replaced);
    }
  }
  let out = s;
  for(const [zh, en] of I18N_PHRASES){
    if(out.includes(zh)) out = out.split(zh).join(en);
  }
  return out;
}

function _isI18nSkippedEl(el){
  if(!el || el.nodeType !== 1) return false;
  if(_I18N_SKIP_TAGS.has(el.tagName)) return true;
  if(el.hasAttribute('data-no-i18n')) return true;
  if(el.classList && (el.classList.contains('code') || el.classList.contains('user'))) return true;
  return false;
}

function applyLanguageToTree(root){
  if(!root) return;
  _I18N_MUTATING = true;
  try{
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode(node){
        if(node.nodeType === 1){
          return _isI18nSkippedEl(node) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    const visitEl = (el)=>{
      if(_isI18nSkippedEl(el)) return;
      for(const attr of ['placeholder','title','aria-label']){
        if(!el.hasAttribute(attr)) continue;
        const cur = el.getAttribute(attr) || '';
        let map = _I18N_ORIG_ATTR.get(el);
        if(!map){ map = {}; _I18N_ORIG_ATTR.set(el, map); }
        if(!(attr in map)){
          if(_I18N_CJK_RE.test(cur)) map[attr] = cur;
        }
        const orig = map[attr];
        if(orig !== undefined){
          const want = UI_LANG === 'en' ? trText(orig) : orig;
          if(cur !== want) el.setAttribute(attr, want);
        }
      }
      if(el.tagName === 'INPUT' && (el.type === 'text' || !el.type)){
        const curVal = el.value || '';
        if(!_I18N_ORIG_VAL.has(el) && Object.prototype.hasOwnProperty.call(I18N_EXACT, curVal.trim())){
          _I18N_ORIG_VAL.set(el, curVal);
        }
        const origVal = _I18N_ORIG_VAL.get(el);
        if(origVal !== undefined){
          const enVal = trText(origVal);
          if(UI_LANG === 'en' && curVal === origVal) el.value = enVal;
          else if(UI_LANG === 'zh' && curVal === enVal) el.value = origVal;
        }
      }
    };
    if(root.nodeType === 1) visitEl(root);
    let n = null;
    while((n = walker.nextNode())){
      if(n.nodeType === 1){
        visitEl(n);
      } else if(n.nodeType === 3){
        const cur = n.nodeValue || '';
        if(!_I18N_ORIG_TEXT.has(n)){
          if(_I18N_CJK_RE.test(cur)) _I18N_ORIG_TEXT.set(n, cur);
        }
        const orig = _I18N_ORIG_TEXT.get(n);
        if(orig !== undefined){
          const want = UI_LANG === 'en' ? trText(orig) : orig;
          if(cur !== want) n.nodeValue = want;
        }
      }
    }
  } finally {
    _I18N_MUTATING = false;
  }
}

function updateLangButtonUi(){
  const txt = $('#langBtnText');
  if(txt){
    txt.innerHTML = UI_LANG === 'en'
      ? '<span class="muted">中文</span> / <b>EN</b>'
      : '<b>中文</b> / <span class="muted">EN</span>';
  }
  document.documentElement.setAttribute('lang', UI_LANG === 'en' ? 'en' : 'zh-CN');
}

function setUiLanguage(lang, persist=true){
  const next = (lang === 'en') ? 'en' : 'zh';
  UI_LANG = next;
  UI_PREFS.language = next;
  updateLangButtonUi();
  applyLanguageToTree(document.body);
  if(persist){
    try{ localStorage.setItem('cs2cam_ui_lang', next); }catch{}
    applyUiPrefs({language: next}, true);
    saveUiPrefsServer(false);
  }
}

function toggleUiLanguage(){
  setUiLanguage(UI_LANG === 'en' ? 'zh' : 'en', true);
  toast(UI_LANG === 'en' ? 'Switched UI language to English' : '界面语言已切换为简体中文');
}

const _I18N_OBSERVER = new MutationObserver(()=>{
  if(_I18N_MUTATING || UI_LANG !== 'en') return;
  if(_I18N_RAF) return;
  _I18N_RAF = requestAnimationFrame(()=>{
    _I18N_RAF = 0;
    if(UI_LANG === 'en') applyLanguageToTree(document.body);
  });
});
try{
  _I18N_OBSERVER.observe(document.body, {childList:true, subtree:true, characterData:true});
}catch{}
try{
  const savedLang = localStorage.getItem('cs2cam_ui_lang');
  if(savedLang === 'en'){ UI_LANG = 'en'; UI_PREFS.language = 'en'; }
}catch{}

function applyUiPrefs(prefs, persistLocal=true){
  UI_PREFS = Object.assign({}, UI_PREFS, prefs||{});
  UI_LANG = (UI_PREFS.language === 'en') ? 'en' : 'zh';
  updateLangButtonUi();
  const root = document.documentElement;
  const t = GZ_THEMES.find(x=>x.id===UI_PREFS.theme) || GZ_THEMES[0];
  root.setAttribute('data-theme', t.id);
  root.setAttribute('data-family', t.family);
  root.setAttribute('data-radius', UI_PREFS.radius_preset || 'crisp');
  root.setAttribute('data-density', UI_PREFS.density || 'comfortable');

  // Dynamic font scale across the exact 5 type-scale tokens (0.85 - 1.25)
  const sc = Math.max(0.85, Math.min(1.25, Number(UI_PREFS.font_scale)||1.0));
  root.style.setProperty('--fs-xs', (12*sc).toFixed(1)+'px');
  root.style.setProperty('--fs-sm', (13*sc).toFixed(1)+'px');
  root.style.setProperty('--fs-base', (14*sc).toFixed(1)+'px');
  root.style.setProperty('--fs-lg', (16*sc).toFixed(1)+'px');
  root.style.setProperty('--fs-xl', (20*sc).toFixed(1)+'px');

  // Font family style preset or custom installed font
  const fp = FONT_PRESETS[UI_PREFS.font_preset] || FONT_PRESETS.editorial;
  const cf = String(UI_PREFS.custom_font||'').trim();
  if(UI_PREFS.font_preset==='custom' && cf){
    const fam = `'${cf}',${fp.sans}`;
    root.style.setProperty('--ff-head', fam);
    root.style.setProperty('--font-sans', fam);
  } else {
    root.style.setProperty('--ff-head', fp.head);
    root.style.setProperty('--font-sans', fp.sans);
  }

  // Optional custom color overrides
  const colorProps = ['--accent','--accent-ink','--accent-soft','--accent-on','--paper','--paper-2','--surface','--ink','--text-primary'];
  colorProps.forEach(k=>root.style.removeProperty(k));
  if(UI_PREFS.custom_colors_enabled){
    if(/^#[0-9a-fA-F]{6}$/.test(UI_PREFS.accent_color||'')){
      const a = UI_PREFS.accent_color;
      root.style.setProperty('--accent', a);
      root.style.setProperty('--accent-ink', a);
      root.style.setProperty('--accent-on', _contrastOn(a));
      root.style.setProperty('--accent-soft', `color-mix(in srgb, ${a} 14%, transparent)`);
    }
    if(/^#[0-9a-fA-F]{6}$/.test(UI_PREFS.paper_color||'')){
      root.style.setProperty('--paper', UI_PREFS.paper_color);
      root.style.setProperty('--paper-2', `color-mix(in srgb, ${UI_PREFS.paper_color} 90%, #000000)`);
    }
    if(/^#[0-9a-fA-F]{6}$/.test(UI_PREFS.surface_color||'')){
      root.style.setProperty('--surface', UI_PREFS.surface_color);
    }
    if(/^#[0-9a-fA-F]{6}$/.test(UI_PREFS.ink_color||'')){
      root.style.setProperty('--ink', UI_PREFS.ink_color);
      root.style.setProperty('--text-primary', UI_PREFS.ink_color);
    }
  }

  // Custom Background Layer
  const bgLayer = $('#uiBgLayer');
  const bgImg = $('#uiBgImg');
  root.style.setProperty('--bg-overlay', String(UI_PREFS.bg_overlay ?? 0.78));
  root.style.setProperty('--bg-blur', (UI_PREFS.bg_blur ?? 4)+'px');
  root.style.setProperty('--panel-alpha', String(UI_PREFS.panel_opacity ?? 0.94));
  const bgActive = Boolean(UI_PREFS.bg_enabled && UI_PREFS.has_background);
  document.body.classList.toggle('has-custom-bg', bgActive);
  if(bgLayer) bgLayer.setAttribute('data-fit', UI_PREFS.bg_fit || 'cover');
  if(bgImg && bgActive){
    const targetSrc = '/api/ui/background?v=' + UI_BG_VER;
    if(!bgImg.getAttribute('src') || bgImg.getAttribute('src') !== targetSrc) bgImg.src = targetSrc;
  }

  // Sync rail swatches highlight
  const box=$('#themeSwatches');
  if(box){
    box.innerHTML=GZ_THEMES.map(x=>`<button class="sw ${x.id===t.id?'on':''}" title="${esc(x.name)}" data-tid="${x.id}" style="background:${x.paper}"><span class="sw-dot" style="background:${x.accent}"></span></button>`).join('');
    box.querySelectorAll('.sw').forEach(b=>b.onclick=()=>{
      applyUiPrefs({theme:b.dataset.tid,custom_colors_enabled:false});
      saveUiPrefsServer(false);
    });
  }
  if(persistLocal){
    try{
      localStorage.setItem('cs2cam_gz_theme', t.id);
      localStorage.setItem('cs2cam_ui_lang', UI_LANG);
      localStorage.setItem('cs2cam_ui_prefs_v3', JSON.stringify(UI_PREFS));
    }catch{}
  }
  applyLanguageToTree(document.body);
}

async function loadUiPrefsServer(){
  try{
    const localRaw = localStorage.getItem('cs2cam_ui_prefs_v3');
    if(localRaw) applyUiPrefs(JSON.parse(localRaw), false);
  }catch{}
  try{
    const srv = await api('/api/ui/prefs');
    if(srv && typeof srv === 'object'){
      UI_BG_VER = Date.now();
      applyUiPrefs(srv, true);
    }
  }catch{}
}

async function saveUiPrefsServer(showToast=true){
  try{
    const r = await api('/api/ui/prefs',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify(UI_PREFS)
    });
    if(r && r.prefs) applyUiPrefs(r.prefs, true);
    if(showToast) toast('个性化外观已保存到本地配置：'+(r.prefs&&r.prefs.prefs_path?r.prefs.prefs_path:'ui_prefs.json'));
  }catch(e){
    if(showToast) toast('保存外观配置失败：'+e.message, true);
  }
}

function openPersonalizeDrawer(){
  const d = $('#personalizeDrawer');
  if(!d) return;
  d.classList.add('open');
  renderPersonalizeDrawerBody();
}
function closePersonalizeDrawer(){
  const d = $('#personalizeDrawer');
  if(d) d.classList.remove('open');
}

function renderPersonalizeDrawerBody(){
  const body = $('#personalizeBody');
  if(!body) return;
  const p = UI_PREFS;
  const pctScale = Math.round((Number(p.font_scale)||1.0)*100);
  const bgUrl = p.has_background ? ('/api/ui/background?v='+UI_BG_VER) : '';
  body.innerHTML = `
    <div class="cust-sec" data-no-i18n="1">
      <div class="cust-sec-title"><span>${ico('globe',14)} 界面语言 / Language</span><span class="muted">${UI_LANG==='en'?'English':'简体中文'}</span></div>
      <div class="seg-row">
        <button type="button" class="seg-btn ${UI_LANG!=='en'?'on':''}" data-uilang="zh">简体中文</button>
        <button type="button" class="seg-btn ${UI_LANG==='en'?'on':''}" data-uilang="en">English</button>
      </div>
      <div class="muted" style="font-size:12px;margin-top:6px">${UI_LANG==='en'?'Core identifiers (cs2cam, R18, BVH, HLAE flags, JSON recipes & logs) remain unchanged.':'核心项目标识（cs2cam、R18、BVH、HLAE 参数、JSON 配方与日志）保持原样不翻译。'}</div>
    </div>
    <div class="cust-sec">
      <div class="cust-sec-title"><span>${ico('image',14)} 自定义背景图片</span><span class="muted">自动保存在本地工作区</span></div>
      <div class="bg-preview-box" id="bgPreviewBox">
        ${bgUrl ? `<img src="${bgUrl}" alt="当前自定义背景预览">` : `<span>尚未导入背景图 · 支持 PNG / JPG / WebP</span>`}
      </div>
      <div class="row" style="gap:8px;flex-wrap:wrap">
        <button type="button" class="sec" id="btnPickBgImg">${ico('upload',14)} 导入本地图片</button>
        <input type="file" id="bgFileInput" accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp" style="display:none">
        ${p.has_background ? `<button type="button" class="danger" id="btnDelBgImg">${ico('trash',13)} 移除背景</button>` : ''}
      </div>
      <label class="toggle">
        <input type="checkbox" role="switch" id="custBgEnable" ${p.bg_enabled && p.has_background?'checked':''} ${p.has_background?'':'disabled'}>
        <span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span>
        <span class="toggle-text">启用自定义背景图</span>
      </label>
      <div class="slider-row"><span>遮罩浓度</span><input type="range" id="custBgOverlay" min="30" max="95" value="${Math.round((p.bg_overlay??0.78)*100)}"><span class="num">${Math.round((p.bg_overlay??0.78)*100)}%</span></div>
      <div class="slider-row"><span>背景模糊</span><input type="range" id="custBgBlur" min="0" max="24" value="${p.bg_blur??4}"><span class="num">${p.bg_blur??4} px</span></div>
      <div class="slider-row"><span>面板不透明度</span><input type="range" id="custPanelAlpha" min="76" max="100" value="${Math.round((p.panel_opacity??0.94)*100)}"><span class="num">${Math.round((p.panel_opacity??0.94)*100)}%</span></div>
      <div class="seg-row">
        <button type="button" class="seg-btn ${p.bg_fit==='cover'?'on':''}" data-bgfit="cover">铺满裁剪</button>
        <button type="button" class="seg-btn ${p.bg_fit==='contain'?'on':''}" data-bgfit="contain">完整居中</button>
      </div>
    </div>

    <div class="cust-sec">
      <div class="cust-sec-title"><span>${ico('sliders',14)} 字体大小与字体样式</span><span class="mono">${pctScale}%</span></div>
      <div class="seg-row">
        ${[[0.9,'紧凑 90%'],[1.0,'标准 100%'],[1.1,'舒适 110%'],[1.2,'大字 120%']].map(([v,lbl])=>`<button type="button" class="seg-btn ${Math.abs((p.font_scale||1)-v)<0.02?'on':''}" data-fscale="${v}">${lbl}</button>`).join('')}
      </div>
      <div class="slider-row"><span>精细缩放</span><input type="range" id="custFontScale" min="85" max="125" value="${pctScale}"><span class="num">${pctScale}%</span></div>
      <div class="font-grid">
        ${Object.entries(FONT_PRESETS).map(([k,v])=>`<button type="button" class="theme-card ${p.font_preset===k?'on':''}" data-fpreset="${k}"><div><div>${esc(v.label)}</div><div class="muted">${esc(v.desc)}</div></div></button>`).join('')}
      </div>
      <div class="field">
        <label for="custFontName">自定义本机字体名（可选，如 霞鹜文楷 / HarmonyOS Sans SC）</label>
        <div class="row">
          <input type="text" id="custFontName" value="${esc(p.custom_font||'')}" placeholder="留空使用上方预设字体" style="flex:1">
          <button type="button" class="ghost" id="btnApplyCustomFont">应用</button>
        </div>
      </div>
    </div>

    <div class="cust-sec">
      <div class="cust-sec-title"><span>${ico('palette',14)} 主题风格与自定义配色</span></div>
      <div class="theme-cards">
        ${GZ_THEMES.map(x=>`<button type="button" class="theme-card ${p.theme===x.id?'on':''}" data-ctheme="${x.id}"><span class="theme-chip-duo"><span style="background:${x.paper}"></span><span style="background:${x.accent}"></span></span><span>${esc(x.name)}</span></button>`).join('')}
      </div>
      <label class="toggle">
        <input type="checkbox" role="switch" id="custColorsOn" ${p.custom_colors_enabled?'checked':''}>
        <span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span>
        <span class="toggle-text">覆盖自定义调色板</span>
      </label>
      <div class="row" style="gap:6px">
        ${ACCENT_SWATCHES.map(c=>`<button type="button" class="sw ${p.accent_color===c && p.custom_colors_enabled?'on':''}" data-caccent="${c}" title="主色 ${c}" style="background:${c}"></button>`).join('')}
      </div>
      <div class="color-grid">
        <label class="color-field"><span>主强调色</span><input type="color" id="custAccentCol" value="${esc(p.accent_color||'#d4a04a')}"></label>
        <label class="color-field"><span>画布底色</span><input type="color" id="custPaperCol" value="${esc(p.paper_color||'#0e0d0c')}"></label>
        <label class="color-field"><span>卡片底色</span><input type="color" id="custSurfCol" value="${esc(p.surface_color||'#1c1916')}"></label>
        <label class="color-field"><span>文字主色</span><input type="color" id="custInkCol" value="${esc(p.ink_color||'#ece2cf')}"></label>
      </div>
    </div>

    <div class="cust-sec">
      <div class="cust-sec-title"><span>圆角与空间节奏</span></div>
      <div class="seg-row">
        ${[['sharp','锐利 0px'],['crisp','精致 4px'],['soft','柔和 8px']].map(([k,lbl])=>`<button type="button" class="seg-btn ${p.radius_preset===k?'on':''}" data-rad="${k}">${lbl}</button>`).join('')}
      </div>
      <div class="seg-row">
        ${[['compact','紧凑高效'],['comfortable','舒适均衡'],['spacious','舒展杂志']].map(([k,lbl])=>`<button type="button" class="seg-btn ${p.density===k?'on':''}" data-den="${k}">${lbl}</button>`).join('')}
      </div>
    </div>
  `;

  // Wire personalization events (instant live preview!)
  $('#btnPickBgImg').onclick = ()=>$('#bgFileInput').click();
  $('#bgFileInput').onchange = async e=>{
    const f = e.target.files && e.target.files[0];
    if(!f) return;
    setBusy('上传背景图…');
    try{
      const r = await api('/api/ui/background?filename='+encodeURIComponent(f.name),{
        method:'POST',
        headers:{'Content-Type':'application/octet-stream','X-Filename':encodeURIComponent(f.name)},
        body:f
      });
      UI_BG_VER = Date.now();
      if(r && r.prefs) applyUiPrefs(r.prefs, true);
      renderPersonalizeDrawerBody();
      toast('自定义背景已导入并保存');
    }catch(err){toast('上传背景失败：'+err.message, true)}
    finally{setBusy(null)}
  };
  if($('#btnDelBgImg')) $('#btnDelBgImg').onclick = async()=>{
    const r = await api('/api/ui/background/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
    if(r && r.prefs) applyUiPrefs(r.prefs, true);
    renderPersonalizeDrawerBody();
    toast('已移除自定义背景图');
  };
  $('#custBgEnable').onchange = e=>applyUiPrefs({bg_enabled:e.target.checked});
  $('#custBgOverlay').oninput = e=>{
    const v = Number(e.target.value)/100;
    e.target.nextElementSibling.textContent = e.target.value+'%';
    applyUiPrefs({bg_overlay:v});
  };
  $('#custBgBlur').oninput = e=>{
    const v = Number(e.target.value);
    e.target.nextElementSibling.textContent = v+' px';
    applyUiPrefs({bg_blur:v});
  };
  $('#custPanelAlpha').oninput = e=>{
    const v = Number(e.target.value)/100;
    e.target.nextElementSibling.textContent = e.target.value+'%';
    applyUiPrefs({panel_opacity:v});
  };
  body.querySelectorAll('[data-uilang]').forEach(b=>b.onclick=()=>{setUiLanguage(b.dataset.uilang,true);renderPersonalizeDrawerBody()});
  body.querySelectorAll('[data-bgfit]').forEach(b=>b.onclick=()=>{applyUiPrefs({bg_fit:b.dataset.bgfit});renderPersonalizeDrawerBody()});
  body.querySelectorAll('[data-fscale]').forEach(b=>b.onclick=()=>{applyUiPrefs({font_scale:Number(b.dataset.fscale)});renderPersonalizeDrawerBody()});
  $('#custFontScale').oninput = e=>{
    const v = Number(e.target.value)/100;
    e.target.nextElementSibling.textContent = e.target.value+'%';
    applyUiPrefs({font_scale:v});
  };
  body.querySelectorAll('[data-fpreset]').forEach(b=>b.onclick=()=>{applyUiPrefs({font_preset:b.dataset.fpreset});renderPersonalizeDrawerBody()});
  $('#btnApplyCustomFont').onclick = ()=>{
    const nm = ($('#custFontName').value||'').trim();
    applyUiPrefs(nm ? {font_preset:'custom',custom_font:nm} : {font_preset:'editorial',custom_font:''});
    renderPersonalizeDrawerBody();
    toast(nm ? ('已切换本机字体：'+nm) : '已恢复预设字体');
  };
  body.querySelectorAll('[data-ctheme]').forEach(b=>b.onclick=()=>{applyUiPrefs({theme:b.dataset.ctheme,custom_colors_enabled:false});renderPersonalizeDrawerBody()});
  $('#custColorsOn').onchange = e=>applyUiPrefs({custom_colors_enabled:e.target.checked});
  body.querySelectorAll('[data-caccent]').forEach(b=>b.onclick=()=>{applyUiPrefs({custom_colors_enabled:true,accent_color:b.dataset.caccent});renderPersonalizeDrawerBody()});
  $('#custAccentCol').oninput = e=>applyUiPrefs({custom_colors_enabled:true,accent_color:e.target.value});
  $('#custPaperCol').oninput = e=>applyUiPrefs({custom_colors_enabled:true,paper_color:e.target.value});
  $('#custSurfCol').oninput = e=>applyUiPrefs({custom_colors_enabled:true,surface_color:e.target.value});
  $('#custInkCol').oninput = e=>applyUiPrefs({custom_colors_enabled:true,ink_color:e.target.value});
  body.querySelectorAll('[data-rad]').forEach(b=>b.onclick=()=>{applyUiPrefs({radius_preset:b.dataset.rad});renderPersonalizeDrawerBody()});
  body.querySelectorAll('[data-den]').forEach(b=>b.onclick=()=>{applyUiPrefs({density:b.dataset.den});renderPersonalizeDrawerBody()});
}

/* ===== v3 Full-Round Paginated Player Kill Browser & Unlimited Thematic Planner ===== */
function renderFullRoundPanelHtml(){
  const rs = ROUNDS_SUMMARY;
  if(!rs || !rs.rounds || !rs.rounds.length){
    return `<div class="fr-panel"><div class="empty">当前 Demo 还没有回合数据。请先在上方「01 导入本地 Demo」导入并解析录像，系统将自动读取全部回合每位玩家的击杀明细。</div></div>`;
  }
  const allRounds = rs.rounds;
  const hiSet = new Set(rs.highlight_rounds || []);
  const filtered = FR_ONLY_HIGHLIGHT ? allRounds.filter(r=>hiSet.has(r.round_num)) : allRounds;
  const useRounds = filtered.length ? filtered : allRounds;
  const pageSize = 10;
  const totalPages = Math.max(1, Math.ceil(useRounds.length / pageSize));
  if(FR_PAGE_IDX >= totalPages) FR_PAGE_IDX = 0;

  // Ensure selected round exists in list
  let curRound = useRounds.find(r=>r.round_num === FR_SELECTED_ROUND);
  if(!curRound){
    // Default to first highlight round (or round 1)
    curRound = useRounds.find(r=>hiSet.has(r.round_num)) || useRounds[0];
    FR_SELECTED_ROUND = curRound.round_num;
    FR_PAGE_IDX = Math.floor(useRounds.indexOf(curRound) / pageSize);
  }
  const pageRounds = useRounds.slice(FR_PAGE_IDX * pageSize, (FR_PAGE_IDX + 1) * pageSize);

  // Ensure selected player exists in current round
  const players = curRound.players || [];
  let curPlayer = players.find(p=>p.steamid === FR_SELECTED_PLAYER);
  if(!curPlayer && players.length){
    curPlayer = players[0];
    FR_SELECTED_PLAYER = curPlayer.steamid;
  }

  const ctPlayers = players.filter(p=>String(p.team||'').toUpperCase()==='CT');
  const tPlayers = players.filter(p=>String(p.team||'').toUpperCase()==='T');
  const otherPlayers = players.filter(p=>!['CT','T'].includes(String(p.team||'').toUpperCase()));
  const colA = ctPlayers.length ? ctPlayers : players.slice(0, Math.ceil(players.length/2));
  const colB = tPlayers.length ? tPlayers.concat(otherPlayers) : players.slice(Math.ceil(players.length/2));

  const renderPlayerCard = (pl)=>{
    const on = curPlayer && pl.steamid === curPlayer.steamid;
    const kd = pl.kill_details || [];
    return `<div class="fr-player-card ${on?'on':''}" data-frsid="${esc(pl.steamid)}">
      <div class="fr-player-top">
        <span class="fr-player-name">${esc(pl.name)}</span>
        <span class="pill ${pl.kills_count>=2?'accent':''}">${esc(pl.badge)}</span>
      </div>
      <div class="fr-player-stats">
        <span>击杀 <b>${pl.kills_count}</b></span>
        <span>爆头 ${pl.headshots}</span>
        <span>${pl.survived?'存活至终场':'第 '+fmtDur(pl.death_rel_sec)+' 阵亡'}</span>
        ${pl.c4_involved?'<span class="pill accent">C4</span>':''}
      </div>
      ${kd.length ? `<div class="fr-kills-list">${kd.map(k=>`<div class="fr-kill-row"><span class="kt">+${fmtDur(k.rel_sec)}</span><span class="kv-v">${esc(k.weapon)}${k.headshot?' · 爆头':''}${k.noscope?' · 盲狙':''}${k.thrusmoke?' · 穿烟':''} → ${esc(k.victim_name)}</span></div>`).join('')}</div>` : `<div class="muted">本回合暂无击杀，可做战术走位与道具意图全程跟拍</div>`}
    </div>`;
  };

  const pageBtns = Array.from({length: totalPages}, (_, idx)=>{
    const a = idx * pageSize + 1;
    const b = Math.min(useRounds.length, (idx + 1) * pageSize);
    return `<button type="button" class="seg-btn ${idx===FR_PAGE_IDX?'on':''}" data-frpage="${idx}" style="flex:0 0 auto;min-width:auto;padding:5px 10px">第 ${a}–${b} 项</button>`;
  }).join('');

  return `<div class="fr-panel" id="fullRoundPanel">
    <div class="fr-toolbar">
      <div class="row" style="gap:8px">
        <span class="mono" style="color:var(--ink);font-weight:600">${ico('compass',14)} 回合分页浏览 · 共 ${allRounds.length} 回合 / ${rs.total_kills} 击杀</span>
        <button type="button" class="ghost ${!FR_ONLY_HIGHLIGHT?'on':''}" id="btnFrFilterAll">全部回合 (${allRounds.length})</button>
        <button type="button" class="ghost ${FR_ONLY_HIGHLIGHT?'on':''}" id="btnFrFilterHi">多杀高光回合 (${hiSet.size})</button>
      </div>
      <div class="fr-page-groups">
        <button type="button" class="ghost" id="btnFrPrevRound" aria-label="上一回合">${ico('chevronLeft',14)} 上一回合</button>
        ${totalPages > 1 ? pageBtns : ''}
        <button type="button" class="ghost" id="btnFrNextRound" aria-label="下一回合">下一回合 ${ico('chevronRight',14)}</button>
      </div>
    </div>

    <div class="fr-round-strip">
      ${pageRounds.map(r=>{
        const on = r.round_num === curRound.round_num;
        return `<button type="button" class="fr-round-btn ${on?'on':''}" data-frrn="${r.round_num}">
          <span class="rn"><span>R${String(r.round_num).padStart(2,'0')}</span><span>${esc(r.winner||'-')}</span></span>
          <span class="rm"><span>${r.total_kills} 杀</span><span>${r.top_kills>=2?(r.top_kills+'K'):fmtDur(r.live_duration_sec)}</span></span>
        </button>`;
      }).join('')}
    </div>

    <div class="fr-round-meta">
      <div class="row" style="gap:8px;flex-wrap:wrap">
        <span class="pill solid">第 ${curRound.round_num} 回合</span>
        <span class="pill accent">${esc(curRound.winner||'-')} 胜 · ${esc(curRound.reason_zh)}</span>
        <span class="pill">${ico('clock',13)} 全程 ${fmtDur(curRound.live_duration_sec)}（不限时长）</span>
        <span class="pill">本回合 ${curRound.total_kills} 击杀 · ${curRound.utility_count||0} 道具</span>
        ${(curRound.c4_events||[]).length?`<span class="pill ok">含 C4 关键事件</span>`:''}
      </div>
      <span class="muted">点击下方任意一位玩家卡片，即可对该玩家进行完整回合全程跟进与主题分镜编排</span>
    </div>

    <div class="fr-teams">
      <div class="fr-team-col">
        <div class="fr-team-head"><span>CT 阵营（${colA.length} 人）</span><span>按本回合击杀排序</span></div>
        ${colA.map(renderPlayerCard).join('') || '<div class="empty">该阵营本回合无轨迹</div>'}
      </div>
      <div class="fr-team-col">
        <div class="fr-team-head"><span>T 阵营（${colB.length} 人）</span><span>按本回合击杀排序</span></div>
        ${colB.map(renderPlayerCard).join('') || '<div class="empty">该阵营本回合无轨迹</div>'}
      </div>
    </div>

    ${curPlayer ? `<div class="fr-action-box">
      <div class="row-between">
        <div>
          <div style="font-size:var(--fs-base);font-weight:600;color:var(--ink)">${ico('users',15)} 已选完整回合主角：${esc(curPlayer.name)}（R${curRound.round_num} · ${esc(curPlayer.badge)} · 全程 ${fmtDur(curRound.live_duration_sec)}）</div>
          <div class="muted">将从开局解冻一直编排至本回合结束（不限时、自动避开赛后结算界面），完整展示走位、道具意图、接敌与残局收束。</div>
        </div>
        <label class="toggle">
          <input type="checkbox" role="switch" id="frIncludePov" ${FR_INCLUDE_POV?'checked':''}>
          <span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span>
          <span class="toggle-text">附加第一人称 POV 轨道</span>
        </label>
      </div>
      <textarea id="frThemePrompt" placeholder="补充这回合想突出的主题与情绪（可选）：比如「完整展示残局绕后意图、假打牵制与 C4 同框，多静镜变焦少平移」">${esc(FR_THEME_PROMPT)}</textarea>
      <div class="row" style="gap:6px;flex-wrap:wrap">
        <button type="button" class="chip-btn" data-frchip="完整展示玩家开局路线、道具铺垫与接敌意图，多静态变焦与一镜双物">全程意图与走位</button>
        <button type="button" class="chip-btn" data-frchip="强化残局压迫感与 C4 牵制，一镜穿透玩家与关键物品且不重叠">残局 C4 一镜双物</button>
        <button type="button" class="chip-btn" data-frchip="电影叙事纪录风格：静态镜头与缓慢光学焦距推拉为主，零剧烈抖动">静镜变焦电影纪录</button>
      </div>
      <div class="row-between" style="flex-wrap:wrap;gap:10px">
        <div class="row" style="flex-wrap:wrap;gap:8px">
          <button type="button" class="act lg" id="btnPlanFullRound">${ico('play',13)} 编排该回合完整运镜（不限时）</button>
          <button type="button" class="sec lg" id="btnRenderFullRound">${ico('film',14)} 编排并直接渲染该回合 .mp4</button>
        </div>
        <span class="muted">默认采用 narrative_story 叙事导演 · 支持在下方 03 预览与 04 多轮继续精调</span>
      </div>
    </div>` : ''}
  </div>`;
}

function bindFullRoundHandlers(){
  const swKills = $('#btnModeKills');
  const swRound = $('#btnModeFullRound');
  if(swKills) swKills.onclick = ()=>{ STEP2_MODE='kills'; render(); };
  if(swRound) swRound.onclick = async()=>{
    STEP2_MODE='full_round';
    if(!ROUNDS_SUMMARY || ROUNDS_SUMMARY.demo_name !== (OV.demo_name||'')){
      try{ ROUNDS_SUMMARY = await api('/api/rounds/summary'); }catch(e){ toast('读取回合击杀失败：'+e.message, true); }
    }
    render();
  };
  if(STEP2_MODE !== 'full_round') return;
  const fAll = $('#btnFrFilterAll');
  const fHi = $('#btnFrFilterHi');
  if(fAll) fAll.onclick = ()=>{ FR_ONLY_HIGHLIGHT=false; FR_PAGE_IDX=0; render(); };
  if(fHi) fHi.onclick = ()=>{ FR_ONLY_HIGHLIGHT=true; FR_PAGE_IDX=0; render(); };
  document.querySelectorAll('[data-frpage]').forEach(b=>b.onclick=()=>{ FR_PAGE_IDX=Number(b.dataset.frpage)||0; render(); });
  document.querySelectorAll('[data-frrn]').forEach(b=>b.onclick=()=>{
    FR_SELECTED_ROUND = Number(b.dataset.frrn);
    FR_SELECTED_PLAYER = null;
    render();
  });
  const stepRound = (delta)=>{
    const rs = ROUNDS_SUMMARY && ROUNDS_SUMMARY.rounds || [];
    if(!rs.length) return;
    const hiSet = new Set(ROUNDS_SUMMARY.highlight_rounds || []);
    const list = FR_ONLY_HIGHLIGHT ? rs.filter(r=>hiSet.has(r.round_num)) : rs;
    const idx = Math.max(0, list.findIndex(r=>r.round_num === FR_SELECTED_ROUND));
    const nxt = list[(idx + delta + list.length) % list.length];
    if(nxt){
      FR_SELECTED_ROUND = nxt.round_num;
      FR_SELECTED_PLAYER = null;
      FR_PAGE_IDX = Math.floor(list.indexOf(nxt) / 10);
      render();
    }
  };
  if($('#btnFrPrevRound')) $('#btnFrPrevRound').onclick = ()=>stepRound(-1);
  if($('#btnFrNextRound')) $('#btnFrNextRound').onclick = ()=>stepRound(1);
  document.querySelectorAll('[data-frsid]').forEach(c=>c.onclick=()=>{
    FR_SELECTED_PLAYER = c.dataset.frsid;
    render();
  });
  if($('#frThemePrompt')) $('#frThemePrompt').oninput = e=>{ FR_THEME_PROMPT = e.target.value; };
  if($('#frIncludePov')) $('#frIncludePov').onchange = e=>{ FR_INCLUDE_POV = e.target.checked; };
  document.querySelectorAll('[data-frchip]').forEach(b=>b.onclick=()=>{
    FR_THEME_PROMPT = b.dataset.frchip;
    if($('#frThemePrompt')) $('#frThemePrompt').value = FR_THEME_PROMPT;
  });

  const runFullRound = async(withRender=false)=>{
    if(!FR_SELECTED_ROUND || !FR_SELECTED_PLAYER){
      toast('请先选择回合与要跟进的玩家', true);
      return;
    }
    if(withRender){
      // First plan+compile full round, then open R18 render confirmation modal
      setBusy('正在编排完整回合运镜（不限时）…');
      try{
        const r = await api('/api/round/direct',{
          method:'POST',
          headers:{'Content-Type':'application/json'},
          body:JSON.stringify({
            round_num: FR_SELECTED_ROUND,
            player: FR_SELECTED_PLAYER,
            director_style: 'narrative_story',
            theme_prompt: FR_THEME_PROMPT,
            preset: ADV_CFG.preset || 'master',
            motion_blur: Number(ADV_CFG.motion_blur)||0,
            depth_stream: Boolean(ADV_CFG.depth_stream),
            include_pov_pass: Boolean(FR_INCLUDE_POV),
            render_mp4: false
          })
        });
        await loadBase();
        SEL_SHOTS = new Set(SHOTS.map(s=>s.id));
        await render();
        toast(`第 ${r.round_num} 回合完整跟拍已编译（${r.duration_sec}s / ${r.n_segments} 段），请确认渲染须知`);
        openRenderModal('direct');
      }catch(e){ toast('完整回合编排失败：'+e.message, true); }
      finally{ setBusy(null); }
      return;
    }
    setBusy('正在编排完整回合运镜（不限时）…');
    try{
      const r = await api('/api/round/direct',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
          round_num: FR_SELECTED_ROUND,
          player: FR_SELECTED_PLAYER,
          director_style: 'narrative_story',
          theme_prompt: FR_THEME_PROMPT,
          preset: ADV_CFG.preset || 'master',
          motion_blur: Number(ADV_CFG.motion_blur)||0,
          depth_stream: Boolean(ADV_CFG.depth_stream),
          include_pov_pass: Boolean(FR_INCLUDE_POV),
          render_mp4: false
        })
      });
      await loadBase();
      SEL_SHOTS = new Set(SHOTS.map(s=>s.id));
      PREVIEW_TAB = 'radar';
      PRV_SHOT = 0; PRV_SEG = 0;
      await render();
      toast(`已完成 R${r.round_num} ${r.focus_player.name} 完整回合编排（${r.duration_sec}s · ${r.n_segments} 段），已在 03 预览就绪`);
      const pEl = $('#secPreview');
      if(pEl) pEl.scrollIntoView({behavior:'smooth', block:'start'});
    }catch(e){ toast('完整回合编排失败：'+e.message, true); }
    finally{ setBusy(null); }
  };
  if($('#btnPlanFullRound')) $('#btnPlanFullRound').onclick = ()=>runFullRound(false);
  if($('#btnRenderFullRound')) $('#btnRenderFullRound').onclick = ()=>runFullRound(true);
}


let _toastTimer=null;
function toast(msg,isErr=false){
  const t=$('#toast');t.textContent=trText(msg);t.className='toast show'+(isErr?' bad':'');
  clearTimeout(_toastTimer);_toastTimer=setTimeout(()=>t.className='toast',isErr?4200:2600);
}
let _busyTimer=null;
let _bannerTimer=null;
let ACTIVE_DIR_TASK=null;
let _dirPollTimer=null;

function showLiveBanner(title, sub='', state='running', autoHideMs=0){
  const b=$('#liveBanner');if(!b)return;
  clearTimeout(_bannerTimer);
  b.className='live-banner show'+(state==='done'?' done':state==='err'?' err':'');
  const dotHtml=state==='running'?'<i class="dot-live running"></i>':(state==='done'?ico('check',15):ico('alert',15));
  const cancelHtml=(state==='running'&&ACTIVE_DIR_TASK&&ACTIVE_DIR_TASK.task_id)
    ? `<button type="button" class="ghost" id="btnBannerJump">查看进度</button><button type="button" class="danger" id="btnBannerCancel">取消</button>`
    : `<button type="button" class="ghost" id="btnBannerClose">知道了</button>`;
  b.innerHTML=`<div class="live-banner-main">${dotHtml}<div style="min-width:0"><div class="live-banner-title">${esc(trText(title))}</div>${sub?`<div class="live-banner-sub">${esc(trText(sub))}</div>`:''}</div></div><div class="row" style="flex:none">${cancelHtml}</div>`;
  if($('#btnBannerClose'))$('#btnBannerClose').onclick=()=>b.classList.remove('show');
  if($('#btnBannerJump'))$('#btnBannerJump').onclick=()=>{const el=$('#secIter');if(el)el.scrollIntoView({behavior:'smooth',block:'start'})};
  if($('#btnBannerCancel'))$('#btnBannerCancel').onclick=()=>cancelActiveDirectorTask();
  if(autoHideMs>0){_bannerTimer=setTimeout(()=>b.classList.remove('show'),autoHideMs)}
}

function setBusy(label, pct=null){
  const pill=$('#workStatus'),dot=$('#statusDot'),txt=$('#statusText'),bar=$('#topbarProgress'),fill=$('#topbarProgressFill');
  clearInterval(_busyTimer);
  if(!label){
    if(pill)pill.className='pill';
    if(dot)dot.className='dot-live';
    if(txt)txt.textContent='就绪';
    if(bar)bar.classList.remove('active');
    if(fill)fill.style.width='0%';
    return;
  }
  const t0=Date.now();
  if(pill)pill.className='pill is-busy';
  if(dot)dot.className='dot-live busy';
  if(bar)bar.classList.add('active');
  if(fill)fill.style.width=(pct!=null?Math.max(8,Math.min(100,Number(pct))):32)+'%';
  const upd=()=>{
    const sec=((Date.now()-t0)/1000).toFixed(1)+'s';
    txt.innerHTML=esc(label)+(pct!=null?` <span class="st-pct">${Math.round(pct)}%</span>`:'')+' · '+sec;
  };
  upd();_busyTimer=setInterval(upd,200);
}

function updateTopbarFromTask(t){
  const pill=$('#workStatus'),dot=$('#statusDot'),txt=$('#statusText'),bar=$('#topbarProgress'),fill=$('#topbarProgressFill');
  clearInterval(_busyTimer);
  if(!t||t.status!=='running'){
    if(t&&t.status==='done'){
      if(pill)pill.className='pill is-done';
      if(dot)dot.className='dot-live';
      if(txt)txt.textContent='已完成 · '+(t.elapsed_sec||0)+'s';
      if(bar)bar.classList.remove('active');
      if(fill)fill.style.width='100%';
      setTimeout(()=>{if(!ACTIVE_DIR_TASK||ACTIVE_DIR_TASK.status!=='running')setBusy('')},4000);
    }else{setBusy('')}
    return;
  }
  if(pill)pill.className='pill is-busy';
  if(dot)dot.className='dot-live running';
  if(bar)bar.classList.add('active');
  const pct=Math.max(6,Math.min(99,Number(t.progress)||10));
  if(fill)fill.style.width=pct+'%';
  if(txt)txt.innerHTML=esc(t.phase||t.label||'处理中')+` <span class="st-pct">${pct}%</span> · ${Number(t.elapsed_sec||0).toFixed(1)}s`;
}

function renderIterLiveCardHtml(){
  const t=ACTIVE_DIR_TASK;
  if(!t)return '';
  const st=t.status||'running';
  const pct=st==='done'?100:Math.max(6,Math.min(99,Number(t.progress)||8));
  const stepIdx=Number(t.step_index)||1;
  const steps=['01 读懂本轮要求','02 AI 导演策划','03 BVH 避障编译','04 存档并对比'];
  const cls=st==='done'?' done':(st==='error'||st==='cancelled'?' err':'');
  return `<div class="iter-live-card${cls}" id="iterLiveCard">
    <div class="iter-live-head">
      <div class="iter-live-title">
        ${st==='running'?'<i class="dot-live running"></i>':(st==='done'?ico('check',15):ico('alert',15))}
        <span>${st==='running'?'正在后台异步分析并生成新版本（界面可自由交互）':(st==='done'?'本轮优化已完成并生成新版本':(st==='cancelled'?'已取消本轮优化':'本轮优化失败'))}</span>
      </div>
      <div class="row" style="gap:8px">
        <span class="mono" style="color:var(--ink);font-weight:600">${pct}% · ${Number(t.elapsed_sec||0).toFixed(1)}s</span>
        ${st==='running'?`<button type="button" class="danger" id="btnCancelIterTask">取消任务</button>`:`<button type="button" class="ghost" id="btnDismissIterCard">收起</button>`}
      </div>
    </div>
    <div class="muted" style="color:var(--text-body)">${esc(t.error||t.phase||'处理中…')}</div>
    <div class="iter-live-bar"><div class="iter-live-bar-fill" style="width:${pct}%"></div></div>
    <div class="iter-live-steps">
      ${steps.map((lbl,i)=>{
        const n=i+1;
        const sc=st==='done'||n<stepIdx?'done':(n===stepIdx&&st==='running'?'active':'');
        return `<div class="iter-step ${sc}">${sc==='done'?ico('check',12):''}<span>${lbl}</span></div>`;
      }).join('')}
    </div>
  </div>`;
}

function refreshIterLiveSlot(){
  const slot=$('#iterLiveSlot');
  if(slot){
    slot.innerHTML=renderIterLiveCardHtml();
    if($('#btnCancelIterTask'))$('#btnCancelIterTask').onclick=()=>cancelActiveDirectorTask();
    if($('#btnDismissIterCard'))$('#btnDismissIterCard').onclick=()=>{ACTIVE_DIR_TASK=null;refreshIterLiveSlot()};
  }
  const btn=$('#btnIterRefine');
  if(btn){
    const busy=Boolean(ACTIVE_DIR_TASK&&ACTIVE_DIR_TASK.status==='running');
    btn.disabled=busy;
    btn.textContent=busy?'正在分析并生成新版本…':'提交优化并生成新版本';
  }
}

async function cancelActiveDirectorTask(){
  if(!ACTIVE_DIR_TASK||!ACTIVE_DIR_TASK.task_id)return;
  try{
    await api('/api/tasks/'+encodeURIComponent(ACTIVE_DIR_TASK.task_id)+'/cancel',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
    toast('已发送取消指令，正在停止当前编排…');
  }catch(e){toast('取消失败：'+e.message,true)}
}

function startDirectorTaskPolling(task, onDone){
  ACTIVE_DIR_TASK=task;
  clearInterval(_dirPollTimer);
  updateTopbarFromTask(task);
  refreshIterLiveSlot();
  _dirPollTimer=setInterval(async()=>{
    if(!ACTIVE_DIR_TASK||!ACTIVE_DIR_TASK.task_id){clearInterval(_dirPollTimer);return}
    try{
      const cur=await api('/api/tasks/'+encodeURIComponent(ACTIVE_DIR_TASK.task_id));
      ACTIVE_DIR_TASK=cur;
      updateTopbarFromTask(cur);
      refreshIterLiveSlot();
      if(cur.status==='running'){
        const bSub=$('#liveBanner .live-banner-sub');
        if(bSub)bSub.textContent=(cur.phase||'处理中')+' · '+cur.progress+'% · '+Number(cur.elapsed_sec||0).toFixed(1)+'s（界面可自由切换浏览）';
        return;
      }
      clearInterval(_dirPollTimer);
      if(cur.status==='done'){
        const r=cur.result||{};
        const vid=(r.version&&r.version.version_id)||'新版本';
        showLiveBanner('新版本 '+vid+' 已生成完成！','总耗时 '+Number(cur.elapsed_sec||0).toFixed(1)+'s，已自动刷新雷达预览与版本对比。','done',4200);
        if(onDone)await onDone(r);
      }else if(cur.status==='cancelled'){
        showLiveBanner('已取消本轮优化','你可以修改提示词后随时重新提交。','err',3200);
      }else{
        showLiveBanner('本轮优化失败',cur.error||'未知错误','err',5000);
        toast('优化失败：'+(cur.error||'未知错误'),true);
      }
    }catch(err){
      clearInterval(_dirPollTimer);
      ACTIVE_DIR_TASK=Object.assign({},ACTIVE_DIR_TASK,{status:'error',error:err.message});
      updateTopbarFromTask(ACTIVE_DIR_TASK);
      refreshIterLiveSlot();
    }
  },600);
}

async function api(url,opt){
  const r=await fetch(url,opt);
  const txt=await r.text();
  let j;try{j=JSON.parse(txt)}catch{j={error:txt||r.statusText}}
  if(!r.ok)throw new Error(j.error||('HTTP '+r.status));
  return j;
}
function table(rows,cols){
  if(!rows||!rows.length)return '<div class="muted">暂无数据</div>';
  const numFlags=cols.map(c=>c[2]===true||isNumericCol(c[0]));
  return '<div class="table-wrap"><table><thead><tr>'+cols.map((c,i)=>`<th${numFlags[i]?' class="num"':''}>${esc(c[0])}</th>`).join('')+'</tr></thead><tbody>'+
    rows.map(r=>'<tr>'+cols.map((c,i)=>`<td${numFlags[i]?' class="num"':''}>${c[1](r)}</td>`).join('')+'</tr>').join('')+'</tbody></table></div>';
}
const getSegCands=seg=>(seg&&(seg.candidates||seg.top_candidates))||[];
const getSegTmpl=seg=>(seg&&(seg.selected_template||seg.requested_template||seg.template))||'';

// ===== App State =====
let VIEW='studio';
let SYS={},OV={},SHOTS=[],DIR=null,DIR_SHOT=0,DIR_SEG=0,RECIPES=[],SEL_RECIPE_ID='',PREFS={};
let SEL_SHOTS=new Set();
let LAST_IMPORT=null;
let PREVIEW=null,PREVIEW_TAB='radar',PRV_SHOT=0,PRV_SEG=0,PRV_CLIP=0;
let ITERS={versions:[],active_version:null},DIFF_A='',DIFF_B='',DIFF_DATA=null;
let LAST_CLIP_REVIEW=null,LAST_PROOF_REVIEW=null;
let MODAL_TAB='ai';
let DIRECT_WITH_RENDER=true;
let RENDER_JOB={status:'idle',stage:'idle',progress_pct:0,logs:[]};
let RENDER_MODAL_MODE='render_only';
let RENDER_PREFLIGHT=null;
let _renderPollTimer=null;
let ADV_CFG={preset:'master',variant:'cinema_30s',director_style:'cinematic',slowmo:'',motion_blur:'0',depth_stream:false,min_kills:'',min_duration:'',top_n:'6',player:'',allow_native_pov:false,re_plan:false};
let VARIANTS_CAT=[], CREATIVE_CAT=[], STAGE_OPTS=[];
let CP_DRAFT={
  name:'', id:'', theme:'电影叙事凝视', variant:'cinema_30s', director_style:'narrative_story',
  min_kills:2, min_duration_sec:30, min_closeup_ratio:0.60, max_far_panoramic_ratio:0.16,
  required_perspectives:['static','over_shoulder','enemy_death','dynamic_motion'],
  allow_native_pov:false, require_dual_on_first_and_last_kill:true, include_static_pure:true, include_victim_pure:true,
  rhythm_keywords:'零抖动, 静态光学变焦, 特写主体优先', avoid_rules:'禁止剧烈晃动, 少用远景航拍',
  slowmo_hint:'0.5', description:'', source_video:''
};
let CP_AI_RES=null;
let VAR_DRAFT={
  name:'', id:'', establish:'narrative_static_zoom', action:'over_shoulder', reaction:'death_eye',
  framing_pref:'closeup', rhythm_pref:'balanced', director_style:'narrative_story',
  min_kills:1, min_duration_sec:0, allow_native_pov:false, require_dual_subject:true,
  keywords:'静态拉焦, 越肩压迫, 反打特写', short_note:''
};
let FB_STATE={
  category:'bug', scene:'一键出片台', title:'', desc:'', expect:'', contact:'',
  include_diag:true, ticket_id:'CS2-'+String(Date.now()).slice(-6)
};
const AUTHOR_EMAIL='ump45.404xo0@gmail.com';
const VARIANT_ANNOT_FALLBACK={
  cinema_30s:'30s+电影多视角（禁1K，全景/静镜/越肩/反打/隔离原生POV全覆盖）',
  narrative_mix:'叙事混剪（主角瞄准跟拍+对手多角度反打，零炫技稳重叙事）',
  storyboard:'20s+单事件分镜（地图固定景别+弧线推拉，禁单杀）',
  all_kills_storyboard:'全击杀串联成片（覆盖指定玩家全部击杀并拼接完整视频）',
  classic:'经典三段跟拍（第三人称建立→自动动作→第三人称收尾，稳妥通用）',
  duel:'第二人称对峙（侧向跟拍+受害者肩后反看杀手，强化压迫感）',
  deathcam:'死亡镜头（动作后环绕倒地对手收尾，突出击杀落点）',
  ob:'OB 战术航拍（高空斜俯视全程纵览双方走位与阵型）',
  hybrid:'动感混合（侧跟切入→环绕动作→死亡镜头收尾）',
  showdown:'宿命对决（双人侧面对枪同框→阵亡最后一眼特写）',
  warzone:'战场史诗（OB 航拍建立→双人侧面对枪→阵亡最后一眼）',
  lastlook:'最后一眼（对手视角起手→环绕跟拍→阵亡特写凝视）',
  auteur_film:'v1.0.0 大师影院（库布里克对称透视→希区柯克滑动变焦→虫视史诗仰拍）',
  action_master:'v1.0.0 动作片美学（迪金斯视差揭示→昆汀急推冲击→荷兰角倾斜收尾）'
};
function getVariantItems(){
  if(VARIANTS_CAT&&VARIANTS_CAT.length)return VARIANTS_CAT;
  return Object.entries(VARIANT_ANNOT_FALLBACK).map(([id,short_note])=>({id,name:id,label:short_note,short_note,stages:{establish:'-',action:'-',reaction:'-'},_source:'builtin'}));
}
function renderVariantNoteHtml(vid){
  const item=getVariantItems().find(x=>x.id===vid);
  if(!item)return '选择多机位变体以查看三段机位分工说明。';
  const st=item.stages||{};
  const tag=item._source==='user'?'<span class="pill warn" style="margin-right:6px">自定义方案</span>':'';
  return `${tag}<b>${esc(item.id)}</b> · ${esc(item.short_note||item.label||'')} ｜ 三段：<code>${esc(st.establish||'-')} → ${esc(st.action||'-')} → ${esc(st.reaction||'-')}</code>`;
}
function applyCreativePresetToStudio(pid){
  const p=(CREATIVE_CAT||[]).find(x=>x.id===pid);
  if(!p){toast('未找到该创意导演预设',true);return}
  ADV_CFG.variant=p.variant||ADV_CFG.variant;
  ADV_CFG.director_style=p.director_style||ADV_CFG.director_style;
  ADV_CFG.min_kills=p.min_kills!=null?String(p.min_kills):'';
  ADV_CFG.min_duration=p.min_duration_sec!=null?String(p.min_duration_sec):'';
  ADV_CFG.allow_native_pov=Boolean(p.allow_native_pov);
  if(p.slowmo_hint)ADV_CFG.slowmo=String(p.slowmo_hint);
  ADV_CFG.re_plan=true;
  VIEW='studio';
  render().then(()=>{
    const d=$('#directPrompt');
    if(d&&!d.value.trim()&&p.description){d.value=p.description}
    toast('已套用创意导演预设：'+p.name+'（已自动填入风格/变体/门槛参数）');
  });
}
function buildSanitizedDiag(){
  const llm=SYS.llm||{tier:0,text:{},vision:{}};
  return {
    app:'CS2 INSIGHT Studio',
    version:SYS.release_label||'Release1.0.0',
    ticket_id:FB_STATE.ticket_id,
    active_map:OV.map_name||'-',
    rounds:OV.rounds||0,
    kills:OV.kills||0,
    shots:SHOTS.length||0,
    variant:ADV_CFG.variant||'-',
    director_style:ADV_CFG.director_style||'-',
    ai_tier:llm.tier||0,
    text_llm_ready:Boolean(llm.text&&llm.text.ready),
    vision_llm_ready:Boolean(llm.vision&&llm.vision.ready),
    theme:(UI_PREFS&&UI_PREFS.theme)||'midnight-ink',
    ua:navigator.userAgent||'-',
    viewport:`${window.innerWidth}x${window.innerHeight}`
  };
}
function buildFeedbackPayload(){
  const catMap={bug:'[Bug抓虫]',feature:'[功能许愿]',cinema:'[运镜审美]',love:'[赞赏投稿]'};
  const prefix=catMap[FB_STATE.category]||'[反馈]';
  const title=(FB_STATE.title||'').trim()||'CS2 INSIGHT 使用反馈';
  const subject=`${prefix} ${title} (#${FB_STATE.ticket_id})`;
  const lines=[
    `工单编号：#${FB_STATE.ticket_id}`,
    `反馈分类：${prefix} ｜ 模块：${FB_STATE.scene||'一键出片台'}`,
    FB_STATE.contact?`来自用户：${FB_STATE.contact}`:'',
    '',
    '【详细描述 / 复现步骤】',
    (FB_STATE.desc||'（请在此补充具体现象或想法）').trim(),
    FB_STATE.expect?`\n【期望结果 / 补充建议】\n${FB_STATE.expect.trim()}`:''
  ].filter(x=>x!==null);
  if(FB_STATE.include_diag){
    const d=buildSanitizedDiag();
    lines.push(
      '',
      '--- 自动附带脱敏环境信息（不含任何 API Key 或隐私路径）---',
      `版本: v${d.version} | 地图: ${d.active_map} | 回合/击杀/镜头: ${d.rounds}/${d.kills}/${d.shots}`,
      `变体/风格: ${d.variant} / ${d.director_style} | AI Tier: ${d.ai_tier} (Text=${d.text_llm_ready}, Vision=${d.vision_llm_ready})`,
      `主题/视口: ${d.theme} / ${d.viewport}`
    );
  }
  return {subject, body:lines.join('\n')};
}
let PLAY={raf:null,playing:false,t:0,speed:1,lastTs:0,radarImg:null,radarMap:''};

function stopPlayback(){
  PLAY.playing=false;
  if(PLAY.raf){cancelAnimationFrame(PLAY.raf);PLAY.raf=null}
  const btn=$('#btnPlayRadar');if(btn)btn.textContent='播放轨迹';
}

function updateApiBadges(){
  const llm=SYS.llm||{tier:0,text:{},vision:{}};
  const t=llm.text||{},v=llm.vision||{};
  const tb=$('#tierBadge');
  if(tb){
    if(t.ready&&v.ready){
      tb.textContent='LLM: '+(t.model||'文本')+' · 多模态: '+(v.model||'视觉');
      tb.className='api-pill-btn ok';
    }else if(v.ready){
      tb.textContent='多模态: '+(v.model||'视觉')+'（文本离线）';
      tb.className='api-pill-btn ok';
    }else if(t.ready){
      tb.textContent='LLM: '+(t.model||'文本')+'（点此加配多模态）';
      tb.className='api-pill-btn ok';
    }else{
      tb.textContent='未配模型 API · 点此 10 秒填写';
      tb.className='api-pill-btn warn';
    }
  }
  const nt=$('#navApiTag');
  if(nt){nt.textContent=(t.ready&&v.ready)?'双开':t.ready?'文本':v.ready?'多模':'API'}
}

async function openOutputFolder(opts={}){
  const relPath=(opts&&opts.relPath)||'';
  const kind=(opts&&opts.kind)||'out';
  try{
    const r=await api('/api/system/open-output-folder',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({rel_path:relPath||null,kind})
    });
    if(r.selected_file){
      const fname=r.selected_file.split(/[\\/]/).pop()||r.selected_file;
      toast('已在资源管理器中定位：'+fname);
    }else{
      toast('已打开文件夹：'+(r.folder||'成片目录'));
    }
  }catch(e){toast('打开文件夹失败：'+e.message,true)}
}
function bindFolderButtons(scope){
  (scope||document).querySelectorAll('[data-openfolder]').forEach(b=>{
    b.onclick=e=>{
      e.stopPropagation();
      openOutputFolder({relPath:b.dataset.openfolder||'',kind:b.dataset.folderkind||'out'});
    };
  });
}

async function loadBase(){
  SYS=await api('/api/system/status');
  $('#verSub').textContent='cs2cam '+(SYS.release_label||'Release1.0.0')+' · 歸藏设计';
  if($('#btnTopOpenOutFolder')&&SYS.output_folder){
    $('#btnTopOpenOutFolder').title='打开成片输出目录：'+SYS.output_folder;
  }
  updateApiBadges();

  const sel=$('#demoSel');
  const demos=SYS.analyzed_demos||[];
  if(demos.length){
    sel.innerHTML=demos.map(d=>`<option value="${esc(d.demo_name)}" ${d.demo_name===SYS.active_demo?'selected':''}>${esc(d.demo_name)} · ${esc(d.map_name)}</option>`).join('');
  }else{
    sel.innerHTML=`<option value="${esc(SYS.active_demo||'')}">${esc(SYS.active_demo||'尚未导入 Demo')}</option>`;
  }
  OV=await api('/api/overview');
  const sl=await api('/api/shotlist');
  SHOTS=sl.shots||[];
  try{
    const cat=await api('/api/creative-presets');
    VARIANTS_CAT=cat.variants||[];
    CREATIVE_CAT=cat.creative_presets||[];
    STAGE_OPTS=cat.stage_options||[];
  }catch{}
  // Initialize selected shots to all if empty or demo changed
  const ids=new Set(SHOTS.map(s=>s.id));
  SEL_SHOTS=new Set([...SEL_SHOTS].filter(id=>ids.has(id)));
  if(!SEL_SHOTS.size && SHOTS.length)SHOTS.forEach(s=>SEL_SHOTS.add(s.id));
  ADV_CFG.variant=sl.multicam_variant||ADV_CFG.variant;
  if(SYS.render_job){
    RENDER_JOB=SYS.render_job;
    if(RENDER_JOB.status==='running')startRenderPolling();
  }
}

function renderJobBannerHtml(job){
  if(!job||!job.status||job.status==='idle')return '';
  const cls=job.status==='done'?'ok':job.status==='error'?'bad':'';
  const pct=Math.max(0,Math.min(100,Number(job.progress_pct||0)));
  const logs=(job.logs||[]).slice(-4).join('\n');
  const mp4s=(job.result&&job.result.mp4_files)||[];
  return `<div class="render-banner ${cls}" id="renderStatusBanner">
    <div class="row-between">
      <div class="row" style="gap:8px">
        <span class="pill ${job.status==='done'?'ok':job.status==='error'?'bad':'accent'}">${job.status==='running'?'渲染中':job.status==='done'?'已完成':'失败'}</span>
        <b style="font-size:13px">${esc(job.stage_label||job.stage||'')}</b>
        <span class="muted">预设 ${esc(job.preset||'-')} · 已用 ${esc(job.elapsed_sec??0)}s</span>
      </div>
      <div class="row" style="gap:6px">
        ${job.status==='done'&&mp4s.length?`<button class="ink" type="button" id="btnJumpRenderedClips" style="padding:5px 10px;font-size:12px">${ico('play',13)} 查看成片 (${mp4s.length})</button><button class="sec" type="button" id="btnOpenRenderedFolder" data-openfolder="${esc(mp4s[0])}" style="padding:5px 10px;font-size:12px">${ico('folderOpen',13)} 打开所在文件夹</button>`:''}
        ${job.status==='error'?`<button class="sec" type="button" id="btnRetryRender" style="padding:5px 10px;font-size:12px">重新检查并渲染</button>`:''}
      </div>
    </div>
    <div class="render-bar"><div class="render-bar-fill" style="width:${pct}%"></div></div>
    ${job.status==='running'?'<div class="muted" style="color:var(--accent-ink)">'+ico('alert',14)+' 渲染进行中：请勿手动关闭或最小化 CS2 / HLAE 窗口，录制完成后会自动退出并封装 .mp4。</div>':''}
    ${job.error?`<div style="color:var(--bad);font-size:12px;margin-top:4px">${esc(job.error)}</div>`:''}
    ${logs?`<pre class="json" style="max-height:110px;margin-top:8px">${esc(logs)}</pre>`:''}
  </div>`;
}

function stopRenderPolling(){
  if(_renderPollTimer){clearInterval(_renderPollTimer);_renderPollTimer=null}
}

function startRenderPolling(){
  stopRenderPolling();
  const poll=async()=>{
    try{
      const j=await api('/api/render/status');
      const prev=RENDER_JOB.status;
      RENDER_JOB=j;
      const box=$('#renderBannerSlot');
      if(box){
        box.innerHTML=renderJobBannerHtml(j);
        bindRenderBannerActions();
      }
      if(j.status==='running'){
        const dot=$('#statusDot'),txt=$('#statusText');
        if(dot)dot.className='dot-live busy';
        if(txt)txt.textContent=(j.stage_label||'正在渲染 .mp4')+' · '+(j.elapsed_sec||0)+'s';
      }else{
        stopRenderPolling();
        setBusy('');
        if(prev==='running' && j.status==='done'){
          const nMp4=((j.result&&j.result.mp4_files)||[]).length;
          toast(j.dry_run?'干跑预检完成（未启动 CS2）':('成片渲染完成！产出 '+nMp4+' 个 .mp4 文件'));
          await loadBase();
          if(!j.dry_run && nMp4>0)PREVIEW_TAB='clips';
          await render();
          if(!j.dry_run && nMp4>0 && $('#secPreview'))$('#secPreview').scrollIntoView({behavior:'smooth',block:'start'});
        }else if(prev==='running' && j.status==='error'){
          toast('渲染失败：'+(j.error||'未知错误'),true);
        }
      }
    }catch(e){}
  };
  poll();
  _renderPollTimer=setInterval(poll,2000);
}

function bindRenderBannerActions(){
  const jb=$('#btnJumpRenderedClips');
  if(jb)jb.onclick=async()=>{
    await loadBase();PREVIEW_TAB='clips';await render();
    if($('#secPreview'))$('#secPreview').scrollIntoView({behavior:'smooth',block:'start'});
  };
  const fb=$('#btnOpenRenderedFolder');
  if(fb)fb.onclick=()=>openOutputFolder({relPath:fb.dataset.openfolder||''});
  const rb=$('#btnRetryRender');
  if(rb)rb.onclick=()=>openRenderModal(RENDER_MODAL_MODE||'render_only');
}

async function openRenderModal(mode){
  readAdvCfg();
  if(!SYS.active_demo){toast('请先导入或选择一个 Demo',true);return}
  if(mode==='direct_and_render' && !SEL_SHOTS.size){toast('请至少勾选 1 个镜头',true);return}
  RENDER_MODAL_MODE=mode||'render_only';
  $('#renderModal').classList.add('open');
  $('#renderModalTitle').textContent=RENDER_MODAL_MODE==='direct_and_render'
    ?'一键运镜并渲染 .mp4 — 渲染须知与预检'
    :'直接渲染 .mp4 成片 — 渲染须知与预检';
  $('#renderModalBody').innerHTML='<div class="muted" style="padding:18px 0">正在执行离线环境与 VAC 断开预检…</div>';
  await refreshRenderPreflight(ADV_CFG.preset||'master');
}

function closeRenderModal(){
  $('#renderModal').classList.remove('open');
}

async function refreshRenderPreflight(preset){
  try{
    const pf=await api('/api/render/preflight?preset='+encodeURIComponent(preset||ADV_CFG.preset||'master'));
    RENDER_PREFLIGHT=pf;
    if(pf.job)RENDER_JOB=pf.job;
    renderRenderModalBody();
  }catch(e){
    $('#renderModalBody').innerHTML=`<div class="empty">预检失败：${esc(e.message)}</div>`;
  }
}

function renderRenderModalBody(){
  const pf=RENDER_PREFLIGHT;
  if(!pf)return;
  const isDirect=RENDER_MODAL_MODE==='direct_and_render';
  const curPreset=pf.preset||ADV_CFG.preset||'master';
  const blockers=pf.blockers||[];
  const warnings=pf.warnings||[];
  const checks=pf.checks||[];
  const failedChecks=checks.filter(c=>!c.ok);
  const passedChecks=checks.filter(c=>c.ok);
  const notices=pf.notices||[];
  const running=RENDER_JOB&&RENDER_JOB.status==='running';
  const vacFlags=((pf.vac_isolation&&pf.vac_isolation.flags)||[]).join(' ');

  const renderQuickActionBtn=(qa)=>{
    if(qa==='reprobe_env'){
      return `<button type="button" class="sec" data-pf-act="reprobe">${ico('refresh',13)} 一键 R18 只读探测并回填</button>`
        + `<button type="button" class="ghost" data-pf-act="open_env">${ico('settings',13)} 打开本机环境设置</button>`;
    }
    if(qa==='open_env_settings'){
      return `<button type="button" class="sec" data-pf-act="open_env">${ico('settings',13)} 打开本机环境设置</button>`;
    }
    if(qa==='close_to_import'){
      return `<button type="button" class="sec" data-pf-act="to_import">${ico('upload',13)} 回到导入本地 Demo</button>`;
    }
    return `<button type="button" class="ghost" data-pf-act="recheck">${ico('refresh',13)} 重新检测</button>`;
  };

  const renderLinksHtml=(links)=>{
    if(!links||!links.length)return '';
    return links.map(lk=>`<a class="pf-link-btn" href="${esc(lk.url)}" target="_blank" rel="noopener noreferrer">${ico('locate',13)} <span>${esc(lk.label)}</span></a>`).join('');
  };

  const verdictTitle=failedChecks.length
    ? `有 ${failedChecks.length} 项环境要求尚未满足，按下方步骤处理后即可开始渲染`
    : '全部预检已通过，可安全开始离线渲染';
  const modeSummary=isDirect
    ? `一键编译并渲染 .mp4（已选 ${SEL_SHOTS.size} 镜）`
    : `直接渲染已编译运镜为 .mp4${pf.compiled_ready?`（已编译 ${pf.n_compiled_shots} 镜 · 预计 ${pf.expected_duration_sec??'-'}s）`:'（尚未编译，开始时自动编译）'}`;

  $('#renderModalBody').innerHTML=`
    <div class="pf-header">
      <div class="pf-verdict">
        <span class="pf-dot ${failedChecks.length?'bad':''}" aria-hidden="true"></span>
        <div style="min-width:0">
          <div class="pf-title">${esc(verdictTitle)}</div>
          <div class="pf-meta">${esc(modeSummary)}</div>
          <div class="pf-flags" data-no-i18n="1">${esc(vacFlags)}</div>
        </div>
      </div>
      <div class="pf-preset-box">
        <label for="rmPreset">成片画质预设</label>
        <select id="rmPreset">
          <option value="master" ${curPreset==='master'?'selected':''}>master · 1080p60 高画质成片（推荐）</option>
          <option value="preview" ${curPreset==='preview'?'selected':''}>preview · 720p30 快速预览</option>
          <option value="cinema" ${curPreset==='cinema'?'selected':''}>cinema · 4K60 ProRes 母带</option>
        </select>
      </div>
    </div>

    ${failedChecks.length?`
      <div class="pf-sec-head">
        <span class="pf-sec-title">问题与修复建议</span>
        <span class="pf-sec-sub">${failedChecks.length} 项待处理 · 逐条修复后点击重新检测</span>
      </div>
      <div class="pf-issues">
        ${failedChecks.map(c=>`
          <div class="pf-issue" data-check-id="${esc(c.id)}">
            <div class="pf-issue-top">
              <div class="pf-issue-name">${ico('alert',14)}<span>${esc(c.label)}</span></div>
            </div>
            <div class="pf-issue-fact">${esc(c.detail)}</div>
            ${c.cause?`<div class="pf-issue-cause">原因：${esc(c.cause)}</div>`:''}
            ${(c.steps&&c.steps.length)?`<ol class="pf-steps">${c.steps.map(st=>`<li>${esc(st)}</li>`).join('')}</ol>`:''}
            <div class="pf-actions">
              ${renderLinksHtml(c.links)}
              ${renderQuickActionBtn(c.quick_action)}
            </div>
          </div>
        `).join('')}
      </div>
    `:''}

    ${passedChecks.length?`
      <div class="pf-passed-wrap">
        <div class="pf-sec-head" style="margin-top:${failedChecks.length?'14px':'16px'}">
          <span class="pf-sec-title">已通过的预检项</span>
          <span class="pf-sec-sub">${passedChecks.length} / ${checks.length} 项就绪</span>
        </div>
        <div class="pf-passed-grid" style="margin-top:8px">
          ${passedChecks.map(c=>`
            <div class="pf-passed-row" data-check-id="${esc(c.id)}">
              <span class="pf-passed-ico">${ico('check',13)}</span>
              <div style="min-width:0">
                <div class="pf-passed-lbl">${esc(c.label)}</div>
                <div class="pf-passed-det">${esc(c.detail)}</div>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    `:''}

    ${warnings.length?`<div class="pf-warn-strip">${warnings.map(w=>'• '+esc(w)).join('<br>')}</div>`:''}

    <details class="pf-handbook">
      <summary>
        <span>查看全部环境预检排查与官方下载入口</span>
        <span class="muted">${checks.length} 项说明</span>
      </summary>
      <div class="pf-handbook-body">
        ${checks.map(c=>`
          <div class="pf-hb-item">
            <div class="pf-hb-head">
              <span>${esc(c.label)}</span>
              <span class="pf-hb-state ${c.ok?'':'bad'}">${c.ok?'PASS':'FIX NEEDED'}</span>
            </div>
            ${c.cause?`<div class="pf-issue-cause" style="margin-top:4px">${esc(c.cause)}</div>`:''}
            ${(c.steps&&c.steps.length)?`<ol class="pf-steps">${c.steps.map(st=>`<li>${esc(st)}</li>`).join('')}</ol>`:''}
            ${(c.links&&c.links.length)?`<div class="pf-actions" style="margin-top:8px">${renderLinksHtml(c.links)}</div>`:''}
          </div>
        `).join('')}
      </div>
    </details>

    <div class="pf-sec-head">
      <span class="pf-sec-title">渲染过程须知</span>
      <span class="pf-sec-sub">请逐条阅读，确保高质量成片</span>
    </div>
    <div class="notice-list">
      ${notices.map(n=>`<div class="notice-item ${esc(n.level||'quality')}">
        <div class="nt">${n.level==='critical'?''+ico('ban',14)+'':n.level==='safety'?''+ico('shield',14)+'':''+ico('spark',14)+''} ${esc(n.title)}</div>
        <div class="nd">${esc(n.detail)}</div>
      </div>`).join('')}
    </div>

    <label class="ack-box toggle"><input type="checkbox" role="switch" id="rmAckCheck"><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span>
      <div>
        <div style="font-size:13px;font-weight:600;color:var(--ink)">我已阅读并同意上述渲染须知</div>
        <div class="muted">我确认：渲染开始后不会手动关闭或最小化 CS2 窗口，已关闭第三方反作弊客户端，并知晓本次运行将在 -insecure 离线模式下执行。</div>
      </div>
    </label>

    <div class="row-between" style="margin-top:14px;flex-wrap:wrap;gap:10px">
      <div class="row">
        <button type="button" class="btn-render lg" id="btnConfirmStartRender" disabled>${ico('film',14)} 确认并开始渲染 .mp4</button>
        <button type="button" class="sec" id="btnConfirmDryRunRender" ${running?'disabled':''}>仅干跑校验命令（不启动 CS2）</button>
      </div>
      <span class="muted">${running?'当前已有渲染任务正在进行中':blockers.length?'请先解决上方红色阻断项后再点「重新检测」':'确认勾选后即可一键开始'}</span>
    </div>
  `;

  $('#renderModalBody').querySelectorAll('[data-pf-act]').forEach(btn=>{
    btn.onclick=async()=>{
      const act=btn.dataset.pfAct;
      if(act==='open_env'){
        closeRenderModal();
        openSettingsModal('env');
        return;
      }
      if(act==='to_import'){
        closeRenderModal();
        VIEW='studio';
        await render();
        const imp=$('#secImport');
        if(imp)imp.scrollIntoView({behavior:'smooth',block:'start'});
        return;
      }
      if(act==='reprobe'){
        btn.disabled=true;
        try{
          const det=await api('/api/settings/detect');
          const payload={};
          if(det.cs2_exe)payload.cs2_exe=det.cs2_exe;
          if(det.hlae_exe)payload.hlae_exe=det.hlae_exe;
          if(det.steam_dir)payload.steam_dir=det.steam_dir;
          if(det.recommended_workspace && !(SYS.config_summary&&SYS.config_summary.workspace))payload.workspace=det.recommended_workspace;
          if(Object.keys(payload).length){
            const sv=await api('/api/settings/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
            if(sv&&sv.config_summary)SYS.config_summary=sv.config_summary;
            toast('已完成 R18 只读探测并自动回填路径，正在重新预检');
          }else{
            toast('未在常见目录探测到新组件，请先下载安装或手动指定路径',true);
          }
          await refreshRenderPreflight($('#rmPreset')?$('#rmPreset').value:curPreset);
        }catch(e){
          toast('探测失败：'+e.message,true);
          btn.disabled=false;
        }
        return;
      }
      await refreshRenderPreflight($('#rmPreset')?$('#rmPreset').value:curPreset);
    };
  });

  const sel=$('#rmPreset');
  if(sel)sel.onchange=()=>{
    ADV_CFG.preset=sel.value;
    const ap=$('#advPreset');if(ap)ap.value=sel.value;
    refreshRenderPreflight(sel.value);
  };
  const ack=$('#rmAckCheck'),go=$('#btnConfirmStartRender');
  const syncGo=()=>{if(go)go.disabled=Boolean(!ack.checked||blockers.length||running)};
  if(ack)ack.onchange=syncGo;
  syncGo();

  const buildPayload=(dryRun)=>{
    readAdvCfg();
    const prEl=$('#directPrompt');
    return {
      mode:RENDER_MODAL_MODE,
      preset:$('#rmPreset')?$('#rmPreset').value:(ADV_CFG.preset||'master'),
      ack_notices:Boolean(ack&&ack.checked),
      dry_run:Boolean(dryRun),
      compile_first:RENDER_MODAL_MODE==='direct_and_render',
      prompt:prEl?prEl.value.trim():'',
      shot_ids:[...SEL_SHOTS],
      variant:ADV_CFG.variant,
      director_style:ADV_CFG.director_style,
      slowmo:ADV_CFG.slowmo||null,
      motion_blur:Number(ADV_CFG.motion_blur||0),
      depth_stream:ADV_CFG.depth_stream,
      allow_native_pov:ADV_CFG.allow_native_pov,
      re_plan:ADV_CFG.re_plan,
      min_kills:ADV_CFG.min_kills||null,
      min_duration:Number(ADV_CFG.min_duration||0),
      top_n:Number(ADV_CFG.top_n||6),
      player:ADV_CFG.player,
    };
  };

  if(go)go.onclick=async()=>{
    go.disabled=true;
    try{
      const r=await api('/api/render/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(buildPayload(false))});
      RENDER_JOB=r.job||{status:'running',stage_label:'正在启动渲染'};
      closeRenderModal();
      toast('已启动离线渲染任务，请勿关闭 CS2 窗口');
      startRenderPolling();
    }catch(e){
      toast('启动渲染失败：'+e.message,true);
      syncGo();
    }
  };
  const dryBtn=$('#btnConfirmDryRunRender');
  if(dryBtn)dryBtn.onclick=async()=>{
    dryBtn.disabled=true;
    try{
      const r=await api('/api/render/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(buildPayload(true))});
      RENDER_JOB=r.job||{status:'running',stage_label:'正在干跑预检'};
      closeRenderModal();
      toast('已启动干跑预检（不启动 CS2）');
      startRenderPolling();
    }catch(e){
      toast('干跑失败：'+e.message,true);
      dryBtn.disabled=false;
    }
  };
}

function drawStaticRadar(seg){
  const cands=getSegCands(seg);
  const pts=[];
  cands.forEach(c=>{
    const r=c.radar||{};
    (r.cam_xy||r.cam||[]).forEach(p=>pts.push(p));
    (r.subject_xy||r.subject||[]).forEach(p=>pts.push(p));
    (r.other_xy||r.other||[]).forEach(p=>pts.push(p));
  });
  if(!pts.length)return '<div class="empty">这段镜头暂无雷达轨迹数据。</div>';
  let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity;
  pts.forEach(p=>{if(p[0]<minX)minX=p[0];if(p[0]>maxX)maxX=p[0];if(p[1]<minY)minY=p[1];if(p[1]>maxY)maxY=p[1]});
  const pad=Math.max(45,0.16*Math.max(maxX-minX,maxY-minY,100));
  minX-=pad;maxX+=pad;minY-=pad;maxY+=pad;
  const W=460,H=230;
  const sx=x=>16+((x-minX)/Math.max(1,maxX-minX))*(W-32);
  const sy=y=>H-16-((y-minY)/Math.max(1,maxY-minY))*(H-32);
  const poly=(arr,col,w=2,dash='')=>arr&&arr.length?`<polyline fill="none" stroke="${col}" stroke-width="${w}" ${dash?`stroke-dasharray="${dash}"`:''} points="${arr.map(p=>sx(p[0]).toFixed(1)+','+sy(p[1]).toFixed(1)).join(' ')}"/>`:'';
  const r0=(cands[0]||{}).radar||{};
  const colors=['#d4a04a','#7aa2d4','#8fb996'];
  let svg=`<svg class="radar-svg" viewBox="0 0 ${W} ${H}">`;
  svg+=poly(r0.subject_xy||r0.subject,'#63b98c',3);
  svg+=poly(r0.other_xy||r0.other,'#d96f5f',2,'4 3');
  cands.forEach((c,i)=>{const r=c.radar||{};svg+=poly(r.cam_xy||r.cam,colors[i%3],i===0?2.6:1.6,i===0?'':'5 4')});
  svg+='</svg>';
  return svg;
}

// ===== Live Interactive Camera Choreography Canvas Player =====
function ensureRadarImg(radarInfo){
  if(!radarInfo||!radarInfo.map_name)return null;
  if(PLAY.radarMap===radarInfo.map_name && PLAY.radarImg)return PLAY.radarImg;
  PLAY.radarMap=radarInfo.map_name;
  const img=new Image();
  img.onload=()=>{drawPreviewCanvas()};
  img.src='/api/director/radar/'+encodeURIComponent(radarInfo.map_name);
  PLAY.radarImg=img;
  return img;
}
function getActivePreviewSeg(){
  if(!PREVIEW||!(PREVIEW.shots||[]).length)return {sh:null,seg:null};
  PRV_SHOT=Math.min(PRV_SHOT,PREVIEW.shots.length-1);
  const sh=PREVIEW.shots[PRV_SHOT];
  const segs=sh.segments||[];
  PRV_SEG=Math.min(PRV_SEG,Math.max(0,segs.length-1));
  return {sh,seg:segs[PRV_SEG]||null};
}
function interpArr(arr,u){
  if(!arr||!arr.length)return null;
  if(arr.length===1)return arr[0];
  const pos=Math.max(0,Math.min(1,u))*(arr.length-1);
  const i0=Math.floor(pos),i1=Math.min(arr.length-1,i0+1),f=pos-i0;
  if(Math.hypot(arr[i1][0]-arr[i0][0],arr[i1][1]-arr[i0][1])>360)return f<0.5?arr[i0]:arr[i1];
  return [arr[i0][0]+(arr[i1][0]-arr[i0][0])*f,arr[i0][1]+(arr[i1][1]-arr[i0][1])*f];
}
function interpKf(kfs,u){
  if(!kfs||!kfs.length)return null;
  if(kfs.length===1)return kfs[0];
  const pos=Math.max(0,Math.min(1,u))*(kfs.length-1);
  const i0=Math.floor(pos),i1=Math.min(kfs.length-1,i0+1),f=pos-i0;
  const a=kfs[i0],b=kfs[i1];
  let dy=b.yaw-a.yaw;while(dy>180)dy-=360;while(dy<-180)dy+=360;
  return {
    t:a.t+(b.t-a.t)*f,x:a.x+(b.x-a.x)*f,y:a.y+(b.y-a.y)*f,z:a.z+(b.z-a.z)*f,
    fov:a.fov+(b.fov-a.fov)*f,pitch:a.pitch+(b.pitch-a.pitch)*f,yaw:a.yaw+dy*f,
  };
}
function drawPreviewCanvas(){
  const cv=$('#radarCanvas');if(!cv)return;
  const ctx=cv.getContext('2d');
  const dpr=window.devicePixelRatio||1;
  const cssW=cv.clientWidth||600,cssH=cv.clientHeight||340;
  if(cv.width!==Math.round(cssW*dpr)||cv.height!==Math.round(cssH*dpr)){
    cv.width=Math.round(cssW*dpr);cv.height=Math.round(cssH*dpr);
  }
  ctx.setTransform(dpr,0,0,dpr,0,0);
  ctx.fillStyle='#12100e';ctx.fillRect(0,0,cssW,cssH);

  const {sh,seg}=getActivePreviewSeg();
  if(!seg){
    ctx.fillStyle='#9a8c75';ctx.font='13px sans-serif';ctx.fillText('暂无运镜轨迹，请先点击「一键直接运镜」生成编译结果。',24,cssH/2);return;
  }
  const rad=seg.radar||{};
  const camXY=rad.cam_xy||rad.cam||(seg.keyframes||[]).map(k=>[k.x,k.y]);
  const subjXY=rad.subject_xy||rad.subject||[];
  const otherXY=rad.other_xy||rad.other||[];
  const smokes=rad.smokes||[];
  const allPts=[...camXY,...subjXY,...otherXY];
  if(!allPts.length){
    ctx.fillStyle='#9a8c75';ctx.font='13px sans-serif';ctx.fillText('此段缺少坐标采样（可能为原生 POV 隔离段）。',24,cssH/2);return;
  }

  let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity;
  allPts.forEach(p=>{if(p[0]<minX)minX=p[0];if(p[0]>maxX)maxX=p[0];if(p[1]<minY)minY=p[1];if(p[1]>maxY)maxY=p[1]});
  const span=Math.max(maxX-minX,maxY-minY,360);
  const cx=(minX+maxX)/2,cy=(minY+maxY)/2;
  const worldHalf=span*0.66;
  const pad=22;
  const scalePx=Math.min((cssW-pad*2)/(worldHalf*2),(cssH-pad*2)/(worldHalf*2));
  const sx=x=>cssW/2+(x-cx)*scalePx;
  const sy=y=>cssH/2-(y-cy)*scalePx;

  // Draw real CS2 radar map if available
  const rInfo=PREVIEW.radar;
  if(rInfo&&rInfo.pos_x!=null&&rInfo.pos_y!=null&&rInfo.scale){
    const img=ensureRadarImg(rInfo);
    if(img&&img.complete&&img.naturalWidth>0){
      const wx0=rInfo.pos_x,wy0=rInfo.pos_y;
      const wSpan=img.naturalWidth*Number(rInfo.scale);
      ctx.save();ctx.globalAlpha=0.52;
      ctx.drawImage(img,sx(wx0),sy(wy0),wSpan*scalePx,wSpan*scalePx);
      ctx.restore();
    }
  }else{
    // Subtle architectural grid
    ctx.strokeStyle='rgba(236,226,207,0.06)';ctx.lineWidth=1;
    const step=256;
    for(let gx=Math.floor((cx-worldHalf)/step)*step;gx<=cx+worldHalf;gx+=step){
      const px=sx(gx);ctx.beginPath();ctx.moveTo(px,0);ctx.lineTo(px,cssH);ctx.stroke();
    }
    for(let gy=Math.floor((cy-worldHalf)/step)*step;gy<=cy+worldHalf;gy+=step){
      const py=sy(gy);ctx.beginPath();ctx.moveTo(0,py);ctx.lineTo(cssW,py);ctx.stroke();
    }
  }

  // Smokes
  smokes.forEach(sm=>{
    const scx=sm[0]??sm.x,scy=sm[1]??sm.y,sr=sm[3]??sm.r??144;
    if(scx==null)return;
    ctx.beginPath();ctx.arc(sx(scx),sy(scy),sr*scalePx,0,Math.PI*2);
    ctx.fillStyle='rgba(190,185,175,0.22)';ctx.fill();
    ctx.strokeStyle='rgba(236,226,207,0.4)';ctx.lineWidth=1;ctx.setLineDash([3,3]);ctx.stroke();ctx.setLineDash([]);
  });

  const drawPath=(arr,col,w,dash)=>{
    if(!arr.length)return;
    ctx.beginPath();ctx.strokeStyle=col;ctx.lineWidth=w;if(dash)ctx.setLineDash(dash);
    arr.forEach((p,i)=>{
      const px=sx(p[0]),py=sy(p[1]);
      if(i===0){ctx.moveTo(px,py);return}
      const prev=arr[i-1];
      if(Math.hypot(p[0]-prev[0],p[1]-prev[1])>360)ctx.moveTo(px,py);
      else ctx.lineTo(px,py);
    });
    ctx.stroke();ctx.setLineDash([]);
  };
  drawPath(otherXY,'#d96f5f',2,[5,4]);
  drawPath(subjXY,'#63b98c',2.6,null);
  drawPath(camXY,'#d4a04a',2,[4,3]);

  const u=PLAY.t;
  const kf=interpKf(seg.keyframes,u);
  const cPos=kf?[kf.x,kf.y]:interpArr(camXY,u);
  const sPos=interpArr(subjXY,u);
  const oPos=interpArr(otherXY,u);
  const yawDeg=kf?kf.yaw:(rad.yaw_mid??0);
  const fovDeg=kf?kf.fov:(rad.fov_mid??85);

  // Camera FOV viewing cone
  if(cPos){
    const px=sx(cPos[0]),py=sy(cPos[1]);
    const coneLen=Math.max(85,Math.min(180,cssW*0.24));
    const yawRad=yawDeg*Math.PI/180;
    const halfFov=(Math.min(120,Math.max(25,fovDeg))/2)*Math.PI/180;
    // Canvas y is inverted vs CS2 world y
    const a1=-(yawRad-halfFov),a2=-(yawRad+halfFov);
    ctx.beginPath();ctx.moveTo(px,py);
    ctx.arc(px,py,coneLen,a2,a1);ctx.closePath();
    ctx.fillStyle='rgba(212,160,74,0.22)';ctx.fill();
    ctx.strokeStyle='rgba(212,160,74,0.85)';ctx.lineWidth=1.2;ctx.stroke();
    ctx.beginPath();ctx.arc(px,py,6,0,Math.PI*2);
    ctx.fillStyle='#d4a04a';ctx.fill();ctx.strokeStyle='#0e0d0c';ctx.lineWidth=1.5;ctx.stroke();
  }
  if(oPos){
    ctx.beginPath();ctx.arc(sx(oPos[0]),sy(oPos[1]),5.5,0,Math.PI*2);
    ctx.fillStyle='#d96f5f';ctx.fill();
  }
  if(sPos){
    ctx.beginPath();ctx.arc(sx(sPos[0]),sy(sPos[1]),6.5,0,Math.PI*2);
    ctx.fillStyle='#63b98c';ctx.fill();ctx.strokeStyle='#0e0d0c';ctx.lineWidth=1.5;ctx.stroke();
  }

  // Update live telemetry panel
  const tv=$('#telTick');
  if(tv){
    const tStart=Number(seg.start_tick||0),tEnd=Number(seg.end_tick||0);
    tv.textContent=tEnd>tStart?Math.round(tStart+(tEnd-tStart)*u):'-';
    $('#telFov').textContent=fovDeg.toFixed(1)+'°';
    $('#telYaw').textContent=yawDeg.toFixed(1)+'°';
    $('#telPitch').textContent=(kf?kf.pitch:0).toFixed(1)+'°';
    $('#telZ').textContent=(kf?kf.z:(rad.cam_mid?rad.cam_mid[2]:0)).toFixed(0)+'u';
    $('#telTime').textContent=Math.round(u*100)+'%';
  }
}
function tickPlayback(ts){
  if(!PLAY.playing)return;
  if(!PLAY.lastTs)PLAY.lastTs=ts;
  const dt=(ts-PLAY.lastTs)/1000;PLAY.lastTs=ts;
  PLAY.t+=dt*0.28*PLAY.speed;
  if(PLAY.t>1){PLAY.t=0}
  const sc=$('#radarScrub');if(sc)sc.value=String(Math.round(PLAY.t*1000));
  drawPreviewCanvas();
  PLAY.raf=requestAnimationFrame(tickPlayback);
}

// ===== Render Studio View (Main 4-Step Lazy Workflow) =====
const ROUTING_TASKS=[
  {id:'direct',label:'一键直接运镜',desc:'把自然语言要求转成分镜方案',opts:[['text','文本 LLM 负责'],['vision','复用多模态模型'],['off','仅本地规则引擎']]},
  {id:'refine',label:'多轮提示词优化',desc:'连续对话微调并留档对比',opts:[['text','文本 LLM 负责'],['vision','复用多模态模型'],['off','仅本地规则引擎']]},
  {id:'recipe_design',label:'自然语言生成配方',desc:'生成可复用的运镜 JSON',opts:[['text','文本 LLM 负责'],['vision','复用多模态模型'],['off','仅本地规则引擎']]},
  {id:'diagnose_chat',label:'报错诊断 & 问答',desc:'人话排障与 Insight Agent',opts:[['text','文本 LLM 负责'],['vision','复用多模态模型'],['off','仅本地规则引擎']]},
  {id:'vision_review',label:'成片 / 拼图审美审片',desc:'看画面挑构图问题并自动返修',opts:[['vision','多模态模型负责'],['off','仅本地像素 QC']]},
  {id:'video_recipe',label:'参考视频扒谱导出',desc:'直链 video_url 或本地视频提炼',opts:[['vision','多模态模型负责'],['off','仅本地光流提取']]},
];

function slotKeyHint(st){
  if(!st)return '未配置';
  if(st.has_saved_key)return '已保存在本机 config.json：'+esc(st.key_masked||'••••••');
  if(st.key_source&&st.key_source.startsWith('env:'))return '当前读取环境变量 '+esc(st.key_source.slice(4))+'（'+esc(st.key_masked||'••••••')+'）';
  return '尚未填写 API Key（无 Key 时自动降级本地引擎）';
}

function renderAiSettingsPanel(pfx){
  const llm=SYS.llm||{tier:0,text:{},vision:{},routing:{},presets:{text:[],vision:[]}};
  const t=llm.text||{},v=llm.vision||{},rt=llm.routing||{};
  const presets=llm.presets||{text:[],vision:[]};
  const tPresets=presets.text||[],vPresets=presets.vision||[];
  const mkChips=(slot,list)=>list.map(p=>`<button type="button" class="preset-chip" data-pfx="${pfx}" data-slot="${slot}" data-preset="${esc(p.id)}" title="${esc(p.base_url||'自定义')}">${esc(p.label)} <span class="ptag">${esc(p.tag||'')}</span></button>`).join('');
  return `<div class="ai-cfg-wrap" id="${pfx}_aiWrap">
    <div class="combo-bar">
      <span class="mono" style="color:var(--accent-ink)">懒人一键组合</span>
      <button type="button" class="sec" data-combo="bailian_realtime_all" data-pfx="${pfx}">${ico('bolt',14)} 百炼 Realtime 双模（Qwen3.8-Omni-Flash-Realtime · WebSocket）</button>
      <button type="button" class="sec" data-combo="bailian_all" data-pfx="${pfx}">${ico('bolt',14)} 阿里云百炼全套（Qwen4-35B + Qwen3.8-Omni）</button>
      <button type="button" class="sec" data-combo="ds_bailian" data-pfx="${pfx}">${ico('bolt',14)} 省钱经典（DeepSeek + 百炼 Qwen3.8-Omni）</button>
      <button type="button" class="ghost" id="${pfx}_syncKey">${ico('swap',14)} 两端同步 API Key</button>
    </div>

    <div class="grid2">
      <div class="api-card ${t.ready?'ready':''}">
        <div class="api-card-head">
          <div>
            <div class="api-card-title">A · 文本 LLM API</div>
            <div class="muted">${t.ready?'已就绪 · '+esc(t.model||''):'未配置（自动走 Tier 0 本地规则）'}</div>
          </div>
          <label class="toggle"><input type="checkbox" role="switch" id="${pfx}_tEn" ${t.enabled!==false?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">启用</span></label>
        </div>
        <div class="api-role-bar">负责：一键运镜编排 · 多轮提示词优化 · 自然语言配方 · 报错诊断问答</div>
        <div class="preset-chips">${mkChips('text',tPresets)}</div>
        <div class="field">
          <label>API Key（留空保持已存密钥，直接粘贴即可用）</label>
          <div class="key-row">
            <input type="password" id="${pfx}_tKey" placeholder="${t.has_saved_key?'已保存 ('+esc(t.key_masked||'••••••')+')，留空不改':'粘贴 sk-... 密钥'}" autocomplete="off">
            <button type="button" class="ghost" data-eye="${pfx}_tKey" title="显示/隐藏">显</button>
            ${t.has_saved_key?`<button type="button" class="danger" id="${pfx}_tClear">清除</button>`:''}
          </div>
          <div class="muted" style="margin-top:3px" id="${pfx}_tKeyHint">${slotKeyHint(t)}</div>
        </div>
        <div class="grid2">
          <div class="field"><label>模型名 Model</label><input type="text" id="${pfx}_tModel" value="${esc(t.model||'deepseek-chat')}" placeholder="deepseek-chat / qwen4-35b-a3b"></div>
          <div class="field"><label>协议格式</label>
            <select id="${pfx}_tProv">
              <option value="openai_compat" ${(t.provider||'openai_compat')==='openai_compat'?'selected':''}>OpenAI 兼容（DeepSeek/百炼/火山/硅基）</option>
              <option value="dashscope_realtime" ${t.provider==='dashscope_realtime'?'selected':''}>阿里云百炼 Realtime WebSocket（Qwen3.8-Omni-Flash-Realtime）</option>
              <option value="gemini" ${t.provider==='gemini'?'selected':''}>Google Gemini REST</option>
            </select>
          </div>
        </div>
        <div class="field"><label>Base URL / WSS 地址（Realtime 可留空按 Workspace 自动拼接）</label><input type="text" id="${pfx}_tUrl" value="${esc(t.base_url||'')}" placeholder="https://api.deepseek.com/v1 或留空"></div>
        <div class="grid2">
          <div class="field"><label>百炼 Workspace ID（Realtime 可选）</label><input type="text" id="${pfx}_tWorkspace" value="${esc(t.workspace_id||'')}" placeholder="留空走公共域名，或填 ws-xxxx"></div>
          <div class="field"><label>Realtime 地域</label>
            <select id="${pfx}_tRegion">
              <option value="cn-beijing" ${(t.region||'cn-beijing')==='cn-beijing'?'selected':''}>华北2（北京）cn-beijing</option>
              <option value="ap-southeast-1" ${t.region==='ap-southeast-1'?'selected':''}>新加坡 ap-southeast-1</option>
            </select>
          </div>
        </div>
        <details class="adv" style="margin-top:2px">
          <summary>高级选项（环境变量名 / 超时时间）</summary>
          <div class="adv-body" style="padding:10px 12px">
            <div class="grid2">
              <div class="field"><label>备用环境变量名</label><input type="text" id="${pfx}_tEnv" value="${esc(t.api_key_env||'DEEPSEEK_API_KEY')}"></div>
              <div class="field"><label>超时（秒）</label><input type="number" id="${pfx}_tTimeout" min="5" max="300" value="${esc(t.timeout_sec||45)}"></div>
            </div>
          </div>
        </details>
        <div class="row-between">
          <button type="button" class="sec" id="${pfx}_tTest">${ico('plug',14)} 测试文本 LLM 连通性</button>
          <span class="pill ${t.ready?'ok':'warn'}" id="${pfx}_tBadge">${t.ready?'已就绪':'离线兜底'}</span>
        </div>
        <div class="probe-box" id="${pfx}_tProbe">填完后点「测试」可立刻测延迟与排错（支持未保存草稿）。</div>
      </div>

      <div class="api-card ${v.ready?'ready':''}">
        <div class="api-card-head">
          <div>
            <div class="api-card-title">B · 多模态模型 API（视觉 / 视频）</div>
            <div class="muted">${v.ready?'已就绪 · '+esc(v.model||''):'未配置（自动走本地像素 QC / 光流）'}</div>
          </div>
          <label class="toggle"><input type="checkbox" role="switch" id="${pfx}_vEn" ${v.enabled!==false?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">启用</span></label>
        </div>
        <div class="api-role-bar">负责：成片/拼图审美审片 · 一键视觉返修 · 参考视频直链（video_url）扒谱</div>
        <div class="preset-chips">${mkChips('vision',vPresets)}</div>
        <div class="field">
          <label>API Key（留空保持已存密钥，百炼可与左侧共用同一把 sk- Key）</label>
          <div class="key-row">
            <input type="password" id="${pfx}_vKey" placeholder="${v.has_saved_key?'已保存 ('+esc(v.key_masked||'••••••')+')，留空不改':'粘贴 sk-... 或 AIza... 密钥'}" autocomplete="off">
            <button type="button" class="ghost" data-eye="${pfx}_vKey" title="显示/隐藏">显</button>
            ${v.has_saved_key?`<button type="button" class="danger" id="${pfx}_vClear">清除</button>`:''}
          </div>
          <div class="muted" style="margin-top:3px" id="${pfx}_vKeyHint">${slotKeyHint(v)}</div>
        </div>
        <div class="grid2">
          <div class="field"><label>模型名 Model</label><input type="text" id="${pfx}_vModel" value="${esc(v.model||'gemini-2.5-flash')}" placeholder="qwen3.8-omni-flash / qwen4-35b-a3b"></div>
          <div class="field"><label>协议格式</label>
            <select id="${pfx}_vProv">
              <option value="openai_compat" ${(v.provider||'gemini')==='openai_compat'?'selected':''}>OpenAI 兼容（百炼 Qwen / 豆包 / 硅基）</option>
              <option value="dashscope_realtime" ${v.provider==='dashscope_realtime'?'selected':''}>阿里云百炼 Realtime WebSocket（Qwen3.8-Omni-Flash-Realtime）</option>
              <option value="gemini" ${(v.provider||'gemini')==='gemini'?'selected':''}>Google Gemini REST</option>
            </select>
          </div>
        </div>
        <div class="field"><label>Base URL / WSS 地址（Realtime 可留空按 Workspace 自动拼接）</label><input type="text" id="${pfx}_vUrl" value="${esc(v.base_url||'')}" placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1 或留空"></div>
        <div class="grid2">
          <div class="field"><label>百炼 Workspace ID（Realtime 可选）</label><input type="text" id="${pfx}_vWorkspace" value="${esc(v.workspace_id||'')}" placeholder="留空走公共域名，或填 ws-xxxx"></div>
          <div class="field"><label>Realtime 地域</label>
            <select id="${pfx}_vRegion">
              <option value="cn-beijing" ${(v.region||'cn-beijing')==='cn-beijing'?'selected':''}>华北2（北京）cn-beijing</option>
              <option value="ap-southeast-1" ${v.region==='ap-southeast-1'?'selected':''}>新加坡 ap-southeast-1</option>
            </select>
          </div>
        </div>
        <div class="row-between" style="padding:7px 9px;background:var(--paper-2);border:1px solid var(--line-subtle);border-radius:var(--r-ui)">
          <label class="toggle"><input type="checkbox" role="switch" id="${pfx}_vVidUrl" ${v.supports_video_url?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">支持直传视频 video_url（免本地逐帧截图）</span></label>
          <div class="row" style="gap:6px">
            <span class="muted">默认 FPS</span>
            <select id="${pfx}_vFps" style="width:76px;padding:4px 6px;font-size:12px">
              ${[1,2,4,6,8].map(f=>`<option value="${f}" ${Number(v.video_fps||2)===f?'selected':''}>${f} fps</option>`).join('')}
            </select>
          </div>
        </div>
        <details class="adv" style="margin-top:2px">
          <summary>高级选项（环境变量名 / 超时时间）</summary>
          <div class="adv-body" style="padding:10px 12px">
            <div class="grid2">
              <div class="field"><label>备用环境变量名</label><input type="text" id="${pfx}_vEnv" value="${esc(v.api_key_env||'GEMINI_API_KEY')}"></div>
              <div class="field"><label>超时（秒）</label><input type="number" id="${pfx}_vTimeout" min="5" max="300" value="${esc(v.timeout_sec||60)}"></div>
            </div>
          </div>
        </details>
        <div class="row-between">
          <button type="button" class="sec" id="${pfx}_vTest">${ico('plug',14)} 测试多模态连通性</button>
          <span class="pill ${v.ready?'ok':'warn'}" id="${pfx}_vBadge">${v.ready?'已就绪':'像素 QC'}</span>
        </div>
        <div class="probe-box" id="${pfx}_vProbe">填完后点「测试」可立刻测延迟与排错（支持未保存草稿）。</div>
      </div>
    </div>

    <div class="card">
      <div class="row-between" style="margin-bottom:8px">
        <span class="mono">任务分工路由（谁负责哪个环节）</span>
        <span class="muted">只填了多模态 Key？可以把文本任务也切到「复用多模态模型」。</span>
      </div>
      <div class="routing-grid">
        ${ROUTING_TASKS.map(tk=>`<div class="routing-item">
          <div><div class="rl">${esc(tk.label)}</div><div class="rd">${esc(tk.desc)}</div></div>
          <select id="${pfx}_rt_${tk.id}">${tk.opts.map(([val,lbl])=>`<option value="${val}" ${(rt[tk.id]||tk.opts[0][0])===val?'selected':''}>${esc(lbl)}</option>`).join('')}</select>
        </div>`).join('')}
      </div>
    </div>

    <div class="row-between" style="padding-top:4px">
      <div class="row">
        <button type="button" class="act lg" id="${pfx}_saveAi">保存并立即生效</button>
        <button type="button" class="sec" id="${pfx}_testAll">一键测试全部已填 API</button>
      </div>
      <span class="muted">密钥仅存本机 config.json，接口绝不回显明文；百炼请用通用 sk- 按量 Key，勿混用 sk-sp-。</span>
    </div>
  </div>`;
}

function renderEnvSettingsPanel(pfx){
  const cs=SYS.config_summary||{};
  return `<div class="panel" style="margin-top:0"><h3>本机环境与 R18 安全探测</h3>
    <div class="grid2">
      <div><div class="field"><label>工作区目录</label><input type="text" id="${pfx}_cfgWs" value="${esc(cs.workspace||'')}"></div><div class="field" style="margin-top:8px"><label>cs2.exe</label><input type="text" id="${pfx}_cfgCs2" value="${esc(cs.cs2_exe||'')}"></div></div>
      <div><div class="field"><label>HLAE.exe</label><input type="text" id="${pfx}_cfgHlae" value="${esc(cs.hlae_exe||'')}"></div><div class="field" style="margin-top:8px"><label>Steam 目录</label><input type="text" id="${pfx}_cfgSteam" value="${esc(cs.steam_dir||'')}"></div></div>
    </div>
    <div class="row" style="margin-top:12px">
      <button type="button" class="act" id="${pfx}_btnSaveEnv">保存本机路径</button>
      <button type="button" class="sec" id="${pfx}_btnDetect">R18 只读探测</button>
      <button type="button" class="sec" id="${pfx}_btnDoctor">运行 doctor</button>
      <button type="button" class="sec" id="${pfx}_btnExp">运行 experience --check</button>
    </div>
    <pre class="json" id="${pfx}_envOut">点击探测或自检查看结果。</pre>
  </div>`;
}

function collectAiDraft(pfx,slot,clearFlags){
  const g=id=>$('#'+pfx+'_'+id);
  const isT=slot==='text';
  const obj={
    enabled:g(isT?'tEn':'vEn')?g(isT?'tEn':'vEn').checked:true,
    provider:g(isT?'tProv':'vProv')?g(isT?'tProv':'vProv').value:(isT?'openai_compat':'gemini'),
    base_url:g(isT?'tUrl':'vUrl')?g(isT?'tUrl':'vUrl').value.trim():'',
    model:g(isT?'tModel':'vModel')?g(isT?'tModel':'vModel').value.trim():'',
    api_key_env:g(isT?'tEnv':'vEnv')?g(isT?'tEnv':'vEnv').value.trim():'',
    timeout_sec:g(isT?'tTimeout':'vTimeout')?Number(g(isT?'tTimeout':'vTimeout').value||45):45,
    workspace_id:g(isT?'tWorkspace':'vWorkspace')?g(isT?'tWorkspace':'vWorkspace').value.trim():'',
    region:g(isT?'tRegion':'vRegion')?g(isT?'tRegion':'vRegion').value:'cn-beijing',
  };
  if(!isT){
    obj.supports_video_url=g('vVidUrl')?g('vVidUrl').checked:false;
    obj.video_fps=g('vFps')?Number(g('vFps').value||2):2;
  }
  const keyVal=g(isT?'tKey':'vKey')?g(isT?'tKey':'vKey').value.trim():'';
  if(keyVal)obj.api_key=keyVal;
  if(clearFlags&&clearFlags[slot])obj.clear_api_key=true;
  return obj;
}

function bindAiSettingsEvents(pfx,onSaved){
  const wrap=$('#'+pfx+'_aiWrap');if(!wrap)return;
  const g=id=>$('#'+pfx+'_'+id);
  const clearFlags={text:false,vision:false};
  const llm=SYS.llm||{presets:{text:[],vision:[]}};
  const findPreset=(slot,id)=>((llm.presets||{})[slot]||[]).find(x=>x.id===id);
  const applyPreset=(slot,id)=>{
    const p=findPreset(slot,id);if(!p)return;
    const isT=slot==='text';
    if(g(isT?'tProv':'vProv'))g(isT?'tProv':'vProv').value=p.provider||'openai_compat';
    if(p.base_url!==undefined&&g(isT?'tUrl':'vUrl'))g(isT?'tUrl':'vUrl').value=p.base_url;
    if(p.model!==undefined&&g(isT?'tModel':'vModel'))g(isT?'tModel':'vModel').value=p.model;
    if(p.api_key_env&&g(isT?'tEnv':'vEnv'))g(isT?'tEnv':'vEnv').value=p.api_key_env;
    if(p.workspace_id!==undefined&&g(isT?'tWorkspace':'vWorkspace'))g(isT?'tWorkspace':'vWorkspace').value=p.workspace_id;
    if(p.region&&g(isT?'tRegion':'vRegion'))g(isT?'tRegion':'vRegion').value=p.region;
    if(!isT){
      if(g('vVidUrl'))g('vVidUrl').checked=!!p.supports_video_url;
      if(g('vFps')&&p.video_fps)g('vFps').value=String(p.video_fps);
    }
    wrap.querySelectorAll('.preset-chip[data-slot="'+slot+'"]').forEach(c=>c.classList.toggle('on',c.dataset.preset===id));
  };
  wrap.querySelectorAll('.preset-chip').forEach(b=>b.onclick=()=>{
    applyPreset(b.dataset.slot,b.dataset.preset);
    toast('已填入预设：'+b.textContent.trim().split(' ')[0]);
  });
  wrap.querySelectorAll('[data-combo]').forEach(b=>b.onclick=()=>{
    if(b.dataset.combo==='bailian_realtime_all'){
      applyPreset('text','bailian_qwen38_realtime');
      applyPreset('vision','bailian_qwen38_realtime');
      toast('已套用百炼 Realtime 双模（Qwen3.8-Omni-Flash-Realtime，填 Key 后即可测试）');
    }else if(b.dataset.combo==='bailian_all'){
      applyPreset('text','bailian_qwen4_35b');
      applyPreset('vision','bailian_qwen38_omni');
      toast('已套用百炼全套（同一把 Key 可点右侧同步）');
    }else if(b.dataset.combo==='ds_bailian'){
      applyPreset('text','deepseek');
      applyPreset('vision','bailian_qwen38_omni');
      toast('已套用 DeepSeek 文本 + 百炼 Qwen3.8-Omni 多模');
    }
  });
  wrap.querySelectorAll('[data-eye]').forEach(b=>b.onclick=()=>{
    const inp=$('#'+b.dataset.eye);if(!inp)return;
    const isPw=inp.type==='password';inp.type=isPw?'text':'password';b.textContent=isPw?'隐':'显';
  });
  if(g('syncKey'))g('syncKey').onclick=()=>{
    const tk=g('tKey')?g('tKey').value.trim():'';
    const vk=g('vKey')?g('vKey').value.trim():'';
    if(tk){
      if(g('vKey'))g('vKey').value=tk;
      clearFlags.vision=false;
      toast('已将左侧文本 Key 同步到右侧多模态');
    }else if(vk){
      if(g('tKey'))g('tKey').value=vk;
      clearFlags.text=false;
      toast('已将右侧多模态 Key 同步到左侧文本 LLM');
    }else{
      toast('先在任意一侧粘贴 API Key',true);
    }
  };
  [['text','tClear','tKeyHint','tKey'],['vision','vClear','vKeyHint','vKey']].forEach(([slot,cid,hid,kid])=>{
    const cb=g(cid);
    if(cb)cb.onclick=()=>{
      clearFlags[slot]=true;
      if(g(kid))g(kid).value='';
      if(g(hid))g(hid).textContent='已标记清除（点击「保存并立即生效」后从 config.json 移除）';
      toast('点击「保存并立即生效」完成清除');
    };
  });
  const showProbe=(slot,res)=>{
    const box=g(slot==='text'?'tProbe':'vProbe');if(!box)return;
    if(res.ok){
      box.className='probe-box ok';
      box.textContent='连接成功 · '+res.latency_ms+' ms · 模型 '+(res.model||'')+' · 回复：'+(res.reply||'OK');
    }else{
      box.className='probe-box bad';
      box.textContent=''+((res.hint||res.error)||'连接失败')+(res.error&&res.hint&&res.error!==res.hint?'（'+res.error+'）':'');
    }
  };
  const runProbe=async slot=>{
    const box=g(slot==='text'?'tProbe':'vProbe');
    if(box){box.className='probe-box';box.textContent='正在测试连通性…'}
    try{
      const r=await api('/api/llm/test',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({slot,override:collectAiDraft(pfx,slot,clearFlags)})});
      showProbe(slot,r);
      toast(r.ok?(slot==='text'?'文本 LLM':'多模态')+' 连接正常 ('+r.latency_ms+'ms)':'连接失败：'+(r.hint||r.error),!r.ok);
    }catch(e){showProbe(slot,{ok:false,hint:e.message,error:e.message});toast('测试失败：'+e.message,true)}
  };
  if(g('tTest'))g('tTest').onclick=()=>runProbe('text');
  if(g('vTest'))g('vTest').onclick=()=>runProbe('vision');
  if(g('testAll'))g('testAll').onclick=async()=>{
    const tb=g('tProbe'),vb=g('vProbe');
    if(tb){tb.className='probe-box';tb.textContent='正在测试文本 LLM…'}
    if(vb){vb.className='probe-box';vb.textContent='正在测试多模态…'}
    try{
      const r=await api('/api/llm/test',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({slot:'both',override:{text:collectAiDraft(pfx,'text',clearFlags),vision:collectAiDraft(pfx,'vision',clearFlags)}})});
      if(r.results){showProbe('text',r.results.text);showProbe('vision',r.results.vision)}
      toast(r.ok?'两端 API 全部连通':'至少一端测试失败，请看卡片提示',!r.ok);
    }catch(e){toast('测试失败：'+e.message,true)}
  };
  if(g('saveAi'))g('saveAi').onclick=async()=>{
    const routing={};
    ROUTING_TASKS.forEach(tk=>{const sel=g('rt_'+tk.id);if(sel)routing[tk.id]=sel.value});
    setBusy('保存模型 API');
    try{
      const r=await api('/api/settings/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({llm:{text:collectAiDraft(pfx,'text',clearFlags),vision:collectAiDraft(pfx,'vision',clearFlags),routing}})});
      clearFlags.text=false;clearFlags.vision=false;
      SYS.llm=r.llm;if(r.config_summary)SYS.config_summary=r.config_summary;
      updateApiBadges();
      toast('已保存并生效：'+(r.llm&&r.llm.tier_label||'完成'));
      if(onSaved)await onSaved(r);
    }catch(e){toast('保存失败：'+e.message,true)}finally{setBusy('')}
  };
}

function bindEnvSettingsEvents(pfx){
  const g=id=>$('#'+pfx+'_'+id);
  if(g('btnDetect'))g('btnDetect').onclick=async()=>{
    const r=await api('/api/settings/detect');
    if(r.cs2_exe&&g('cfgCs2'))g('cfgCs2').value=r.cs2_exe;
    if(r.hlae_exe&&g('cfgHlae'))g('cfgHlae').value=r.hlae_exe;
    if(r.steam_dir&&g('cfgSteam'))g('cfgSteam').value=r.steam_dir;
    if(r.recommended_workspace&&g('cfgWs')&&!g('cfgWs').value)g('cfgWs').value=r.recommended_workspace;
    if(g('envOut'))g('envOut').textContent=JSON.stringify(r,null,2);
    toast('已完成 R18 只读探测');
  };
  if(g('btnDoctor'))g('btnDoctor').onclick=async()=>{if(g('envOut'))g('envOut').textContent=JSON.stringify(await api('/api/settings/doctor'),null,2)};
  if(g('btnExp'))g('btnExp').onclick=async()=>{if(g('envOut'))g('envOut').textContent=JSON.stringify(await api('/api/settings/experience'),null,2)};
  if(g('btnSaveEnv'))g('btnSaveEnv').onclick=async()=>{
    const r=await api('/api/settings/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({workspace:g('cfgWs').value.trim(),cs2_exe:g('cfgCs2').value.trim(),hlae_exe:g('cfgHlae').value.trim(),steam_dir:g('cfgSteam').value.trim()})});
    if(g('envOut'))g('envOut').textContent=JSON.stringify(r,null,2);
    if(r.config_summary)SYS.config_summary=r.config_summary;
    toast('已保存本机路径配置');
  };
}

function renderSettingsModalBody(){
  const body=$('#settingsModalBody');if(!body)return;
  $('#mTabAi').classList.toggle('on',MODAL_TAB==='ai');
  $('#mTabEnv').classList.toggle('on',MODAL_TAB==='env');
  if(MODAL_TAB==='ai'){
    body.innerHTML=renderAiSettingsPanel('mdl');
    bindAiSettingsEvents('mdl',async()=>{renderSettingsModalBody();await render()});
  }else{
    body.innerHTML=renderEnvSettingsPanel('mdl');
    bindEnvSettingsEvents('mdl');
  }
}

function openSettingsModal(tab='ai'){
  MODAL_TAB=tab;
  const m=$('#settingsModal');if(!m)return;
  renderSettingsModalBody();
  m.classList.add('open');
}
function closeSettingsModal(){
  const m=$('#settingsModal');if(m)m.classList.remove('open');
}

function renderReviewSummaryBox(rev,label){
  if(!rev||!rev.review)return '';
  const r=rev.review,issues=r.issues||[],ovs=r.recommended_overrides||[];
  const mLbl=rev.mode==='llm_vision_video'?'视频直传审片':rev.mode==='llm_vision'?'多模态分镜审片':'本地像素 QC';
  return `<div class="review-box">
    <div class="row-between" style="margin-bottom:6px">
      <b>${esc(label||'审片结果')} · 评分 ${esc(r.overall_score??'-')}</b>
      <span class="pill ${rev.mode&&rev.mode.startsWith('llm_vision')?'ok':'accent'}">${esc(mLbl)}${rev.model?' · '+esc(rev.model):''}</span>
    </div>
    <div class="muted" style="color:var(--text-body)">${esc(r.summary||'')}</div>
    ${issues.length?`<div style="margin-top:8px">${issues.map(it=>`<div class="review-issue"><span class="pill ${it.severity==='high'?'bad':it.severity==='medium'?'warn':''}">${esc(it.severity)}</span> <code>${esc(it.seg_key||'-')}</code> ${esc(it.description)}</div>`).join('')}</div>`:''}
    ${rev.version?`<div class="muted" style="margin-top:6px;color:var(--ok)">${ico('check',13)} 已生成新版本 <b>${esc(rev.version.version_id)}</b>（已应用 ${(rev.applied_segments||[]).length} 处返修），可在下方「04 版本时间轴」回退或 Diff 对比。</div>`:ovs.length?`<div class="muted" style="margin-top:6px">检测到 ${ovs.length} 条可自动返修建议，点「审片并一键返修新版」即可写入新版本。</div>`:''}
  </div>`;
}

async function renderStudio(){
  const [prev,iters,rs]=await Promise.all([api('/api/preview/bundle'),api('/api/iterations'),api('/api/rounds/summary').catch(()=>null)]);
  if(rs&&rs.rounds)ROUNDS_SUMMARY=rs;
  PREVIEW=prev;ITERS=iters;
  if(ITERS.versions&&ITERS.versions.length){
    if(!DIFF_A||!ITERS.versions.some(v=>v.version_id===DIFF_A))DIFF_A=ITERS.versions[0].version_id;
    if(!DIFF_B||!ITERS.versions.some(v=>v.version_id===DIFF_B))DIFF_B=ITERS.versions[ITERS.versions.length-1].version_id;
  }
  const availDemos=SYS.available_demos||[];
  const llm=SYS.llm||{tier:0};
  const {sh,seg}=getActivePreviewSeg();
  const segSc=(seg&&seg.scores)||{};
  const activeVid=ITERS.active_version;
  const vers=ITERS.versions||[];
  const avgScore=vers.length?((vers.find(v=>v.version_id===activeVid)||vers[vers.length-1]).metrics||{}).avg_total_score:null;

  let h=`<div class="stage-inner">
    <section class="hero">
      <div class="hero-top">
        <div>
          <span class="eyebrow">CS2 导演剪辑台</span>
          <h2>把录像丢进来，选一段高光或挑一个完整回合，剩下的交给导演台。</h2>
          <p>支持直接筛选多杀高光，也可以切换到「完整回合全景跟拍」分页浏览每位玩家的击杀明细，锁定一人从开局跟拍到回合结束。界面背景、字号与配色随时按你的手感定制。</p>
        </div>
        <button type="button" class="sec" id="heroPersonalizeBtn">${ico('palette',14)} 定制背景与外观</button>
      </div>
      <div class="hero-meta">
        <span class="pill solid">${esc(OV.demo_name||'未导入 Demo')}</span>
        <span class="pill">${esc(OV.map_name||'-')} · ${esc(OV.tickrate||64)} tick</span>
        <span class="pill ${PREVIEW.occlusion_checked?'ok':'warn'}">${PREVIEW.occlusion_checked?'已启用 BVH 碰撞避障':'NoMesh 离线模式'}</span>
        <button type="button" class="pill ${llm.tier>=1?'ok':'accent'}" id="heroApiPill" style="cursor:pointer" title="点击打开模型 API 配置">${llm.tier>=1?'AI 已就绪 · '+esc((llm.text&&llm.text.ready?llm.text.model:'')+(llm.vision&&llm.vision.ready?(llm.text&&llm.text.ready?' + ':'')+llm.vision.model:'')):'未配模型 API · 点此 10 秒填写'}</button>
      </div>
      <div class="stepper-ribbon">
        <button type="button" class="step-pill ${OV.demo_name?'done':'hot'}" data-jump="#secImport"><span class="sn">${OV.demo_name?ico('check',12):'01'}</span><div><div class="st">导入录像</div><div class="ss">${esc(OV.demo_name||'完美 / 5E / B5 / FACEIT / 官匹')}</div></div></button>
        <button type="button" class="step-pill ${SHOTS.length?'done':'hot'}" data-jump="#secDirect"><span class="sn">02</span><div><div class="st">挑选高光 / 完整回合</div><div class="ss">${STEP2_MODE==='full_round'?'当前：完整回合跟拍':'已选 '+SEL_SHOTS.size+'/'+SHOTS.length+' 镜'}</div></div></button>
        <button type="button" class="step-pill ${PREVIEW.shots&&PREVIEW.shots.length?'done':''}" data-jump="#secPreview"><span class="sn">03</span><div><div class="st">雷达与成片预览</div><div class="ss">${(PREVIEW.clips||[]).length} 个成片 · 实时轨迹</div></div></button>
        <button type="button" class="step-pill ${vers.length?'done':''}" data-jump="#secIter"><span class="sn">04</span><div><div class="st">多轮迭代留档</div><div class="ss">${vers.length?('共 '+vers.length+' 个版本'):'随时打字微调'}</div></div></button>
      </div>
    </section>

    <div class="stats">
      <div class="stat"><div class="k">已分析镜头</div><div class="v">${SHOTS.length}</div><div class="s">当前已选 ${SEL_SHOTS.size} 镜</div></div>
      <div class="stat"><div class="k">已渲染成片</div><div class="v">${(PREVIEW.clips||[]).length}</div><div class="s">分镜拼图 ${(PREVIEW.proofs||[]).length} 张</div></div>
      <div class="stat"><div class="k">当前版本</div><div class="v">${esc(activeVid||'-')}</div><div class="s">共保存 ${vers.length} 个快照</div></div>
      <div class="stat"><div class="k">平均构图分</div><div class="v">${avgScore!=null?avgScore:'-'}</div><div class="s">来自 candidates.json 实算</div></div>
    </div>

    <!-- 01 一键导入 -->
    <section class="sec-block" id="secImport">
      <div class="sec-head"><span class="num">01</span><h3>导入本地 Demo</h3><span class="hint">支持完美 / 5E / B5 / FACEIT / 官匹五大平台自动识别或手动指定；支持拖拽上传或本机路径引用</span></div>
      <div class="panel">
        <div class="row" style="margin-bottom:10px;gap:8px;flex-wrap:wrap;align-items:center">
          <span class="mono" style="font-size:12px;color:var(--text-secondary)">Demo 来源平台</span>
          <select id="impDemoSource" style="width:auto;min-width:250px">
            <option value="auto" ${DEMO_SOURCE==='auto'?'selected':''}>自动识别（推荐 · 完美 / 5E / B5 / FACEIT / 官匹）</option>
            <option value="wanmei" ${DEMO_SOURCE==='wanmei'?'selected':''}>完美世界（Perfect World / PWA）</option>
            <option value="5e" ${DEMO_SOURCE==='5e'?'selected':''}>5E 对战平台（5EPlay）</option>
            <option value="b5" ${DEMO_SOURCE==='b5'?'selected':''}>B5 对战平台（B5CSGO）</option>
            <option value="faceit" ${DEMO_SOURCE==='faceit'?'selected':''}>FACEIT 国际平台（含加时与教练位过滤）</option>
            <option value="valve" ${DEMO_SOURCE==='valve'?'selected':''}>官匹（Valve Official MM）</option>
          </select>
          <button class="ghost" type="button" id="btnReanalyzeSource" title="按所选平台重新解析当前 Demo，清除热身/刀局/赛后战绩表与 world 断线击杀">按所选平台重解析当前 Demo</button>
        </div>
        <div class="dropzone" id="dropZone" role="button" tabindex="0">
          <div class="dropzone-main">
            <div class="dropzone-ico">${ico('upload',18)}</div>
            <div>
              <div class="dropzone-title">点这里选择本地 .dem 文件，或直接拖进来</div>
              <div class="dropzone-sub">上传后自动保存到 demos/ 并解析高光；单文件 ≤ 600 MB，超大录像建议用下方路径引用。</div>
            </div>
          </div>
          <button class="ink" type="button" id="btnPickDem">选择本地文件</button>
          <input type="file" id="demFileInput" accept=".dem" hidden>
        </div>
        <div class="import-bar">
          <input type="text" id="importPathIn" placeholder="或者粘贴本机路径，如 D:\\CS2Demos\\match_dust2.dem">
          <label class="toggle"><input type="checkbox" role="switch" id="impAutoAnalyze" checked><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">自动解析高光</span></label>
          <button class="sec" id="btnImportPath">按路径导入</button>
        </div>
        ${availDemos.length?`<div class="row" style="margin-top:10px"><span class="muted">发现 demos/ 目录已有：</span>${availDemos.map(d=>`<button class="chip-btn" data-avail="${esc(d.path)}">${esc(d.file)} (${d.size_mb} MB)</button>`).join('')}</div>`:''}
        ${LAST_IMPORT?`<div class="muted" style="margin-top:10px;padding:9px 11px;background:var(--accent-soft);border-left:2px solid var(--accent)">最近导入：<b>${esc(LAST_IMPORT.demo_name)}</b>（${LAST_IMPORT.size_mb} MB，${esc(LAST_IMPORT.imported_via)}，耗时 ${LAST_IMPORT.elapsed_sec}s）${LAST_IMPORT.demo_source_label?` · 平台 ${esc(LAST_IMPORT.demo_source_label)}`:''}${LAST_IMPORT.meta?` · 地图 ${esc(LAST_IMPORT.meta.map_name)} · ${LAST_IMPORT.meta.n_rounds} 回合 · ${LAST_IMPORT.meta.n_kills} 击杀`:''}${LAST_IMPORT.analyze_error?` · 解析异常：${esc(LAST_IMPORT.analyze_error)}`:''}</div>`:''}
      </div>
    </section>

    <!-- 02 一键运镜 -->
    <section class="sec-block" id="secDirect">
      <div class="sec-head"><span class="num">02</span><h3>一键直接运镜</h3><span class="hint">当前编排：${esc((llm.routing&&llm.routing.direct==='vision'?(llm.vision&&llm.vision.ready?llm.vision.model:'多模态离线'):(llm.routing&&llm.routing.direct==='off'?'仅本地规则':(llm.text&&llm.text.ready?llm.text.model:'本地规则兜底'))))} · <a href="javascript:void(0)" id="linkCfgModel" style="color:var(--accent-ink)">换模型</a></span></div>
      <div class="panel">
        <textarea id="directPrompt" placeholder="想怎么拍？比如：叙事感与故事主题更强，多静态变焦与一镜双物非重叠构图；或前几段克制慢推，尾杀慢动作终结。不填则直接按当前已选镜头编译。"></textarea>
        <div class="row" style="margin-top:8px">
          <button class="chip-btn" data-qprompt="叙事感与故事主题更强：多静态镜头与光学焦距变焦、少上下左右平移、零抖动，优先一镜穿透玩家与C4/枪械/道具/阵亡敌人双重要物体且严格不重叠">${ico('spark',14)} 叙事感 · 静镜变焦一镜双物</button>
          <button class="chip-btn" data-qprompt="希区柯克滑动变焦与库布里克一点透视对称走廊，严守 180° 轴线防跳轴">${ico('film',14)} 希区柯克变焦 · 大师影院</button>
          <button class="chip-btn" data-qprompt="动作片美学：迪金斯前景视差横移揭示，配合 Mad Max 中心视焦、急推冲击变焦与荷兰角收尾">动作片美学 · 视差/急推/荷兰角</button>
          <button class="chip-btn" data-qprompt="上帝视角 90度俯拍交代交叉火力与阵型几何编舞">上帝 90° 战术俯拍</button>
          <button class="chip-btn" data-qprompt="高燃快节奏拉枪，尾杀加 0.5x 慢动作终结">高燃 + 慢动作</button>
        </div>
        <div class="row-between" style="margin-top:14px;flex-wrap:wrap;gap:10px">
          <div class="row" style="flex-wrap:wrap">
            <button class="act lg" id="btnOneClickDirect">${DIRECT_WITH_RENDER?''+ico('play',13)+' 一键运镜并渲染 .mp4':''+ico('play',13)+' 一键直接运镜'}</button>
            <button class="sec lg" id="btnDirectRender">${ico('film',14)} 直接渲染 .mp4</button>
            <button class="ghost lg" id="btnOneClickPreview">${ico('target',14)} 一键预览</button>
          </div>
          <div class="row" style="gap:12px;flex-wrap:wrap">
            <label class="toggle"><input type="checkbox" role="switch" id="chkDirectWithRender" ${DIRECT_WITH_RENDER?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">一键运镜包含渲染 .mp4</span></label>
            <span class="muted">当前已选 <b>${SEL_SHOTS.size}</b> / ${SHOTS.length} 镜 · 离线断开 Valve 服务器</span>
          </div>
        </div>
        <div id="renderBannerSlot">${renderJobBannerHtml(RENDER_JOB)}</div>

        <div style="margin-top:16px;padding-top:14px;border-top:1px solid var(--line-subtle)">
          <div class="mode-switch-bar" id="modeSwitchBar">
            <button type="button" class="mode-card ${STEP2_MODE==='kills'?'on':''}" id="btnModeKills">
              <div class="mode-card-head">
                <span class="mode-card-title">${ico('bolt',15)} 击杀事件分镜头</span>
                <span class="pill">${SHOTS.length} 个高光候选</span>
              </div>
              <div class="mode-card-desc">从自动筛选的多杀与精彩击杀中勾选镜头，快速编排集锦或 30s 叙事大片。</div>
            </button>
            <button type="button" class="mode-card featured ${STEP2_MODE==='full_round'?'on':''}" id="btnModeFullRound">
              <div class="mode-card-head">
                <span class="mode-card-title">${ico('compass',15)} 完整回合全景跟拍（不限时）</span>
                <span class="mode-badge">完整回合 · 直至结束</span>
              </div>
              <div class="mode-card-desc">按回合分页查看每位玩家的击杀明细，选中一人从开局跟拍至回合结束，完整呈现动作与战术意图。</div>
            </button>
          </div>

          ${STEP2_MODE==='full_round' ? renderFullRoundPanelHtml() : `
          <div class="row-between">
            <span class="mono">选择要参与运镜的击杀高光镜头</span>
            <div class="row">
              <button class="ghost" id="btnSelAll">全选</button>
              <button class="ghost" id="btnSelMulti">仅多杀</button>
              <button class="ghost" id="btnSelInvert">反选</button>
              <button class="ghost" id="btnSelNone">清空</button>
            </div>
          </div>
          ${SHOTS.length?`<div class="shot-grid">${SHOTS.map(s=>{
            const sel=SEL_SHOTS.has(s.id);
            const nKills=(s.kills||[]).length;
            return `<div class="shot-card ${sel?'sel':''}" data-sid="${esc(s.id)}">
              <div class="shot-card-top">
                <div class="row" style="gap:7px"><span class="shot-check">${sel?ico('check',12):''}</span><span class="shot-id">${esc(s.id)}</span></div>
                <span class="pill ${nKills>=2?'accent':''}">R${esc(s.round_num)} · ${esc(s.score)}分</span>
              </div>
              <div class="shot-desc">${esc(s.event_desc||s.player_name||'高光片段')}</div>
              <div class="shot-meta"><span>${esc(s.player_name||'-')}</span><span>${esc(s.duration)}s</span><span>${esc(s.template||'-')}</span></div>
            </div>`;
          }).join('')}</div>`:`<div class="empty" style="margin-top:10px">当前 Demo 还没有规划高光镜头，先在上方导入并自动解析，或直接切换到右侧「完整回合全景跟拍」。</div>`}
          `}
        </div>

        <details class="adv">
          <summary>高级功能（预设、变体、慢动作、运动模糊、重规划）</summary>
          <div class="adv-body">
            <div class="grid4">
              <div class="field"><label>输出预设 Preset</label>
                <select id="advPreset">
                  <option value="preview" ${ADV_CFG.preset==='preview'?'selected':''}>preview · 720p30 快速</option>
                  <option value="master" ${ADV_CFG.preset==='master'?'selected':''}>master · 1080p60 成片</option>
                  <option value="cinema" ${ADV_CFG.preset==='cinema'?'selected':''}>cinema · 4K60 ProRes</option>
                </select>
              </div>
              <div class="field"><label>多机位变体 Variant</label>
                <select id="advVariant">
                  ${getVariantItems().map(v=>`<option value="${esc(v.id)}" ${ADV_CFG.variant===v.id?'selected':''}>${v._source==='user'?'[自定义] ':''}${esc(v.id)} · ${esc(v.short_note||v.label||v.id)}</option>`).join('')}
                </select>
              </div>
              <div class="field"><label>导演风格 Style</label>
                <select id="advStyle">
                  <option value="cinematic" ${ADV_CFG.director_style==='cinematic'?'selected':''}>cinematic · 电影感</option>
                  <option value="narrative_story" ${ADV_CFG.director_style==='narrative_story'?'selected':''}>narrative_story · 叙事故事（静镜变焦/一镜双物S级）</option>
                  <option value="auteur_cinema" ${ADV_CFG.director_style==='auteur_cinema'?'selected':''}>auteur_cinema · 大师影院（希区柯克/库布里克/迪金斯/180°轴线）</option>
                  <option value="action_fury" ${ADV_CFG.director_style==='action_fury'?'selected':''}>action_fury · 动作片美学（中心视焦/急推冲击/上帝俯拍/荷兰角）</option>
                  <option value="dynamic" ${ADV_CFG.director_style==='dynamic'?'selected':''}>dynamic · 高燃动感</option>
                  <option value="tactical_ob" ${ADV_CFG.director_style==='tactical_ob'?'selected':''}>tactical_ob · 战术全景</option>
                </select>
              </div>
              <div class="field"><label>击杀慢动作 Slowmo</label>
                <input type="text" id="advSlowmo" placeholder="如 0.5（留空关闭）" value="${esc(ADV_CFG.slowmo)}">
              </div>
            </div>
            <div class="grid4">
              <div class="field"><label>运动模糊倍率</label>
                <select id="advMb">
                  ${['0','2','4','8'].map(m=>`<option value="${m}" ${String(ADV_CFG.motion_blur)===m?'selected':''}>${m==='0'?'关闭 (0)':m+'x 采样'}</option>`).join('')}
                </select>
              </div>
              <div class="field"><label>最少击杀过滤</label>
                <input type="number" id="advMinKills" min="1" max="5" placeholder="留空不限" value="${esc(ADV_CFG.min_kills)}">
              </div>
              <div class="field"><label>最小时长 (秒)</label>
                <input type="number" id="advMinDur" min="0" max="120" step="5" placeholder="如 30" value="${esc(ADV_CFG.min_duration)}">
              </div>
              <div class="field"><label>聚焦选手名 (可选)</label>
                <input type="text" id="advPlayer" placeholder="留空全员" value="${esc(ADV_CFG.player)}">
              </div>
            </div>
            <div class="row-between" style="gap:14px;flex-wrap:wrap;margin-top:4px">
              <div class="row" style="gap:16px">
                <label class="toggle"><input type="checkbox" role="switch" id="advDepth" ${ADV_CFG.depth_stream?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">导出 Z 深度流 (DoF 后期)</span></label>
                <label class="toggle"><input type="checkbox" role="switch" id="advReplan" ${ADV_CFG.re_plan?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">编译前重新规划高光</span></label>
                <label class="toggle"><input type="checkbox" role="switch" id="advNativePov" ${ADV_CFG.allow_native_pov?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">允许隔离原生 POV</span></label>
              </div>
              <div class="row" style="gap:8px">
                <button type="button" class="sec" id="btnGoCreativePreset">${ico('spark',13)} 自定义创意导演预设</button>
                <button type="button" class="ghost" id="btnGoNewVariant">${ico('plus',13)} 新建多机位方案</button>
              </div>
            </div>
            <div class="variant-note-bar" id="advVariantNote">${renderVariantNoteHtml(ADV_CFG.variant)}</div>
          </div>
        </details>
      </div>
    </section>

    <!-- 03 一键预览 -->
    <section class="sec-block" id="secPreview">
      <div class="sec-head"><span class="num">03</span><h3>一键预览</h3><span class="hint">无需启动游戏，直接回放真实雷达机位轨迹、成片与拼图</span></div>
      <div class="panel">
        <div class="tabs-bar-row">
          <div class="tabs">
            <button class="tab-btn ${PREVIEW_TAB==='radar'?'on':''}" data-ptab="radar">轨迹回放 (${(PREVIEW.shots||[]).length})</button>
            <button class="tab-btn ${PREVIEW_TAB==='clips'?'on':''}" data-ptab="clips">成片播放 (${(PREVIEW.clips||[]).length})</button>
            <button class="tab-btn ${PREVIEW_TAB==='proofs'?'on':''}" data-ptab="proofs">分镜拼图 (${(PREVIEW.proofs||[]).length})</button>
            <button class="tab-btn ${PREVIEW_TAB==='cmd'?'on':''}" data-ptab="cmd">渲染命令</button>
          </div>
          <button type="button" class="folder-btn-top" data-openfolder="" title="打开成片输出目录：${esc(PREVIEW.out_dir||SYS.output_folder||'')}">${ico('folderOpen',14)}<span>打开成片文件夹</span></button>
        </div>
        ${renderPreviewBody(sh,seg,segSc)}
      </div>
    </section>

    <!-- 04 多轮自然语言优化 & 版本回退/对比 -->
    <section class="sec-block" id="secIter">
      <div class="sec-head"><span class="num">04</span><h3>多轮提示词优化 &amp; 版本回退</h3><span class="hint">每次提交都会调用 DSH API 分析（无 Key 则本地规则兜底）并留存独立快照</span></div>
      <div class="panel">
        <textarea id="iterPrompt" placeholder="对当前预览还不满意？直接说，比如：再拉近一点，把尾杀改成 0.5x 慢动作，或者向右偏 15°。（Ctrl+Enter 快速提交）"></textarea>
        <div class="row-between" style="margin-top:8px">
          <div class="row">
            <button class="chip-btn" data-iprompt="再拉近一点，突出主体特写">再拉近一点</button>
            <button class="chip-btn" data-iprompt="机位抬高一点，保留更多地形">抬高一点</button>
            <button class="chip-btn" data-iprompt="最后一杀加 0.5x 慢动作终结">尾杀慢动作</button>
            <button class="chip-btn" data-iprompt="向左偏 15°，避开墙侧死角">向左偏 15°</button>
            <button class="chip-btn" data-iprompt="重置恢复默认构图基线">重置基线</button>
          </div>
          <div class="row">
            <label class="toggle"><input type="checkbox" role="switch" id="iterAutoCompile" checked><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">自动重编译</span></label>
            <button class="act" id="btnIterRefine" ${ACTIVE_DIR_TASK&&ACTIVE_DIR_TASK.status==='running'?'disabled':''}>${ACTIVE_DIR_TASK&&ACTIVE_DIR_TASK.status==='running'?'正在分析并生成新版本…':'提交优化并生成新版本'}</button>
          </div>
        </div>
        <div id="iterLiveSlot">${renderIterLiveCardHtml()}</div>

        <div style="margin-top:18px;padding-top:14px;border-top:1px solid var(--line-subtle)">
          <div class="row-between" style="margin-bottom:6px">
            <span class="mono">版本时间轴（点击查看 · 当前激活 ${esc(activeVid||'无')}）</span>
            <span class="muted">共 ${vers.length} 个快照</span>
          </div>
          ${vers.length?`<div class="iter-timeline">${vers.map(v=>{
            const isAct=v.version_id===activeVid;
            const sc=(v.metrics||{}).avg_total_score;
            const d=v.score_delta;
            const dHtml=d!=null&&d!==0?`<span class="${d>0?'delta-pos':'delta-neg'}">${d>0?'+':''}${d}</span>`:'';
            const modeLbl=v.mode==='llm_text'?'文本 LLM':v.mode==='llm_vision_video'?'视频直传返修':v.mode==='llm_vision'?'多模态返修':v.mode==='offline_pixel_qc'?'像素 QC':v.mode==='baseline'?'基线':v.mode==='direct_compile'?'直接编译':'本地规则';
            return `<div class="iter-node ${isAct?'active':''}" data-vid="${esc(v.version_id)}">
              <div class="iter-top"><span class="iter-vid">${esc(v.version_id)}${isAct?' · 当前':''}</span><span class="pill ${(v.mode==='llm_text'||(v.mode||'').startsWith('llm_vision'))?'ok':''}">${esc(modeLbl)}</span></div>
              <div class="iter-prompt">${esc(v.prompt||v.label)}</div>
              <div class="iter-foot"><span>${sc!=null?sc+'分':'无分数'} ${dHtml}</span><span>${esc((v.created_at||'').slice(11,19))}</span></div>
              ${!isAct?`<button class="ghost" style="margin-top:4px;padding:4px 8px;font-size:12px" data-rollback="${esc(v.version_id)}">回退到此版本</button>`:''}
            </div>`;
          }).join('')}</div>`:'<div class="empty">还没有版本记录。点「一键直接运镜」或提交一轮优化后会自动创建。</div>'}
        </div>

        ${vers.length>=2?`<div style="margin-top:16px;padding-top:14px;border-top:1px solid var(--line-subtle)">
          <div class="row-between" style="margin-bottom:8px">
            <span class="mono">双版本对比 Diff</span>
            <div class="row">
              <select id="diffSelA" style="width:180px">${vers.map(v=>`<option value="${esc(v.version_id)}" ${v.version_id===DIFF_A?'selected':''}>A: ${esc(v.version_id)} · ${esc(v.label)}</option>`).join('')}</select>
              <span class="muted">→</span>
              <select id="diffSelB" style="width:180px">${vers.map(v=>`<option value="${esc(v.version_id)}" ${v.version_id===DIFF_B?'selected':''}>B: ${esc(v.version_id)} · ${esc(v.label)}</option>`).join('')}</select>
              <button class="sec" id="btnRunDiff">对比差异</button>
            </div>
          </div>
          <div id="diffOut">${DIFF_DATA?renderDiffHtml(DIFF_DATA):'<div class="muted">选择任意两个版本点击「对比差异」，即可查看参数、机位和分数变化。</div>'}</div>
        </div>`:''}
      </div>
    </section>
  </div>`;
  return h;
}

function renderPreviewBody(sh,seg,segSc){
  if(PREVIEW_TAB==='radar'){
    if(!(PREVIEW.shots||[]).length){
      return '<div class="empty">当前 Demo 还没有编译后的运镜数据。先在上方「02 一键直接运镜」点一次生成。</div>';
    }
    const segs=(sh&&sh.segments)||[];
    return `<div class="row" style="margin-bottom:10px;justify-content:space-between">
      <div class="row">
        <select id="prvShotSel" style="width:240px">${PREVIEW.shots.map((s,i)=>`<option value="${i}" ${i===PRV_SHOT?'selected':''}>${esc(s.shot_id)} · R${esc(s.round??'-')} · ${esc(s.desc||s.player)}</option>`).join('')}</select>
        <div class="seg-pills">${segs.map((g,i)=>`<button class="sec ${i===PRV_SEG?'on':''}" data-pseg="${i}">#${i+1} ${esc(g.role||g.template)}</button>`).join('')}</div>
      </div>
      <span class="pill ${seg&&seg.has_campath_xml?'ok':'warn'}">${seg&&seg.has_campath_xml?'真实 campath XML 关键帧':'candidates 采样轨迹'}</span>
    </div>
    <div class="player-wrap">
      <div>
        <div class="radar-canvas-box">
          <canvas id="radarCanvas"></canvas>
          <div class="radar-legend">
            <span><i style="background:#d4a04a"></i>相机 &amp; FOV 锥</span>
            <span><i style="background:#63b98c"></i>主角</span>
            <span><i style="background:#d96f5f"></i>对手</span>
          </div>
        </div>
        <div class="scrubber-bar">
          <button class="ink" id="btnPlayRadar" style="padding:6px 12px;font-size:12px">播放轨迹</button>
          <input type="range" id="radarScrub" min="0" max="1000" value="${Math.round(PLAY.t*1000)}">
          <select id="radarSpeed" style="width:74px;padding:4px 6px;font-size:12px">
            ${[0.5,1,2].map(sp=>`<option value="${sp}" ${PLAY.speed===sp?'selected':''}>${sp}x</option>`).join('')}
          </select>
        </div>
      </div>
      <div class="telemetry">
        <div class="row-between"><span class="mono">实时机位遥测</span><span class="pill accent">${esc(seg?seg.template:'-')}</span></div>
        <div class="tel-grid">
          <div class="tel-cell"><div class="k">TICK</div><div class="v" id="telTick">-</div></div>
          <div class="tel-cell"><div class="k">进度</div><div class="v" id="telTime">0%</div></div>
          <div class="tel-cell"><div class="k">FOV</div><div class="v" id="telFov">-</div></div>
          <div class="tel-cell"><div class="k">YAW</div><div class="v" id="telYaw">-</div></div>
          <div class="tel-cell"><div class="k">PITCH</div><div class="v" id="telPitch">-</div></div>
          <div class="tel-cell"><div class="k">HEIGHT</div><div class="v" id="telZ">-</div></div>
        </div>
        <div style="margin-top:12px;padding-top:10px;border-top:1px dashed var(--line-subtle)">
          <div class="kv"><span>综合评分</span><b>${esc(segSc.total_score??'-')}</b></div>
          <div class="kv"><span>主体可见 / 净空</span><span>${esc(segSc.visible_ratio??'-')} / ${esc(segSc.clearance_ratio??'-')}</span></div>
          <div class="kv"><span>构图 / 双人 / 流畅</span><span>${esc(segSc.framing_score??'-')} / ${esc(segSc.dual_subject_score??'-')} / ${esc(segSc.smoothness_score??'-')}</span></div>
          <div class="kv"><span>微调覆盖</span><span>${seg&&Object.keys(seg.override||{}).length?`yaw ${seg.override.yaw_delta??0}° · h ${seg.override.height_delta??0}u · fov ${seg.override.fov_delta??0}°`:'未覆盖'}</span></div>
        </div>
      </div>
    </div>`;
  }
  if(PREVIEW_TAB==='clips'){
    const clips=PREVIEW.clips||[];
    const outDir=PREVIEW.out_dir||SYS.output_folder||'';
    if(!clips.length){
      return `<div class="empty">这个 Demo 还没有已渲染的 .mp4 成片。<br>点击下方按钮弹出渲染须知并一键启动离线 HLAE 渲染，完成后将自动在此播放。<div class="row" style="justify-content:center;gap:10px;margin-top:12px"><button class="btn-render" id="btnEmptyDirectRender">${ico('film',14)} 直接渲染 .mp4 成片</button><button type="button" class="sec" data-openfolder="">${ico('folderOpen',14)} 打开成片输出目录</button></div>${outDir?`<div class="muted" style="margin-top:8px">输出地址：<code>${esc(outDir)}</code></div>`:''}</div>`;
    }
    PRV_CLIP=Math.min(PRV_CLIP,clips.length-1);
    const cur=clips[PRV_CLIP];
    return `<div class="player-wrap">
      <div>
        <video controls preload="metadata" src="${esc(cur.media_url)}"></video>
        <div class="row-between" style="margin-top:8px"><b style="font-size:13px">${esc(cur.name)}</b><span class="pill">${esc(cur.preset)} · ${cur.size_mb} MB</span></div>
        <div class="folder-bar">
          <div class="folder-bar-meta">
            <span class="folder-bar-ico" aria-hidden="true">${ico('folderOpen',16)}</span>
            <div class="folder-bar-text">
              <div class="folder-bar-title">当前渲染视频所在地址</div>
              <div class="folder-bar-path" title="${esc(outDir)} / ${esc(cur.rel_path)}">${esc(cur.rel_path)}</div>
            </div>
          </div>
          <div class="folder-bar-actions">
            <button type="button" class="act" data-openfolder="${esc(cur.rel_path)}">${ico('locate',13)} 打开并定位此视频</button>
            <button type="button" class="sec" data-openfolder="">${ico('folderOpen',13)} 打开成片目录</button>
            ${outDir?`<button type="button" class="ghost" data-copy="${esc(outDir)}">${ico('copy',13)} 复制目录</button>`:''}
          </div>
        </div>
        <div class="row" style="margin-top:10px">
          <button class="sec" id="btnPrvClipReview" data-clip="${esc(cur.rel_path)}" data-shot="${esc(cur.shot_id||'')}">${ico('eye',14)} 多模态 AI 审片</button>
          <button class="act" id="btnPrvClipRepair" data-clip="${esc(cur.rel_path)}" data-shot="${esc(cur.shot_id||'')}">${ico('eye',14)} 审片并一键返修新版</button>
          <button class="ghost" id="btnPrvOpenCfg">${ico('settings',14)} 切换多模态模型</button>
        </div>
        <div id="prvClipReviewOut">${renderReviewSummaryBox(LAST_CLIP_REVIEW,'成片审片')}</div>
      </div>
      <div class="clip-list">
        ${clips.map((c,i)=>`<div class="clip-item ${i===PRV_CLIP?'on':''}" data-cidx="${i}">
          <div class="row-between"><span style="font-size:12px;font-weight:600">${esc(c.shot_id||c.preset)}</span><div class="row" style="gap:5px"><span class="pill">${esc(c.preset)} · ${c.size_mb}MB</span><button type="button" class="ghost" style="padding:2px 6px;min-height:22px" data-openfolder="${esc(c.rel_path)}" title="在资源管理器中定位此视频">${ico('folderOpen',12)}</button></div></div>
          <div class="muted" style="word-break:break-all;margin-top:2px">${esc(c.name)}</div>
        </div>`).join('')}
      </div>
    </div>`;
  }
  if(PREVIEW_TAB==='proofs'){
    const proofs=PREVIEW.proofs||[];
    if(!proofs.length)return '<div class="empty">暂无 cuts_proof_sheet / contact_sheet 拼图。</div>';
    return `<div id="prvProofReviewOut" style="margin-bottom:12px">${renderReviewSummaryBox(LAST_PROOF_REVIEW,'拼图审片')}</div>
      <div class="grid2">${proofs.slice(0,6).map(im=>`<div><div class="row-between" style="margin-bottom:5px"><span class="muted">${esc(im.rel_path)} (${im.size_kb} KB)</span><div class="row" style="gap:5px"><button class="ghost" data-proofrev="${esc(im.rel_path)}">${ico('eye',14)} 审片</button><button class="sec" data-proofrep="${esc(im.rel_path)}">返修新版</button></div></div><img class="sheet" src="${esc(im.media_url)}"></div>`).join('')}</div>`;
  }
  return `<div>
    <div class="row-between" style="margin-bottom:10px;flex-wrap:wrap;gap:8px">
      <p class="muted" style="margin:0">推荐直接点击右侧按钮在 WebUI 弹窗确认须知后一键渲染；也可复制以下离线隔离命令到终端手动执行：</p>
      <button class="btn-render" id="btnCmdDirectRender">${ico('film',14)} 弹窗确认并直接渲染 .mp4</button>
    </div>
    <div class="kv"><span>干跑预检（不启动游戏）</span><button class="ghost" data-copy="${esc(PREVIEW.render_dry_run_cmd||'')}">复制</button></div>
    <pre class="json">${esc(PREVIEW.render_dry_run_cmd||'')}</pre>
    <div class="kv" style="margin-top:12px"><span>正式渲染 + 后处理拼接</span><button class="ghost" data-copy="${esc(PREVIEW.render_cmd||'')}">复制</button></div>
    <pre class="json">${esc(PREVIEW.render_cmd||'')}</pre>
  </div>`;
}

function renderDiffHtml(d){
  if(!d||!d.ok)return '<div class="muted">暂无差异数据</div>';
  const md=d.metric_deltas||{};
  const mRows=Object.entries(md).map(([k,v])=>`<tr><td><code>${esc(k)}</code></td><td>${esc(v.before)}</td><td>${esc(v.after)}</td><td class="${v.delta>0?'delta-pos':v.delta<0?'delta-neg':''}">${v.delta>0?'+':''}${esc(v.delta)}</td></tr>`).join('');
  const sRows=(d.segment_changes||[]).map(c=>`<tr><td><code>${esc(c.seg_key)}</code></td><td><span class="pill ${c.status==='added'?'ok':c.status==='removed'?'bad':'accent'}">${esc(c.status)}</span></td><td>${c.before?esc(JSON.stringify(c.before)):'-'}</td><td>${c.after?esc(JSON.stringify(c.after)):'-'}</td></tr>`).join('');
  const pRows=(d.param_changes||[]).map(c=>`<tr><td><code>${esc(c.param)}</code></td><td>${esc(c.before)}</td><td>${esc(c.after)}</td></tr>`).join('');
  return `<div class="muted" style="margin-bottom:8px"><b>${esc(d.version_a)}</b>（${esc(d.prompt_a||'')}） → <b>${esc(d.version_b)}</b>（${esc(d.prompt_b||'')}）</div>
    ${mRows?`<table><thead><tr><th>指标</th><th class="num">${esc(d.version_a)}</th><th class="num">${esc(d.version_b)}</th><th class="num">变化</th></tr></thead><tbody>${mRows}</tbody></table>`:''}
    ${pRows?`<table style="margin-top:10px"><thead><tr><th>参数</th><th>${esc(d.version_a)}</th><th>${esc(d.version_b)}</th></tr></thead><tbody>${pRows}</tbody></table>`:''}
    ${sRows?`<table style="margin-top:10px"><thead><tr><th>分段</th><th>变更</th><th>之前</th><th>之后</th></tr></thead><tbody>${sRows}</tbody></table>`:'<div class="muted" style="margin-top:8px">两个版本的分段覆盖完全一致。</div>'}`;
}

// ===== Main Router (preserves all 10 existing tabs + new studio landing) =====
async function render(){
  stopPlayback();
  const titles={
    studio:'一键出片台',overview:'总览仪表盘',director:'导演构图台',creative_presets:'创意导演预设工坊',
    recipes:'声明式运镜配方工坊',ai_studio:'AI 导演 & 视觉审片台',prefs:'本地偏好权重微调器',highlights:'高光镜头列表',
    camera:'机位方案与变体',media:'成片预览与拼图',settings:'模型 API 与设置',tools:'本地工具集',feedback:'问题反馈与支持'
  };
  $('#pageTitle').textContent=titles[VIEW]||VIEW;
  document.querySelectorAll('#mainNav button').forEach(b=>b.classList.toggle('on',b.dataset.view===VIEW));

  let h='';
  if(VIEW==='studio'){
    h=await renderStudio();
  }
  else if(VIEW==='overview'){
    const dash=await api('/api/presets/dashboard');
    const persp=dash.perspectives||{},rhythm=dash.rhythm||{},presets=dash.creative_presets||[];
    const counts=persp.counts||{};
    h=`<div class="stage-inner">
      <div class="stats">
        <div class="stat"><div class="k">地图</div><div class="v">${esc(OV.map_name||'-')}</div><div class="s">Demo: ${esc(OV.demo_name||'-')}</div></div>
        <div class="stat"><div class="k">回合 / 击杀</div><div class="v">${esc(OV.rounds||0)} / ${esc(OV.kills||0)}</div><div class="s">${esc(OV.tickrate||64)} tick</div></div>
        <div class="stat"><div class="k">高光镜头</div><div class="v">${esc(OV.shots||0)}</div><div class="s">变体 ${esc(OV.variant||'classic')}</div></div>
        <div class="stat"><div class="k">已渲染成片</div><div class="v">${esc(OV.rendered_clips||0)}</div><div class="s">AI 分级 Tier ${esc((SYS.llm||{}).tier||0)}</div></div>
      </div>
      <div class="grid2">
        <div class="panel"><h3>6 大视角覆盖</h3>
          ${Object.keys(counts).length?Object.entries(counts).map(([k,v])=>{
            const dur=(persp.durations_sec||{})[k]||0;
            return `<div style="margin-bottom:9px"><div class="kv"><span>${esc((persp.labels_cn||{})[k]||k)} (<code>${esc(k)}</code>)</span><span>${v} 镜 · ${dur}s</span></div><div class="bar-wrap"><div class="bar-fill" style="width:${Math.min(100,v*12)}%"></div></div></div>`;
          }).join(''):'<div class="muted">尚未规划多机位分镜。</div>'}
        </div>
        <div class="panel"><h3>动静节奏分布</h3>
          ${['STATIC','SLOW_DRIFT','DYNAMIC'].map(st=>{
            const pct=(rhythm.pct_by_dur||{})[st]||0;
            return `<div style="margin-bottom:10px"><div class="kv"><span>${st}</span><span>${pct}%</span></div><div class="bar-wrap"><div class="bar-fill" style="width:${Math.min(100,pct)}%"></div></div></div>`;
          }).join('')}
          <div class="muted">参考基线：远景 &lt;10%、特写 &gt;70%、动静切换率 ≥0.55。</div>
        </div>
      </div>
      <div class="panel">
        <div class="row-between" style="margin-bottom:12px">
          <h3 style="margin:0">创意导演预设（内置 + 自定义）</h3>
          <button type="button" class="act" id="btnOvNewCreative">${ico('plus',13)} 创建自定义创意导演预设</button>
        </div>
        <div class="grid2">
        ${presets.map(p=>`<div class="card"><div class="row-between"><b>${esc(p.name)}</b><div class="row" style="gap:5px">${p._source==='user'?'<span class="pill warn">自定义</span>':''}<span class="pill accent">${esc(p.id)}</span></div></div><div class="muted" style="margin:6px 0">${esc(p.description)}</div><div class="row-between" style="margin-top:8px"><div class="row"><span class="pill">≥${esc(p.min_kills)}杀</span>${p.min_duration_sec?`<span class="pill ok">≥${esc(p.min_duration_sec)}s</span>`:''}${p.allow_native_pov?'<span class="pill warn">隔离原生POV</span>':'<span class="pill">零第一人称</span>'}</div><button type="button" class="ghost" data-applycp="${esc(p.id)}">应用到出片台</button></div></div>`).join('')}
      </div></div>
    </div>`;
  }
  else if(VIEW==='creative_presets'){
    const cat=await api('/api/creative-presets');
    VARIANTS_CAT=cat.variants||VARIANTS_CAT;
    CREATIVE_CAT=cat.creative_presets||[];
    const llm=SYS.llm||{text:{},vision:{}};
    const vReady=Boolean(llm.vision&&llm.vision.ready);
    const tReady=Boolean(llm.text&&llm.text.ready);
    const perspDefs=[
      ['panoramic','全景视角（交代地形与阵型）'],
      ['static','静态三脚架 / 静镜光学变焦'],
      ['over_shoulder','越肩视角（贴身枪口压迫感）'],
      ['enemy_death','敌人死亡反打视角'],
      ['first_person','隔离原生第一视角（独立 Pass）'],
      ['dynamic_motion','动态推进 / 弧线滑轨运镜']
    ];
    const reqSet=new Set(CP_DRAFT.required_perspectives||[]);
    const jsonPreview=CP_AI_RES&&CP_AI_RES.preset ? JSON.stringify(CP_AI_RES.preset,null,2) : JSON.stringify(CP_DRAFT,null,2);
    const corrs=(CP_AI_RES&&CP_AI_RES.corrections)||[];
    h=`<div class="stage-inner">
      <div class="panel">
        <div class="row-between" style="margin-bottom:12px">
          <div>
            <h3 style="margin:0">自定义创意导演预设工坊（结构化镜头问答 + 视频模板扒谱 + AI 纠错编排）</h3>
            <div class="muted" style="margin-top:4px">无需对着空框瞎写：逐题填清镜头标准，或导入参考视频模板，系统生成标准 JSON 并交由 AI 校验冲突、修正参数后直接可用。</div>
          </div>
          <button type="button" class="ghost" id="btnCpOpenApi">${ico('settings',13)} 配置双模型 API</button>
        </div>
        <div class="ai-role-bar">
          <div class="ai-role-box vision">
            <div class="ai-role-title"><span>Stage 1 · 多模态视觉模型（看片扒谱）</span><span class="pill ${vReady?'ok':'warn'}">${vReady?esc(llm.vision.model):'本地光流兜底'}</span></div>
            <div class="qa-hint">职责：观看导入的参考视频（本地文件抽 3×3 联系表 + 光流，或公网直链直接传 video_url），提取动静比、平均单镜时长、特写/远景比例、视角组合与画面情绪，自动填入下方表单。</div>
          </div>
          <div class="ai-role-box">
            <div class="ai-role-title"><span>Stage 2 · 文本大语言模型（编排与纠错）</span><span class="pill ${tReady?'ok':'warn'}">${tReady?esc(llm.text.model):'确定性校对兜底'}</span></div>
            <div class="qa-hint">职责：合并你的结构化问答 + Stage 1 视觉扒谱摘要，自动检查字段冲突（如特写+远景占比超界、需第一视角却未开隔离 Pass、风格词冲突），逐条输出纠错日志并生成标准 JSON。</div>
          </div>
        </div>

        <div class="qa-card" style="margin-bottom:14px">
          <div class="qa-q"><span>可选：导入参考视频模板（让多模态模型先看片填表）</span><span class="qnum">VIDEO IMPORT</span></div>
          <div class="row" style="gap:8px;flex-wrap:wrap">
            <input type="text" id="cpVideoPath" placeholder="粘贴本机参考视频路径 (.mp4/.mov/.mkv) 或公网 .mp4 直链 URL" value="${esc(CP_DRAFT.source_video||'')}" style="flex:1;min-width:260px">
            <select id="cpVideoFps" style="width:94px">${[1,2,4,6].map(f=>`<option value="${f}" ${f===2?'selected':''}>${f} fps</option>`).join('')}</select>
            <button type="button" class="sec" id="btnCpPickVideo">${ico('upload',13)} 上传本地视频</button>
            <input type="file" id="cpVideoFile" accept=".mp4,.mov,.mkv,.webm,.avi" hidden>
            <button type="button" class="act" id="btnCpFromVideo">${ico('eye',13)} 多模态扒谱 + AI 填表</button>
          </div>
          <div class="qa-hint" id="cpVideoMsg">支持 ≤120MB 本地视频一键上传，或直接填超大本地路径 / OSS 视频直链；无多模态 Key 时自动走本地光流切点提取，不报错不阻塞。</div>
        </div>

        <div class="qa-grid">
          <div class="qa-card">
            <div class="qa-q"><span>预设名称、ID 与导演主题定位</span><span class="qnum">Q1</span></div>
            <div class="grid2">
              <div class="field"><label>预设中文名称</label><input type="text" id="cpName" placeholder="如：慢镜电影叙事 · 狙击仪式" value="${esc(CP_DRAFT.name)}"></div>
              <div class="field"><label>唯一英文 ID（可留空自动生成）</label><input type="text" id="cpId" placeholder="如：sniper_cinema" value="${esc(CP_DRAFT.id)}"></div>
            </div>
            <div class="field"><label>核心导演主题</label>
              <select id="cpTheme">
                ${['电影叙事凝视','高燃多杀集锦','狙击仪式感','残局心理悬疑','战术上帝纵览','自定义主题'].map(th=>`<option value="${th}" ${CP_DRAFT.theme===th?'selected':''}>${th}</option>`).join('')}
              </select>
            </div>
          </div>

          <div class="qa-card">
            <div class="qa-q"><span>筛选门槛与基底方案</span><span class="qnum">Q2</span></div>
            <div class="grid2">
              <div class="field"><label>最少击杀数 (1–5)</label><input type="number" id="cpMinKills" min="1" max="5" step="1" value="${esc(CP_DRAFT.min_kills)}"></div>
              <div class="field"><label>成片目标最小时长 (秒)</label><input type="number" id="cpMinDur" min="0" max="180" step="5" value="${esc(CP_DRAFT.min_duration_sec)}"></div>
            </div>
            <div class="grid2">
              <div class="field"><label>基础导演风格</label>
                <select id="cpStyle">
                  <option value="narrative_story" ${CP_DRAFT.director_style==='narrative_story'?'selected':''}>narrative_story · 叙事静镜变焦</option>
                  <option value="auteur_cinema" ${CP_DRAFT.director_style==='auteur_cinema'?'selected':''}>auteur_cinema · 大师影院（希区柯克/库布里克/迪金斯）</option>
                  <option value="action_fury" ${CP_DRAFT.director_style==='action_fury'?'selected':''}>action_fury · 动作片美学（中心视焦/急推/荷兰角）</option>
                  <option value="cinematic" ${CP_DRAFT.director_style==='cinematic'?'selected':''}>cinematic · 电影感均衡</option>
                  <option value="dynamic" ${CP_DRAFT.director_style==='dynamic'?'selected':''}>dynamic · 高燃动感</option>
                  <option value="tactical_ob" ${CP_DRAFT.director_style==='tactical_ob'?'selected':''}>tactical_ob · 战术全景</option>
                </select>
              </div>
              <div class="field"><label>基底多机位变体</label>
                <select id="cpVariant">
                  ${getVariantItems().map(v=>`<option value="${esc(v.id)}" ${CP_DRAFT.variant===v.id?'selected':''}>${esc(v.id)} · ${esc((v.short_note||v.label||'').slice(0,22))}</option>`).join('')}
                </select>
              </div>
            </div>
          </div>

          <div class="qa-card">
            <div class="qa-q"><span>景别比例控制（特写 vs 远景）</span><span class="qnum">Q3</span></div>
            <div class="grid2">
              <div class="field"><label>特写主体目标占比 (0.10–0.90)</label><input type="number" id="cpCloseup" min="0.1" max="0.9" step="0.05" value="${esc(CP_DRAFT.min_closeup_ratio)}"></div>
              <div class="field"><label>纯远景上限占比 (0.05–0.60)</label><input type="number" id="cpFarMax" min="0.05" max="0.6" step="0.02" value="${esc(CP_DRAFT.max_far_panoramic_ratio)}"></div>
            </div>
            <div class="grid2">
              <div class="field"><label>击杀慢动作建议倍率（留空关闭）</label><input type="text" id="cpSlowmo" placeholder="如 0.5 或 0.35" value="${esc(CP_DRAFT.slowmo_hint||'')}"></div>
              <div class="field"><label>成片一句话简介（选填）</label><input type="text" id="cpDesc" placeholder="留空由 AI 按问题自动润色" value="${esc(CP_DRAFT.description||'')}"></div>
            </div>
          </div>

          <div class="qa-card">
            <div class="qa-q"><span>必须包含的视角家族</span><span class="qnum">Q4</span></div>
            <div class="grid2" style="gap:8px">
              ${perspDefs.map(([k,lbl])=>`<label class="toggle"><input type="checkbox" role="switch" class="cp-persp" data-pk="${k}" ${reqSet.has(k)?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">${lbl}</span></label>`).join('')}
            </div>
          </div>

          <div class="qa-card">
            <div class="qa-q"><span>进阶构图与安全规则</span><span class="qnum">Q5</span></div>
            <div class="row" style="gap:14px;flex-wrap:wrap">
              <label class="toggle"><input type="checkbox" role="switch" id="cpDualFL" ${CP_DRAFT.require_dual_on_first_and_last_kill?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">首末杀强制双人照面</span></label>
              <label class="toggle"><input type="checkbox" role="switch" id="cpStaticPure" ${CP_DRAFT.include_static_pure?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">包含零位移纯静镜</span></label>
              <label class="toggle"><input type="checkbox" role="switch" id="cpVictimPure" ${CP_DRAFT.include_victim_pure?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">包含敌人倒地纯特写</span></label>
              <label class="toggle"><input type="checkbox" role="switch" id="cpAllowPov" ${CP_DRAFT.allow_native_pov?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">允许隔离原生 POV Pass</span></label>
            </div>
            <div class="qa-hint">勾选第一视角时会自动走独立隔离 Pass，严格规避 AWP 开镜错位。</div>
          </div>

          <div class="qa-card">
            <div class="qa-q"><span>节奏关键词与避坑禁忌</span><span class="qnum">Q6</span></div>
            <div class="field"><label>期望的运镜节奏 / 镜头情绪关键词（逗号分隔）</label><input type="text" id="cpKeywords" placeholder="如：零抖动, 光学变焦, 长焦压缩, 尾杀慢动作" value="${esc(CP_DRAFT.rhythm_keywords)}"></div>
            <div class="field"><label>绝对不要出现的画面 / 避坑禁忌（逗号分隔）</label><input type="text" id="cpAvoid" placeholder="如：禁止快速甩镜, 避开烟雾遮挡, 减少远景航拍" value="${esc(CP_DRAFT.avoid_rules)}"></div>
          </div>
        </div>

        <div class="row-between" style="margin-top:14px;flex-wrap:wrap;gap:10px">
          <div class="row" style="gap:8px;flex-wrap:wrap">
            <button type="button" class="act lg" id="btnCpAiRefine">${ico('spark',14)} ① 生成标准 JSON 并交由 AI 编排纠错</button>
            <button type="button" class="sec lg" id="btnCpSave">${ico('save',14)} ② 保存预设到本地</button>
            <button type="button" class="ghost" id="btnCpSaveApply">保存并立即应用到一键出片台</button>
          </div>
          <span class="muted">保存路径：<code>&lt;workspace&gt;/creative_presets/&lt;id&gt;.json</code></span>
        </div>

        <div class="grid2" style="margin-top:14px">
          <div>
            <h3 style="margin-bottom:6px">标准预设 JSON（可手动微调）</h3>
            <textarea id="cpJsonEditor" class="code-ed" style="min-height:260px">${esc(jsonPreview)}</textarea>
          </div>
          <div>
            <h3 style="margin-bottom:6px">AI 编排总结 &amp; 纠错记录</h3>
            <div class="card" style="min-height:260px">
              ${CP_AI_RES ? `
                <div class="row" style="margin-bottom:8px">
                  <span class="pill ok">${esc(CP_AI_RES.mode==='llm_text'?'文本 LLM 已编排':'本地确定性校对')}</span>
                  ${CP_AI_RES.vision_analysis?`<span class="pill accent">视觉扒谱：${esc(CP_AI_RES.vision_analysis.mode||'已完成')}</span>`:''}
                </div>
                <div style="font-size:var(--fs-sm);color:var(--ink);margin-bottom:8px">${esc(CP_AI_RES.ai_summary||'已完成标准 JSON 生成与校验。')}</div>
                ${corrs.length ? `<div class="corr-list">${corrs.map(c=>`<div class="corr-item">${esc(c)}</div>`).join('')}</div>` : '<div class="muted">未检测到参数冲突，所有字段均符合安全与构图约束。</div>'}
                ${CP_AI_RES.vision_analysis&&CP_AI_RES.vision_analysis.visual_summary ? `<div class="variant-note-bar" style="margin-top:10px"><b>Stage 1 视觉扒谱摘要：</b>${esc(CP_AI_RES.vision_analysis.visual_summary)}</div>` : ''}
              ` : '<div class="muted">填写上方 Q1–Q6 问题（或先导入参考视频模板），点击「① 生成标准 JSON 并交由 AI 编排纠错」，系统会自动生成标准 JSON 并列出所有纠错与优化建议。</div>'}
            </div>
          </div>
        </div>
      </div>

      <div class="panel">
        <h3>已保存的创意导演预设库（共 ${CREATIVE_CAT.length} 套）</h3>
        <div class="grid2">
          ${CREATIVE_CAT.map(p=>`<div class="card">
            <div class="row-between"><b>${esc(p.name)}</b><div class="row" style="gap:5px"><span class="pill ${p._source==='user'?'warn':'accent'}">${p._source==='user'?'自定义':'内置'}</span><code>${esc(p.id)}</code></div></div>
            <div class="muted" style="margin:6px 0">${esc(p.description)}</div>
            <div class="row-between" style="margin-top:8px">
              <div class="row" style="gap:5px"><span class="pill">≥${esc(p.min_kills||1)}杀</span>${p.min_duration_sec?`<span class="pill ok">≥${esc(p.min_duration_sec)}s</span>`:''}<span class="pill">${esc(p.director_style||'cinematic')}</span></div>
              <div class="row" style="gap:6px">
                <button type="button" class="ghost" data-cpapply="${esc(p.id)}">应用到出片台</button>
                <button type="button" class="ghost" data-cpload="${esc(p.id)}">载入表单</button>
                ${p._source==='user'?`<button type="button" class="danger" data-cpdel="${esc(p.id)}">删除</button>`:''}
              </div>
            </div>
          </div>`).join('')}
        </div>
      </div>
    </div>`;
  }
  else if(VIEW==='director'){
    DIR=await api('/api/director/candidates');
    const shots=DIR.shots||[];
    if(!shots.length){
      h='<div class="stage-inner"><div class="panel"><h3>导演构图台</h3><div class="empty">暂无 candidates.json，请先在「一键出片台」点击一键直接运镜。</div></div></div>';
    }else{
      DIR_SHOT=Math.min(DIR_SHOT,shots.length-1);
      const sh=shots[DIR_SHOT];const segs=sh.segments||[];
      DIR_SEG=Math.min(DIR_SEG,Math.max(0,segs.length-1));
      const seg=segs[DIR_SEG]||{seg_key:''};
      const ov=(DIR.overrides||{})[seg.seg_key]||{};
      const fb=(DIR.feedback||{})[sh.shot_id]||{};
      const cands=getSegCands(seg);
      const curIdx=ov.candidate_index??seg.selected_candidate_index??0;
      const recipes=await api('/api/recipes');
      h=`<div class="stage-inner"><div class="panel">
        <div class="row-between" style="margin-bottom:12px">
          <div class="row">
            <select id="dirShotSel" style="width:220px">${shots.map((s,i)=>`<option value="${i}" ${i===DIR_SHOT?'selected':''}>${esc(s.shot_id)} (${(s.segments||[]).length} 段)</option>`).join('')}</select>
            ${segs.map((g,i)=>`<button class="sec ${i===DIR_SEG?'on':''}" data-seg="${i}">#${i+1} ${esc(g.role||getSegTmpl(g))}</button>`).join('')}
          </div>
          <div class="row">
            <button class="sec ${fb.rating==='good'?'on':''}" id="fbGood">好评 ${fb.rating==='good'?''+ico('check',13)+'':''}</button>
            <button class="sec ${fb.rating==='bad'?'on':''}" id="fbBad">差评 ${fb.rating==='bad'?''+ico('check',13)+'':''}</button>
          </div>
        </div>
        <div class="grid2">
          <div><h3>雷达轨迹（绿主角 · 红对手 · 金/蓝/绿 Top-3）</h3>${drawStaticRadar(seg)}
            <div class="muted" style="margin-top:6px">段键：<code>${esc(seg.seg_key)}</code> ｜ 模板：<code>${esc(getSegTmpl(seg))}</code> ｜ ${DIR.occlusion_checked?'<span class="pill ok">BVH 已启用</span>':'<span class="pill warn">NoMesh</span>'}</div>
          </div>
          <div><h3>微调 &amp; 声明式配方覆盖</h3>
            <div class="slider-row"><span>偏航 (yaw)</span><input type="range" id="ndYaw" min="-45" max="45" value="${ov.yaw_delta||0}"><span id="ndYawV">${ov.yaw_delta||0}°</span></div>
            <div class="slider-row"><span>高度 (height)</span><input type="range" id="ndH" min="-80" max="120" value="${ov.height_delta||0}"><span id="ndHV">${ov.height_delta||0}u</span></div>
            <div class="slider-row"><span>视场 (FOV)</span><input type="range" id="ndFov" min="-18" max="18" value="${ov.fov_delta||0}"><span id="ndFovV">${ov.fov_delta||0}°</span></div>
            <div class="slider-row"><span>绑定配方</span><select id="ndRecipe"><option value="">（沿用原模板）</option>${(recipes.recipes||[]).map(r=>`<option value="${esc(r.template_name)}" ${ov.recipe_id===r.template_name?'selected':''}>${esc(r.name)} (${esc(r.id)})</option>`).join('')}</select><span></span></div>
            <div class="row" style="margin-top:12px">
              <label class="toggle"><input type="checkbox" role="switch" id="ndLock" ${ov.locked?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">锁定此段</span></label>
              <button class="act" id="btnSaveOv">保存微调</button>
              <button class="sec" id="btnRecompile">重编译此镜头</button>
            </div>
            <div class="muted" id="dirMsg" style="margin-top:8px"></div>
          </div>
        </div>
      </div>
      <div class="panel"><h3>候选机位（共 ${cands.length} 个，点击切换）</h3><div class="grid3">
        ${cands.map((c,i)=>{const sc=c.scores||{};return `<div class="cand-card ${i===curIdx?'sel':''}" data-cidx="${i}">
          <div class="row-between"><b>#${i+1} · ${esc(c.template)}</b><span class="pill ok">${esc(sc.total_score)}分</span></div>
          <div class="kv"><span>可见 / 视锥 / 净空</span><span>${esc(sc.visible_ratio)} / ${esc(sc.frustum_clear_ratio)} / ${esc(sc.clearance_ratio)}</span></div>
          <div class="kv"><span>构图 / 双人 / 流畅</span><span>${esc(sc.framing_score)} / ${esc(sc.dual_subject_score)} / ${esc(sc.smoothness_score)}</span></div>
        </div>`}).join('')}
      </div></div></div>`;
    }
  }
  else if(VIEW==='recipes'){
    const res=await api('/api/recipes');RECIPES=res.recipes||[];
    if(!SEL_RECIPE_ID&&RECIPES.length)SEL_RECIPE_ID=RECIPES[0].id;
    const cur=RECIPES.find(r=>r.id===SEL_RECIPE_ID)||RECIPES[0]||null;
    const cleanJson=cur?JSON.stringify(Object.fromEntries(Object.entries(cur).filter(([k])=>!k.startsWith('_')&&k!=='template_name')),null,2):'{}';
    h=`<div class="stage-inner"><div class="panel"><h3>自然语言生成声明式配方</h3>
      <div class="row"><input type="text" id="recPrompt" placeholder="例：贴地低机位缓推主角特写，长焦 52° 压缩" style="flex:1"><button class="act" id="btnGenRec">生成 JSON</button><button class="sec" id="btnGenSaveRec">生成并保存</button></div>
      <div id="recGenMsg" class="muted" style="margin-top:6px"></div></div>
      <div class="grid2">
        <div class="panel"><h3>配方库（${RECIPES.length} 条）</h3>${RECIPES.map(r=>`<div class="cand-card ${cur&&cur.id===r.id?'sel':''}" style="margin-bottom:8px" data-rid="${esc(r.id)}"><div class="row-between"><b>${esc(r.name)}</b><span class="pill ${r._source==='user'?'warn':'accent'}">${esc(r._source)}</span></div><div class="muted"><code>recipe:${esc(r.id)}</code> · ${esc(r.motion_state)} · ${esc(r.anchor)}</div><div class="muted">${esc(r.description)}</div></div>`).join('')}</div>
        <div class="panel"><h3>JSON 编辑 &amp; BVH 校验</h3><textarea id="recEditor" class="code-ed" style="min-height:310px">${esc(cleanJson)}</textarea><div class="row" style="margin-top:10px"><button class="act" id="btnValRec">Schema + BVH 审计</button><button class="sec" id="btnSaveRec">保存配方</button>${cur&&cur._source==='user'?'<button class="danger" id="btnDelRec">删除</button>':''}</div><pre class="json" id="recAuditOut">点击「Schema + BVH 审计」开始检验。</pre></div>
      </div></div>`;
  }
  else if(VIEW==='ai_studio'){
    const llm=SYS.llm||{tier:0,text:{},vision:{}};
    const proofs=await api('/api/vision/proofs');const imgs=proofs.images||[];
    const tMod=(llm.text&&llm.text.ready)?llm.text.model:'离线规则';
    const vMod=(llm.vision&&llm.vision.ready)?llm.vision.model:'本地像素QC';
    h=`<div class="stage-inner"><div class="panel"><div class="row-between"><b>${esc(llm.tier_label||'Tier 0')}</b><div class="row"><span class="pill ${llm.text&&llm.text.ready?'ok':'warn'}">文本 LLM: ${esc(tMod)}</span><span class="pill ${llm.vision&&llm.vision.ready?'ok':'warn'}">多模态: ${esc(vMod)}</span><button type="button" class="api-cfg-cta" id="aiOpenCfg">${ico('settings',14)} 修改模型 API</button></div></div></div>
    <div class="grid2">
      <div class="panel"><h3>一句话导演编排</h3><textarea id="briefIn" placeholder="例：前半段压抑慢推，最后一杀双人照面特写加慢动作"></textarea><div class="row" style="margin-top:8px"><button class="act" id="btnDirect">生成方案</button><button class="sec" id="btnDirectApply">生成并应用</button></div><pre class="json" id="directOut">等待输入…</pre></div>
      <div class="panel"><h3>报错人话诊断</h3><textarea id="logIn" placeholder="粘贴 console.log 或留空直接诊断当前 Demo"></textarea><div class="row" style="margin-top:8px"><button class="act" id="btnExplain">开始诊断</button></div><pre class="json" id="explainOut">等待诊断…</pre></div>
    </div>
    <div class="grid2">
      <div class="panel"><h3>Proof 拼图审美复核</h3><select id="proofSel" style="margin-bottom:8px">${imgs.length?imgs.map(im=>`<option value="${esc(im.rel_path)}" data-url="${esc(im.media_url)}">${esc(im.name)} (${im.size_kb} KB)</option>`).join(''):'<option value="">暂无拼图</option>'}</select>${imgs.length?`<img id="proofThumb" class="sheet" src="${esc(imgs[0].media_url)}" style="max-height:200px;object-fit:contain;margin-bottom:8px">`:''}<div class="row"><button class="act" id="btnVisionRev">审片分析</button><button class="sec" id="btnVisionRepair">审片并返修重编译</button></div><pre class="json" id="visionOut">支持百炼 Qwen / 豆包 / Gemini；无 Key 自动降级本地像素 QC。</pre></div>
      <div class="panel"><h3>参考视频 → 配方导出（支持视频直链）</h3><input type="text" id="refVideoIn" placeholder="本机视频路径，或公网 .mp4 / OSS / CDN 直链 URL（免下载免截图）"><div class="row" style="margin-top:8px"><input type="text" id="refRecName" placeholder="配方名（可选）" style="flex:1"><select id="refVideoFps" style="width:92px">${[1,2,4,6,8].map(f=>`<option value="${f}" ${Number((llm.vision||{}).video_fps||2)===f?'selected':''}>${f} fps</option>`).join('')}</select><label class="toggle"><input type="checkbox" role="switch" id="refSaveChk" checked><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">写入 recipes/</span></label></div><div class="row" style="margin-top:8px"><button class="act" id="btnExtractRec">提取并导出 JSON</button></div><pre class="json" id="extractOut">公网直链自动走 video_url（推荐百炼 Qwen3.8-Omni / Qwen4-35B）；本地大视频自动抽 3×3 分镜图 + 光流。</pre></div>
    </div></div>`;
  }
  else if(VIEW==='prefs'){
    PREFS=await api('/api/prefs');
    const lw=PREFS.learned_weights||{w_framing:16,w_dual:9,w_smooth:10,closeup_bias:0,fov_bias:0};
    const eff={...lw,...(PREFS.manual_overrides||{})};const fs=PREFS.fit_summary||{};
    h=`<div class="stage-inner"><div class="stats">
      <div class="stat"><div class="k">状态</div><div class="v" style="font-size:16px">${PREFS.enabled?'已启用':'未启用'}</div></div>
      <div class="stat"><div class="k">累计事件</div><div class="v">${(PREFS.events||[]).length}</div></div>
      <div class="stat"><div class="k">切换 / 评分</div><div class="v">${esc(fs.n_override_events||0)} / ${esc(fs.n_feedback_events||0)}</div></div>
      <div class="stat"><div class="k">有效样本</div><div class="v">${esc(fs.n_pairs_used||0)}</div></div>
    </div>
    <div class="panel"><h3>本地偏好权重（仅本地存储，不削弱 65 分 BVH 安全闸 · 支持滑块或键盘直接输入精准数值）</h3>
      <div class="row" style="margin-bottom:12px"><label class="toggle"><input type="checkbox" role="switch" id="prefEnable" ${PREFS.enabled?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">启用偏好权重</span></label><button class="act" id="btnFitPrefs">一键拟合</button><button class="sec" id="btnSavePrefs">保存权重</button><button class="danger" id="btnResetPrefs">重置</button></div>
      <div class="slider-row-num"><span>构图权重</span><input type="range" id="pfFraming" min="10" max="24" step="0.5" value="${eff.w_framing}"><div class="slider-num-wrap"><input type="number" id="pfFramingNum" min="10" max="24" step="0.1" value="${eff.w_framing}" aria-label="构图权重数值"><span class="slider-num-unit">分</span></div><span class="slider-range-hint">10 – 24</span></div>
      <div class="slider-row-num"><span>双人同框</span><input type="range" id="pfDual" min="5" max="18" step="0.5" value="${eff.w_dual}"><div class="slider-num-wrap"><input type="number" id="pfDualNum" min="5" max="18" step="0.1" value="${eff.w_dual}" aria-label="双人同框权重数值"><span class="slider-num-unit">分</span></div><span class="slider-range-hint">5 – 18</span></div>
      <div class="slider-row-num"><span>流畅度</span><input type="range" id="pfSmooth" min="5" max="16" step="0.5" value="${eff.w_smooth}"><div class="slider-num-wrap"><input type="number" id="pfSmoothNum" min="5" max="16" step="0.1" value="${eff.w_smooth}" aria-label="流畅度权重数值"><span class="slider-num-unit">分</span></div><span class="slider-range-hint">5 – 16</span></div>
      <div class="slider-row-num"><span>特写偏置</span><input type="range" id="pfCloseup" min="-0.08" max="0.08" step="0.005" value="${eff.closeup_bias||0}"><div class="slider-num-wrap"><input type="number" id="pfCloseupNum" min="-0.08" max="0.08" step="0.001" value="${eff.closeup_bias||0}" aria-label="特写偏置数值"><span class="slider-num-unit"></span></div><span class="slider-range-hint">-0.08 – 0.08</span></div>
      <div class="slider-row-num"><span>FOV 偏置</span><input type="range" id="pfFov" min="-10" max="10" step="0.5" value="${eff.fov_bias||0}"><div class="slider-num-wrap"><input type="number" id="pfFovNum" min="-10" max="10" step="0.1" value="${eff.fov_bias||0}" aria-label="FOV 偏置数值"><span class="slider-num-unit">°</span></div><span class="slider-range-hint">-10° – 10°</span></div>
      <div id="prefMsg" class="muted" style="margin-top:8px">提示：可直接在右侧输入框用键盘键入精确数字（支持小数），滑块会同步联动，点击「保存权重」立即生效。</div>
    </div></div>`;
  }
  else if(VIEW==='highlights'){
    h=`<div class="stage-inner"><div class="panel"><h3>高光镜头列表（点 ID 看明细）</h3>${table(SHOTS,[
      ['ID',r=>`<span class="shot" data-id="${esc(r.id)}"><b>${esc(r.id)}</b></span>`],
      ['回合',r=>esc(r.round_num)],['选手',r=>esc(r.player_name)],['描述',r=>esc(r.event_desc)],
      ['评分',r=>`<b>${esc(r.score)}</b>`],['时长',r=>`${esc(r.duration)}s`],['主模板',r=>`<code>${esc(r.template)}</code>`]
    ])}</div></div>`;
  }
  else if(VIEW==='camera'){
    const v=await api('/api/variants');
    VARIANTS_CAT=v.variants||VARIANTS_CAT;
    STAGE_OPTS=v.stage_options||STAGE_OPTS;
    const optsHtml=sel=>STAGE_OPTS.map(o=>`<option value="${esc(o.id)}" ${sel===o.id?'selected':''}>${esc(o.label)} [${esc(o.motion)}]</option>`).join('');
    h=`<div class="stage-inner">
      <div class="panel">
        <div class="row-between" style="margin-bottom:10px">
          <div>
            <h3 style="margin:0">多机位变体（内置 + 用户自定义）</h3>
            <div class="muted" style="margin-top:3px">每项均附清晰用途注释，方便在一键出片台精准挑选；支持直接应用或新建自己的专属机位方案。</div>
          </div>
          <div class="row" style="gap:8px">
            <a href="#newVariantBox" class="act" style="text-decoration:none;display:inline-flex;align-items:center;gap:6px;padding:7px 14px;border-radius:var(--r-btn);font-size:var(--fs-xs)">${ico('plus',13)} 新建多机位方案</a>
            <button type="button" class="sec" id="btnCamToCreative">${ico('spark',13)} 创意导演预设工坊</button>
          </div>
        </div>
        ${table(v.variants||[],[
          ['ID / 来源',r=>`<code>${esc(r.id)}</code> ${r._source==='user'?'<span class="pill warn">自定义</span>':''}`],
          ['用途注释',r=>`${esc(r.short_note||r.label)}${(r.keywords&&r.keywords.length)?`<div class="muted" style="margin-top:3px">关键词：${esc(r.keywords.join(' · '))}</div>`:''}`],
          ['三段机位（建立 → 动作 → 收尾）',r=>`<code>${esc(r.stages.establish)}</code> → <code>${esc(r.stages.action)}</code> → <code>${esc(r.stages.reaction)}</code>`],
          ['操作',r=>`<div class="row" style="gap:5px"><button type="button" class="ghost" data-usevar="${esc(r.id)}">设为当前变体</button>${r._source==='user'?`<button type="button" class="danger" data-delvar="${esc(r.id)}">删除</button>`:''}</div>`]
        ])}
        <div class="muted" style="margin-top:8px">${esc(v.first_person_policy||'')}</div>
      </div>

      <div class="panel" id="newVariantBox">
        <div class="row-between" style="margin-bottom:12px">
          <div>
            <h3 style="margin:0">${ico('layers',15)} 新建多机位机位方案（结构化参数问答）</h3>
            <div class="muted" style="margin-top:3px">按下面 4 个具体镜头问题填好各段机位模板与参数关键词，保存后会立刻出现在「一键出片台 → 多机位变体」下拉菜单中。</div>
          </div>
        </div>
        <div class="qa-grid">
          <div class="qa-card">
            <div class="qa-q"><span>方案名称与唯一标识</span><span class="qnum">Q1</span></div>
            <div class="grid2">
              <div class="field"><label>方案中文名</label><input type="text" id="varName" placeholder="如：静镜狙击反打方案" value="${esc(VAR_DRAFT.name)}"></div>
              <div class="field"><label>英文 ID（可留空自动生成）</label><input type="text" id="varId" placeholder="如：sniper_counter" value="${esc(VAR_DRAFT.id)}"></div>
            </div>
            <div class="field"><label>下拉框简短注释（显示给用户区分用途）</label><input type="text" id="varNote" placeholder="如：静态拉焦起手→越肩压迫击杀→敌人倒地特写收尾" value="${esc(VAR_DRAFT.short_note)}"></div>
          </div>

          <div class="qa-card">
            <div class="qa-q"><span>三段镜头机位模板指定</span><span class="qnum">Q2</span></div>
            <div class="field"><label>① 建立段 Establish（起手交代空间/站位）</label><select id="varEst">${optsHtml(VAR_DRAFT.establish)}</select></div>
            <div class="field"><label>② 动作高潮段 Action（交火/拉枪主镜头）</label><select id="varAct">${optsHtml(VAR_DRAFT.action)}</select></div>
            <div class="field"><label>③ 收尾反应段 Reaction（击杀落点/余韵）</label><select id="varRea">${optsHtml(VAR_DRAFT.reaction)}</select></div>
          </div>

          <div class="qa-card">
            <div class="qa-q"><span>景别构图与动静节奏倾向</span><span class="qnum">Q3</span></div>
            <div class="grid2">
              <div class="field"><label>景别倾向</label>
                <select id="varFraming">
                  <option value="closeup" ${VAR_DRAFT.framing_pref==='closeup'?'selected':''}>特写主体优先（紧贴人物）</option>
                  <option value="balanced" ${VAR_DRAFT.framing_pref==='balanced'?'selected':''}>中景均衡（人物与环境兼顾）</option>
                  <option value="wide" ${VAR_DRAFT.framing_pref==='wide'?'selected':''}>宏大远景（战术大场面）</option>
                </select>
              </div>
              <div class="field"><label>动静节奏</label>
                <select id="varRhythm">
                  <option value="static_calm" ${VAR_DRAFT.rhythm_pref==='static_calm'?'selected':''}>静镜稳重（多三脚架/变焦）</option>
                  <option value="balanced" ${VAR_DRAFT.rhythm_pref==='balanced'?'selected':''}>动静交替（慢推+定格）</option>
                  <option value="high_energy" ${VAR_DRAFT.rhythm_pref==='high_energy'?'selected':''}>高燃快切（多滑轨/环绕）</option>
                </select>
              </div>
            </div>
            <div class="field"><label>配套推荐导演风格</label>
              <select id="varDStyle">
                <option value="narrative_story" ${VAR_DRAFT.director_style==='narrative_story'?'selected':''}>narrative_story · 叙事静镜变焦</option>
                <option value="auteur_cinema" ${VAR_DRAFT.director_style==='auteur_cinema'?'selected':''}>auteur_cinema · 大师影院（希区柯克/库布里克/迪金斯）</option>
                <option value="action_fury" ${VAR_DRAFT.director_style==='action_fury'?'selected':''}>action_fury · 动作片美学（中心视焦/急推/荷兰角）</option>
                <option value="cinematic" ${VAR_DRAFT.director_style==='cinematic'?'selected':''}>cinematic · 电影感</option>
                <option value="dynamic" ${VAR_DRAFT.director_style==='dynamic'?'selected':''}>dynamic · 高燃动感</option>
                <option value="tactical_ob" ${VAR_DRAFT.director_style==='tactical_ob'?'selected':''}>tactical_ob · 战术全景</option>
              </select>
            </div>
          </div>

          <div class="qa-card">
            <div class="qa-q"><span>筛选条件与机位参数关键词</span><span class="qnum">Q4</span></div>
            <div class="grid2">
              <div class="field"><label>最少击杀数 (1–5)</label><input type="number" id="varMinKills" min="1" max="5" value="${esc(VAR_DRAFT.min_kills)}"></div>
              <div class="field"><label>建议最小时长 (秒，0不限)</label><input type="number" id="varMinDur" min="0" max="120" step="5" value="${esc(VAR_DRAFT.min_duration_sec)}"></div>
            </div>
            <div class="field"><label>机位参数关键词标签（逗号分隔）</label><input type="text" id="varKeywords" placeholder="如：低机位, 长焦压缩, 零抖动, 双人同框, 尾杀反打" value="${esc(VAR_DRAFT.keywords)}"></div>
            <div class="row" style="gap:14px;margin-top:4px">
              <label class="toggle"><input type="checkbox" role="switch" id="varDual" ${VAR_DRAFT.require_dual_subject?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">优先双人同框构图</span></label>
              <label class="toggle"><input type="checkbox" role="switch" id="varPov" ${VAR_DRAFT.allow_native_pov?'checked':''}><span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span><span class="toggle-text">允许隔离原生 POV</span></label>
            </div>
          </div>
        </div>
        <div class="row-between" style="margin-top:14px;flex-wrap:wrap;gap:10px">
          <div class="row" style="gap:8px">
            <button type="button" class="act lg" id="btnSaveCustomVar">${ico('save',14)} 保存自定义机位方案</button>
            <button type="button" class="sec lg" id="btnSaveApplyCustomVar">保存并立即应用到出片台</button>
          </div>
          <span class="muted">本地持久化于 <code>&lt;workspace&gt;/variants/&lt;id&gt;.json</code></span>
        </div>
      </div>
    </div>`;
  }
  else if(VIEW==='media'){
    const [proofs, bundle]=await Promise.all([api('/api/vision/proofs'), api('/api/preview/bundle')]);
    const imgs=proofs.images||[];
    const clips=bundle.clips||[];
    const outDir=bundle.out_dir||SYS.output_folder||'';
    h=`<div class="stage-inner">
      <div class="folder-bar" style="margin-top:0;margin-bottom:16px">
        <div class="folder-bar-meta">
          <span class="folder-bar-ico" aria-hidden="true">${ico('folderOpen',16)}</span>
          <div class="folder-bar-text">
            <div class="folder-bar-title">已渲染视频输出目录（共 ${clips.length} 条成片 · ${imgs.length} 张分镜拼图）</div>
            <div class="folder-bar-path" title="${esc(outDir)}">${esc(outDir||'尚未生成成片目录')}</div>
          </div>
        </div>
        <div class="folder-bar-actions">
          <button type="button" class="act" data-openfolder="">${ico('folderOpen',14)} 打开成片文件夹</button>
          <button type="button" class="sec" data-openfolder="" data-folderkind="render">${ico('layers',14)} 打开原始渲染帧目录</button>
          ${outDir?`<button type="button" class="ghost" data-copy="${esc(outDir)}">${ico('copy',13)} 复制路径</button>`:''}
        </div>
      </div>
      <div class="panel"><h3>成片列表（${clips.length} 条 · 一键播放或直达所在文件夹）</h3>
        ${clips.length ? table(clips,[
          ['成片文件',r=>`<b>${esc(r.name)}</b><div class="muted"><code>${esc(r.rel_path)}</code></div>`],
          ['档位',r=>`<span class="pill">${esc(r.preset)}</span>`],
          ['体积',r=>`${esc(r.size_mb)} MB`,true],
          ['操作',r=>`<div class="row" style="gap:6px"><button type="button" class="act" data-openfolder="${esc(r.rel_path)}">${ico('locate',13)} 定位文件</button><button type="button" class="ghost" data-playmedia="${esc(r.media_url)}" data-playname="${esc(r.name)}" data-playrel="${esc(r.rel_path)}">${ico('play',12)} 播放</button></div>`]
        ]) : '<div class="empty">当前 Demo 还没有渲染好的 .mp4 成片；可点击上方「打开成片文件夹」查看历史文件，或在「一键出片台」启动渲染。</div>'}
        <div id="videoBox" style="margin-top:12px"></div>
      </div>
      <div class="panel"><h3>镜头明细入口</h3><div class="grid3">${SHOTS.map(s=>`<div class="shot" data-id="${esc(s.id)}"><b>${esc(s.id)}</b> · ${esc(s.event_desc||'')} (${esc(s.duration)}s)</div>`).join('')||'<div class="muted">暂无镜头</div>'}</div></div>
      <div class="panel"><h3>Proof 拼图（${imgs.length} 张）</h3>${imgs.length?imgs.slice(0,4).map(im=>`<div style="margin-bottom:14px"><div class="row-between" style="margin-bottom:4px"><span class="muted">${esc(im.rel_path)} (${im.size_kb} KB)</span><button type="button" class="ghost" data-openfolder="${esc(im.rel_path)}">${ico('locate',13)} 定位拼图</button></div><img class="sheet" src="${esc(im.media_url)}"></div>`).join(''):'<div class="empty">暂无拼图</div>'}</div>
    </div>`;
  }
  else if(VIEW==='settings'){
    h=`<div class="stage-inner">
      <div class="panel"><h3>AI 模型 API &amp; 任务分工（文本 LLM / 多模态视觉视频）</h3>${renderAiSettingsPanel('pg')}</div>
      ${renderEnvSettingsPanel('pg')}
    </div>`;
  }
  else if(VIEW==='tools'){
    const t=await api('/api/tools');
    h=`<div class="stage-inner"><div class="panel"><h3>本地确定性工具集</h3>${table(t,[['工具',r=>`<code>${esc(r.name)}</code>`],['说明',r=>esc(r.description)]])}</div></div>`;
  }
  else if(VIEW==='feedback'){
    const stamps=[
      {id:'bug',title:'Bug 抓虫',desc:'画面黑屏、卡顿、按钮无响应或报错'},
      {id:'feature',title:'新功能许愿',desc:'想要新平台、新机位或新工作流'},
      {id:'cinema',title:'运镜审美建议',desc:'镜头节奏、景别构图或配方调优'},
      {id:'love',title:'夸夸与作品投稿',desc:'分享成片体验或给作者打气'}
    ];
    const pkg=buildFeedbackPayload();
    h=`<div class="stage-inner">
      <div class="fb-star-banner">
        <div>
          <div class="fb-star-title">如果您觉得这个工具不错的话 ⭐可以点一个star支持一下原作者⭐</div>
          <div class="fb-star-sub">CS2 INSIGHT 完全本地离线优先、坚持 R18 Steam 零污染安全红线。你的每一颗 Star 和每一条真实反馈，都在帮这个开源工具变得更好用。</div>
        </div>
        <div class="row" style="gap:8px">
          <button type="button" class="act" id="btnFbCopyEmail">${ico('mail',14)} 复制作者邮箱</button>
          <span class="fb-mail-badge">${esc(AUTHOR_EMAIL)}</span>
        </div>
      </div>

      <div class="panel">
        <div class="row-between" style="margin-bottom:12px">
          <div>
            <h3 style="margin:0">${ico('send',15)} 战地反馈明信片 · 一键直达作者邮箱</h3>
            <div class="muted" style="margin-top:3px">挑一枚邮票类型，写下你的想法，系统自动打包脱敏环境信息（绝不含任何 API Key 或隐私路径），一键发往 <code>${esc(AUTHOR_EMAIL)}</code>。</div>
          </div>
          <span class="pill accent">工单编号 #${esc(FB_STATE.ticket_id)}</span>
        </div>

        <div class="fb-stamps">
          ${stamps.map(st=>`<button type="button" class="fb-stamp ${FB_STATE.category===st.id?'on':''}" data-fbcat="${st.id}">
            <span class="st-t">${ico(st.id==='bug'?'alert':st.id==='feature'?'spark':st.id==='cinema'?'film':'check',14)} ${esc(st.title)}</span>
            <span class="st-d">${esc(st.desc)}</span>
          </button>`).join('')}
        </div>

        <div class="grid2">
          <div style="display:flex;flex-direction:column;gap:10px">
            <div class="grid2">
              <div class="field"><label>发生模块 / 页面</label>
                <select id="fbScene">
                  ${['一键出片台','完整回合跟拍','创意导演预设','机位与变体','导演构图台','声明式配方工坊','偏好权重微调','HLAE 渲染 / 成片','模型 API 与设置','其他'].map(sc=>`<option value="${sc}" ${FB_STATE.scene===sc?'selected':''}>${sc}</option>`).join('')}
                </select>
              </div>
              <div class="field"><label>你的称呼或回复联系（选填）</label><input type="text" id="fbContact" placeholder="如：B站昵称 / 邮箱 / GitHub ID" value="${esc(FB_STATE.contact)}"></div>
            </div>
            <div class="field"><label>一句话标题</label><input type="text" id="fbTitle" placeholder="例：在 Dust2 第 12 回合切镜时希望镜头更贴近主角" value="${esc(FB_STATE.title)}"></div>
            <div class="field"><label>详细描述 / 复现步骤</label><textarea id="fbDesc" style="min-height:110px" placeholder="发生了什么？你在哪一步点的哪个按钮？如果是许愿新功能，也欢迎直接描述你理想中的画面效果…">${esc(FB_STATE.desc)}</textarea></div>
            <div class="field"><label>你期望的结果或补充想法（选填）</label><input type="text" id="fbExpect" placeholder="例：希望增加一个一键导出慢动作预设的快捷按钮" value="${esc(FB_STATE.expect)}"></div>
            <label class="toggle" style="margin-top:2px">
              <input type="checkbox" role="switch" id="fbIncDiag" ${FB_STATE.include_diag?'checked':''}>
              <span class="toggle-track" aria-hidden="true"><span class="toggle-thumb"></span></span>
              <span class="toggle-text">自动附带脱敏环境诊断信息（版本 / 地图 / BVH / AI 分层 / 主题，绝不含 Key）</span>
            </label>
          </div>

          <div class="fb-postcard">
            <div class="fb-postcard-head">
              <div>
                <div style="font-size:var(--fs-sm);font-weight:600;color:var(--ink)">${ico('mail',14)} 实时邮件明信片预览</div>
                <div class="muted">收件人：<code>${esc(AUTHOR_EMAIL)}</code></div>
              </div>
              <span class="pill ok">已脱敏</span>
            </div>
            <div style="font-size:var(--fs-xs);color:var(--text-secondary)"><b>主题：</b><span id="fbPrevSubj">${esc(pkg.subject)}</span></div>
            <div class="fb-preview-body" id="fbPrevBody">${esc(pkg.body)}</div>
            <div class="row" style="gap:8px;flex-wrap:wrap;margin-top:4px">
              <button type="button" class="act lg" id="btnFbMailto">${ico('send',14)} 一键唤起本机邮箱发送</button>
              <button type="button" class="sec lg" id="btnFbGmail">${ico('mail',14)} Gmail 网页版一键撰写</button>
              <button type="button" class="ghost" id="btnFbCopyAll">${ico('copy',13)} 复制完整反馈</button>
              <button type="button" class="ghost" id="btnFbDownloadDiag">${ico('save',13)} 下载脱敏诊断 JSON</button>
            </div>
          </div>
        </div>
      </div>

      <div class="panel">
        <h3>提交前 30 秒速查（常见问题自助通道）</h3>
        <div class="fb-faq-grid">
          <div class="fb-faq-card">
            <b>1. 点击渲染没弹出画面或提示 Steam 异常？</b>
            <p>请确认已按 R18 规则保持离线 <code>-insecure +sv_lan 1</code>，先到「模型 API 与设置 → 本机环境检测」确认 CS2 与 HLAE 路径有效。</p>
          </div>
          <div class="fb-faq-card">
            <b>2. 提示词优化很慢或未走大模型？</b>
            <p>无 API Key 时会自动走本地离线规则兜底；若想解锁自然语言导演和视频扒谱，点击右上角「配置模型 API」10 秒即可填好。</p>
          </div>
          <div class="fb-faq-card">
            <b>3. 没有装 Outlook / 本机邮箱客户端怎么发？</b>
            <p>直接点上方「Gmail 网页版一键撰写」会在浏览器里自动填好收件人、主题与正文；或点「复制完整反馈」粘贴到任意邮箱发送即可。</p>
          </div>
        </div>
      </div>
    </div>`;
  }

  $('#stage').innerHTML=h;
  $('#stage').querySelectorAll('.shot').forEach(a=>a.onclick=()=>showShot(a.dataset.id));
  bindFolderButtons($('#stage'));
  $('#stage').querySelectorAll('[data-copy]').forEach(b=>b.onclick=async()=>{
    try{await navigator.clipboard.writeText(b.dataset.copy);toast('已复制到剪贴板')}catch{toast('复制失败，请手动选中',true)}
  });
  $('#stage').querySelectorAll('[data-playmedia]').forEach(b=>b.onclick=()=>{
    const vb=$('#videoBox');
    if(!vb)return;
    vb.innerHTML=`<div class="card"><div class="row-between" style="margin-bottom:8px"><b>${esc(b.dataset.playname||'成片预览')}</b><button type="button" class="act" data-openfolder="${esc(b.dataset.playrel||'')}">${ico('locate',13)} 在文件夹中定位</button></div><video controls autoplay preload="metadata" src="${esc(b.dataset.playmedia)}"></video></div>`;
    bindFolderButtons(vb);
    vb.scrollIntoView({behavior:'smooth',block:'nearest'});
  });
  bindViewEvents();
  if(VIEW==='studio' && PREVIEW_TAB==='radar'){drawPreviewCanvas()}
}

function readAdvCfg(){
  const g=id=>$('#'+id);
  if(g('advPreset'))ADV_CFG.preset=g('advPreset').value;
  if(g('advVariant'))ADV_CFG.variant=g('advVariant').value;
  if(g('advStyle'))ADV_CFG.director_style=g('advStyle').value;
  if(g('advSlowmo'))ADV_CFG.slowmo=g('advSlowmo').value.trim();
  if(g('advMb'))ADV_CFG.motion_blur=g('advMb').value;
  if(g('advMinKills'))ADV_CFG.min_kills=g('advMinKills').value.trim();
  if(g('advMinDur'))ADV_CFG.min_duration=g('advMinDur').value.trim();
  if(g('advPlayer'))ADV_CFG.player=g('advPlayer').value.trim();
  if(g('advDepth'))ADV_CFG.depth_stream=g('advDepth').checked;
  if(g('advReplan'))ADV_CFG.re_plan=g('advReplan').checked;
  if(g('advNativePov'))ADV_CFG.allow_native_pov=g('advNativePov').checked;
}

var DEMO_SOURCE='auto';

async function doImportFile(file){
  if(!file)return;
  if(!file.name.toLowerCase().endsWith('.dem')){toast('只支持 .dem 格式文件',true);return}
  setBusy('正在导入 '+file.name);
  try{
    const autoA=$('#impAutoAnalyze')?$('#impAutoAnalyze').checked:true;
    const srcPlat=($('#impDemoSource')?$('#impDemoSource').value:DEMO_SOURCE)||'auto';
    DEMO_SOURCE=srcPlat;
    const r=await api('/api/demo/import?filename='+encodeURIComponent(file.name)+'&auto_analyze='+(autoA?'1':'0')+'&demo_source='+encodeURIComponent(srcPlat),{
      method:'POST',headers:{'Content-Type':'application/octet-stream','X-Filename':encodeURIComponent(file.name)},body:file
    });
    LAST_IMPORT=r;
    if(r.demo_source)DEMO_SOURCE=r.demo_source;
    if(r.analyzed){SEL_SHOTS=new Set();toast('导入并解析完成：'+r.demo_name+(r.demo_source_label?'（'+r.demo_source_label+'）':''))}
    else{toast('已导入 '+r.demo_name+'（'+(r.analyze_error||'待解析')+'）',!!r.analyze_error)}
    await loadBase();await render();
  }catch(e){toast('导入失败：'+e.message,true)}finally{setBusy('')}
}

async function doImportPath(srcPath){
  if(!srcPath)return;
  setBusy('正在按路径导入');
  try{
    const autoA=$('#impAutoAnalyze')?$('#impAutoAnalyze').checked:true;
    const srcPlat=($('#impDemoSource')?$('#impDemoSource').value:DEMO_SOURCE)||'auto';
    DEMO_SOURCE=srcPlat;
    const r=await api('/api/demo/import',{
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({source_path:srcPath,auto_analyze:autoA,copy:false,demo_source:srcPlat})
    });
    LAST_IMPORT=r;SEL_SHOTS=new Set();
    if(r.demo_source)DEMO_SOURCE=r.demo_source;
    toast(r.analyzed?'导入并解析完成：'+r.demo_name+(r.demo_source_label?'（'+r.demo_source_label+'）':''):'已导入：'+r.demo_name);
    await loadBase();await render();
  }catch(e){toast('导入失败：'+e.message,true)}finally{setBusy('')}
}

async function doReanalyzePlatform(){
  const srcPlat=($('#impDemoSource')?$('#impDemoSource').value:DEMO_SOURCE)||'auto';
  DEMO_SOURCE=srcPlat;
  setBusy('正在按平台 ('+srcPlat+') 重新解析高光');
  try{
    const r=await api('/api/demo/analyze',{
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({demo_source:srcPlat,force:true,auto_plan:true})
    });
    LAST_IMPORT={demo_name:r.demo_name,demo_source:r.demo_source,demo_source_label:r.demo_source_label,size_mb:'-',imported_via:'reanalyze',elapsed_sec:r.elapsed_sec,meta:r.meta,analyzed:true};
    if(r.demo_source)DEMO_SOURCE=r.demo_source;
    SEL_SHOTS=new Set();
    toast('重解析完成：'+r.demo_name+'（'+(r.demo_source_label||srcPlat)+' · '+(r.n_shots||0)+' 镜）');
    await loadBase();await render();
  }catch(e){toast('重解析失败：'+e.message,true)}finally{setBusy('')}
}

function bindViewEvents(){
  if(VIEW==='studio'){
    if($('#heroApiPill'))$('#heroApiPill').onclick=()=>openSettingsModal('ai');
    if($('#linkCfgModel'))$('#linkCfgModel').onclick=()=>openSettingsModal('ai');
    if($('#btnPrvOpenCfg'))$('#btnPrvOpenCfg').onclick=()=>openSettingsModal('ai');
    // 01 Import
    if($('#impDemoSource'))$('#impDemoSource').onchange=e=>{DEMO_SOURCE=e.target.value||'auto'};
    if($('#btnReanalyzeSource'))$('#btnReanalyzeSource').onclick=()=>doReanalyzePlatform();
    const dz=$('#dropZone'),fi=$('#demFileInput');
    $('#btnPickDem').onclick=e=>{e.stopPropagation();fi.click()};
    dz.onclick=()=>fi.click();
    dz.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();fi.click()}};
    fi.onchange=()=>{if(fi.files&&fi.files[0])doImportFile(fi.files[0])};
    dz.ondragover=e=>{e.preventDefault();dz.classList.add('drag')};
    dz.ondragleave=()=>dz.classList.remove('drag');
    dz.ondrop=e=>{e.preventDefault();dz.classList.remove('drag');if(e.dataTransfer.files&&e.dataTransfer.files[0])doImportFile(e.dataTransfer.files[0])};
    $('#btnImportPath').onclick=()=>doImportPath($('#importPathIn').value.trim());
    $('#stage').querySelectorAll('[data-avail]').forEach(b=>b.onclick=()=>{
      $('#importPathIn').value=b.dataset.avail;doImportPath(b.dataset.avail);
    });

    // 02 Shots select
    $('#stage').querySelectorAll('.shot-card').forEach(c=>c.onclick=()=>{
      const sid=c.dataset.sid;
      if(SEL_SHOTS.has(sid))SEL_SHOTS.delete(sid);else SEL_SHOTS.add(sid);
      render();
    });
    const setSel=fn=>{SEL_SHOTS=new Set(SHOTS.filter(fn).map(s=>s.id));render()};
    if($('#heroPersonalizeBtn'))$('#heroPersonalizeBtn').onclick=()=>openPersonalizeDrawer();
  document.querySelectorAll('[data-jump]').forEach(b=>b.onclick=()=>{const t=$(b.dataset.jump);if(t)t.scrollIntoView({behavior:'smooth',block:'start'})});
  bindFullRoundHandlers();
  if($('#btnSelAll'))$('#btnSelAll').onclick=()=>setSel(()=>true);
    if($('#btnSelNone'))$('#btnSelNone').onclick=()=>setSel(()=>false);
    if($('#btnSelMulti'))$('#btnSelMulti').onclick=()=>setSel(s=>(s.kills||[]).length>=2);
    if($('#btnSelInvert'))$('#btnSelInvert').onclick=()=>setSel(s=>!SEL_SHOTS.has(s.id));
    $('#stage').querySelectorAll('[data-qprompt]').forEach(b=>b.onclick=()=>{$('#directPrompt').value=b.dataset.qprompt;toast('已填入运镜提示词')});

    // Live sync for Step 02 Advanced controls & toggles (zero page jump / blanking)
    ['advPreset','advStyle','advMb','advSlowmo','advMinKills','advMinDur','advPlayer','advDepth','advReplan','advNativePov'].forEach(id=>{
      const elx=$('#'+id);if(elx)elx.onchange=()=>readAdvCfg();
    });
    if($('#advVariant'))$('#advVariant').onchange=()=>{
      readAdvCfg();
      const note=$('#advVariantNote');
      if(note)note.innerHTML=renderVariantNoteHtml(ADV_CFG.variant);
    };
    if($('#btnGoCreativePreset'))$('#btnGoCreativePreset').onclick=()=>{VIEW='creative_presets';render()};
    if($('#btnGoNewVariant'))$('#btnGoNewVariant').onclick=()=>{VIEW='camera';render().then(()=>{const box=$('#newVariantBox');if(box)box.scrollIntoView({behavior:'smooth',block:'start'})})};
    // One-click Direct (with optional integrated .mp4 render via notice modal)
    const chkDr=$('#chkDirectWithRender');
    if(chkDr)chkDr.onchange=()=>{
      DIRECT_WITH_RENDER=chkDr.checked;
      const b=$('#btnOneClickDirect');
      if(b)b.textContent=DIRECT_WITH_RENDER?'一键运镜并渲染 .mp4':'一键直接运镜';
    };
    $('#btnOneClickDirect').onclick=async()=>{
      readAdvCfg();
      if(!SHOTS.length){toast('请先导入并解析 Demo',true);return}
      if(!SEL_SHOTS.size){toast('请至少勾选 1 个镜头',true);return}
      if(DIRECT_WITH_RENDER){
        openRenderModal('direct_and_render');
        return;
      }
      setBusy('正在编排并编译运镜');
      try{
        const r=await api('/api/pipeline/direct',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
          prompt:$('#directPrompt').value.trim(),
          shot_ids:[...SEL_SHOTS],
          preset:ADV_CFG.preset,variant:ADV_CFG.variant,director_style:ADV_CFG.director_style,
          slowmo:ADV_CFG.slowmo||null,motion_blur:Number(ADV_CFG.motion_blur||0),
          depth_stream:ADV_CFG.depth_stream,allow_native_pov:ADV_CFG.allow_native_pov,
          re_plan:ADV_CFG.re_plan,min_kills:ADV_CFG.min_kills||null,
          min_duration:Number(ADV_CFG.min_duration||0),top_n:Number(ADV_CFG.top_n||6),player:ADV_CFG.player
        })});
        toast('运镜完成：'+r.compile.n_compiled+' 镜（'+(r.compile.n_segments_compiled||r.compile.n_compiled)+' 段）· '+r.version.version_id+'（'+r.elapsed_sec+'s）');
        await loadBase();PREVIEW_TAB='radar';await render();
        $('#secPreview').scrollIntoView({behavior:'smooth',block:'start'});
      }catch(e){toast('运镜失败：'+e.message,true)}finally{setBusy('')}
    };
    if($('#btnDirectRender'))$('#btnDirectRender').onclick=()=>openRenderModal('render_only');
    if($('#btnEmptyDirectRender'))$('#btnEmptyDirectRender').onclick=()=>openRenderModal('render_only');
    if($('#btnCmdDirectRender'))$('#btnCmdDirectRender').onclick=()=>openRenderModal('render_only');
    bindRenderBannerActions();
    $('#btnOneClickPreview').onclick=async()=>{
      PREVIEW_TAB='radar';
      if((PREVIEW.clips||[]).length && !(PREVIEW.shots||[]).length)PREVIEW_TAB='clips';
      await render();
      $('#secPreview').scrollIntoView({behavior:'smooth',block:'start'});
      if(PREVIEW_TAB==='radar'){PLAY.playing=true;PLAY.lastTs=0;$('#btnPlayRadar').textContent='暂停';PLAY.raf=requestAnimationFrame(tickPlayback)}
    };

    // 03 Preview Tabs & Playback
    $('#stage').querySelectorAll('[data-ptab]').forEach(b=>b.onclick=()=>{PREVIEW_TAB=b.dataset.ptab;stopPlayback();render()});
    const ps=$('#prvShotSel');if(ps)ps.onchange=e=>{PRV_SHOT=Number(e.target.value);PRV_SEG=0;PLAY.t=0;render()};
    $('#stage').querySelectorAll('[data-pseg]').forEach(b=>b.onclick=()=>{PRV_SEG=Number(b.dataset.pseg);PLAY.t=0;render()});
    const playBtn=$('#btnPlayRadar');
    if(playBtn)playBtn.onclick=()=>{
      if(PLAY.playing){stopPlayback()}
      else{PLAY.playing=true;PLAY.lastTs=0;playBtn.textContent='暂停';PLAY.raf=requestAnimationFrame(tickPlayback)}
    };
    const sc=$('#radarScrub');if(sc)sc.oninput=()=>{PLAY.t=Number(sc.value)/1000;drawPreviewCanvas()};
    const spd=$('#radarSpeed');if(spd)spd.onchange=()=>{PLAY.speed=Number(spd.value)};
    $('#stage').querySelectorAll('[data-cidx]').forEach(c=>c.onclick=()=>{PRV_CLIP=Number(c.dataset.cidx);LAST_CLIP_REVIEW=null;render()});
    $('#stage').querySelectorAll('[data-copy]').forEach(b=>b.onclick=async()=>{
      try{await navigator.clipboard.writeText(b.dataset.copy);toast('已复制到剪贴板')}catch{toast('复制失败，请手动选中',true)}
    });
    const runClipReview=async(btn,repair)=>{
      setBusy(repair?'审片并生成返修版本':'正在多模态审片');
      try{
        const r=await api('/api/vision/review-clip',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({clip_path:btn.dataset.clip,shot_id:btn.dataset.shot||null,auto_apply:repair,recompile:repair,save_iteration:repair,use_vision:true})});
        LAST_CLIP_REVIEW=r;
        const out=$('#prvClipReviewOut');if(out)out.innerHTML=renderReviewSummaryBox(r,'成片审片');
        if(r.version){toast('审片返修完成，已生成 '+r.version.version_id);await render()}
        else{toast('审片完成：评分 '+((r.review&&r.review.overall_score)||'-'))}
      }catch(e){toast('审片失败：'+e.message,true)}finally{setBusy('')}
    };
    if($('#btnPrvClipReview'))$('#btnPrvClipReview').onclick=()=>runClipReview($('#btnPrvClipReview'),false);
    if($('#btnPrvClipRepair'))$('#btnPrvClipRepair').onclick=()=>runClipReview($('#btnPrvClipRepair'),true);
    const runProofReview=async(imgPath,repair)=>{
      setBusy(repair?'拼图审片并返修':'正在审片拼图');
      try{
        const r=await api('/api/vision/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image_path:imgPath,auto_apply:repair,recompile:repair,save_iteration:repair,use_vision:true})});
        LAST_PROOF_REVIEW=r;
        const out=$('#prvProofReviewOut');if(out)out.innerHTML=renderReviewSummaryBox(r,'拼图审片');
        if(r.version){toast('拼图返修完成，已生成 '+r.version.version_id);await render()}
        else{toast('拼图审片完成：评分 '+((r.review&&r.review.overall_score)||'-'))}
      }catch(e){toast('拼图审片失败：'+e.message,true)}finally{setBusy('')}
    };
    $('#stage').querySelectorAll('[data-proofrev]').forEach(b=>b.onclick=()=>runProofReview(b.dataset.proofrev,false));
    $('#stage').querySelectorAll('[data-proofrep]').forEach(b=>b.onclick=()=>runProofReview(b.dataset.proofrep,true));

    // 04 Multi-round Prompt Iteration Loop
    $('#stage').querySelectorAll('[data-iprompt]').forEach(b=>b.onclick=()=>{$('#iterPrompt').value=b.dataset.iprompt});
    const runRefine=async()=>{
      if(ACTIVE_DIR_TASK&&ACTIVE_DIR_TASK.status==='running'){
        showLiveBanner('当前正在分析并生成新版本','无需重复点击，请等待本轮完成或点击右侧取消。','running',3000);
        return;
      }
      readAdvCfg();
      const prompt=$('#iterPrompt').value.trim();
      if(!prompt){toast('请先输入本轮优化要求',true);return}
      ACTIVE_DIR_TASK={task_id:null,status:'running',phase:'已提交要求，正在启动 AI 导演与 BVH 编排…',progress:8,step_index:1,elapsed_sec:0};
      refreshIterLiveSlot();
      showLiveBanner('已开始分析并生成新版本！','正在调用 AI 导演解析你的提示词，后台异步执行中，界面可继续自由浏览。','running');
      updateTopbarFromTask(ACTIVE_DIR_TASK);
      try{
        const resp=await api('/api/iterations/refine',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
          prompt,shot_ids:[...SEL_SHOTS],preset:ADV_CFG.preset,variant:ADV_CFG.variant,
          director_style:ADV_CFG.director_style,slowmo:ADV_CFG.slowmo||null,
          motion_blur:Number(ADV_CFG.motion_blur||0),depth_stream:ADV_CFG.depth_stream,
          auto_compile:$('#iterAutoCompile').checked,use_llm:true,async_mode:true
        })});
        if(resp&&resp.async&&resp.task){
          startDirectorTaskPolling(resp.task, async(r)=>{
            DIFF_DATA=r.diff_from_prev||null;
            if(r.diff_from_prev){DIFF_A=r.diff_from_prev.version_a;DIFF_B=r.diff_from_prev.version_b}
            const mTag=r.mode==='llm_text'?'文本 LLM':'本地规则';
            toast('已生成 '+r.version.version_id+'（'+mTag+' · '+r.elapsed_sec+'s）');
            await render();
          });
        }else{
          DIFF_DATA=resp.diff_from_prev||null;
          if(resp.diff_from_prev){DIFF_A=resp.diff_from_prev.version_a;DIFF_B=resp.diff_from_prev.version_b}
          ACTIVE_DIR_TASK={status:'done',progress:100,step_index:4,elapsed_sec:resp.elapsed_sec||0,phase:'完成'};
          updateTopbarFromTask(ACTIVE_DIR_TASK);
          refreshIterLiveSlot();
          showLiveBanner('新版本 '+resp.version.version_id+' 已生成完成！','耗时 '+resp.elapsed_sec+'s','done',3600);
          await render();
        }
      }catch(e){
        ACTIVE_DIR_TASK={status:'error',progress:0,step_index:1,elapsed_sec:0,error:e.message};
        updateTopbarFromTask(ACTIVE_DIR_TASK);
        refreshIterLiveSlot();
        showLiveBanner('提交优化失败',e.message,'err',4500);
        toast('优化失败：'+e.message,true);
      }
    };
    $('#btnIterRefine').onclick=runRefine;
    refreshIterLiveSlot();
    $('#iterPrompt').onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){e.preventDefault();runRefine()}};
    $('#stage').querySelectorAll('[data-rollback]').forEach(b=>b.onclick=async e=>{
      e.stopPropagation();
      const vid=b.dataset.rollback;
      setBusy('正在回退到 '+vid);
      try{
        await api('/api/iterations/rollback',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({version_id:vid,recompile:true})});
        toast('已回退到 '+vid+' 并重新编译');
        await render();
      }catch(err){toast('回退失败：'+err.message,true)}finally{setBusy('')}
    });
    const dBtn=$('#btnRunDiff');
    if(dBtn)dBtn.onclick=async()=>{
      DIFF_A=$('#diffSelA').value;DIFF_B=$('#diffSelB').value;
      try{
        DIFF_DATA=await api('/api/iterations/diff?a='+encodeURIComponent(DIFF_A)+'&b='+encodeURIComponent(DIFF_B));
        $('#diffOut').innerHTML=renderDiffHtml(DIFF_DATA);
        toast('已生成 '+DIFF_A+' vs '+DIFF_B+' 对比');
      }catch(err){toast('对比失败：'+err.message,true)}
    };
  }
  if(VIEW==='director'&&DIR&&(DIR.shots||[]).length){
    const sh=DIR.shots[DIR_SHOT],seg=sh.segments[DIR_SEG]||sh.segments[0];
    const saveOv=async cidx=>{
      await api('/api/director/override',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
        seg_key:seg.seg_key,candidate_index:cidx,yaw_delta:Number($('#ndYaw').value),
        height_delta:Number($('#ndH').value),fov_delta:Number($('#ndFov').value),
        locked:$('#ndLock').checked,recipe_id:$('#ndRecipe').value||''
      })});
      toast('已保存微调 '+seg.seg_key);await render();
    };
    $('#dirShotSel').onchange=e=>{DIR_SHOT=Number(e.target.value);DIR_SEG=0;render()};
    $('#stage').querySelectorAll('[data-seg]').forEach(b=>b.onclick=()=>{DIR_SEG=Number(b.dataset.seg);render()});
    $('#stage').querySelectorAll('.cand-card').forEach(c=>c.onclick=()=>saveOv(Number(c.dataset.cidx)));
    ['ndYaw','ndH','ndFov'].forEach(id=>{const i=$('#'+id);if(i)i.oninput=()=>{$('#'+id+'V').textContent=i.value+(id==='ndH'?'u':'°')}});
    $('#btnSaveOv').onclick=()=>saveOv((DIR.overrides[seg.seg_key]||{}).candidate_index??seg.selected_candidate_index??0);
    $('#btnRecompile').onclick=async()=>{
      setBusy('重编译 '+sh.shot_id);
      try{const r=await api('/api/director/recompile',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({shot_id:sh.shot_id,preset:'preview',director_style:DIR.director_style||'cinematic'})});toast('重编译完成');await render();const m=$('#dirMsg');if(m)m.innerHTML='可执行：<code>'+esc(r.render_cmd)+'</code>'}finally{setBusy('')}
    };
    const sendFb=async rating=>{await api('/api/director/feedback',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({shot_id:sh.shot_id,rating})});toast(rating==='good'?'已标记好评':'已标记差评');await render()};
    $('#fbGood').onclick=()=>sendFb('good');$('#fbBad').onclick=()=>sendFb('bad');
  }
  if(VIEW==='recipes'){
    $('#stage').querySelectorAll('[data-rid]').forEach(c=>c.onclick=()=>{SEL_RECIPE_ID=c.dataset.rid;render()});
    const parseEd=()=>{try{return JSON.parse($('#recEditor').value)}catch(e){throw new Error('JSON 语法错误: '+e.message)}};
    $('#btnValRec').onclick=async()=>{setBusy('BVH 审计中');try{const r=await api('/api/recipes/validate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({recipe:parseEd()})});$('#recAuditOut').textContent=JSON.stringify(r,null,2);toast(r.ok?'审计通过':'未通过审计',!r.ok)}catch(e){$('#recAuditOut').textContent=e.message}finally{setBusy('')}};
    $('#btnSaveRec').onclick=async()=>{try{const r=await api('/api/recipes/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({recipe:parseEd()})});$('#recAuditOut').textContent=JSON.stringify(r,null,2);if(r.ok&&r.recipe){SEL_RECIPE_ID=r.recipe.id;toast('已保存配方');await render()}}catch(e){toast(e.message,true)}};
    const del=$('#btnDelRec');if(del)del.onclick=async()=>{await api('/api/recipes/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:SEL_RECIPE_ID})});SEL_RECIPE_ID='';toast('已删除');await render()};
    const runGen=async save=>{const prompt=$('#recPrompt').value.trim();if(!prompt)return;setBusy('生成配方');try{const r=await api('/api/recipes/design',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt,save})});$('#recGenMsg').textContent='模式：'+r.mode+(r.saved_path?' · '+r.saved_path:'');if(r.recipe){$('#recEditor').value=JSON.stringify(r.recipe,null,2);$('#recAuditOut').textContent=JSON.stringify(r,null,2);if(save){SEL_RECIPE_ID=r.recipe.id;await render()}}toast('配方已生成')}catch(e){toast(e.message,true)}finally{setBusy('')}};
    $('#btnGenRec').onclick=()=>runGen(false);$('#btnGenSaveRec').onclick=()=>runGen(true);
  }
  if(VIEW==='ai_studio'){
    if($('#aiOpenCfg'))$('#aiOpenCfg').onclick=()=>openSettingsModal('ai');
    const runDirect=async apply=>{const brief=$('#briefIn').value.trim();if(!brief)return;setBusy('生成编排');try{const r=await api('/api/ai/direct',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({brief,apply_overrides:apply})});$('#directOut').textContent=JSON.stringify(r,null,2);toast(apply?'已生成并应用':'已生成方案')}catch(e){toast(e.message,true)}finally{setBusy('')}};
    $('#btnDirect').onclick=()=>runDirect(false);$('#btnDirectApply').onclick=()=>runDirect(true);
    $('#btnExplain').onclick=async()=>{setBusy('诊断中');try{const r=await api('/api/ai/explain',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({log_text:$('#logIn').value})});$('#explainOut').textContent=JSON.stringify(r,null,2)}finally{setBusy('')}};
    const ps=$('#proofSel');if(ps)ps.onchange=()=>{const opt=ps.selectedOptions[0];const img=$('#proofThumb');if(img&&opt&&opt.dataset.url)img.src=opt.dataset.url};
    const runVis=async repair=>{setBusy(repair?'审片返修':'审片分析');try{const r=await api('/api/vision/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image_path:ps?ps.value:'',auto_apply:repair,recompile:repair,save_iteration:repair})});$('#visionOut').textContent=JSON.stringify(r,null,2);if(r.version)toast('已生成返修版本 '+r.version.version_id)}finally{setBusy('')}};
    $('#btnVisionRev').onclick=()=>runVis(false);$('#btnVisionRepair').onclick=()=>runVis(true);
    $('#btnExtractRec').onclick=async()=>{const vp=$('#refVideoIn').value.trim();if(!vp)return;setBusy('提取视频节奏');try{const fps=$('#refVideoFps')?Number($('#refVideoFps').value):null;const r=await api('/api/vision/extract-recipe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({video_path:vp,recipe_name:$('#refRecName').value.trim(),save_to_recipes:$('#refSaveChk').checked,fps})});$('#extractOut').textContent=JSON.stringify(r,null,2);toast(r.ok?'配方提取完成':'提取未成功：'+(r.error||''),!r.ok)}catch(e){$('#extractOut').textContent=e.message;toast(e.message,true)}finally{setBusy('')}};
  }
  if(VIEW==='overview'){
    if($('#btnOvNewCreative'))$('#btnOvNewCreative').onclick=()=>{VIEW='creative_presets';render()};
    $('#stage').querySelectorAll('[data-applycp]').forEach(b=>b.onclick=()=>applyCreativePresetToStudio(b.dataset.applycp));
  }
  if(VIEW==='creative_presets'){
    if($('#btnCpOpenApi'))$('#btnCpOpenApi').onclick=()=>openSettingsModal('ai');
    const readCpForm=()=>{
      const persps=[...document.querySelectorAll('.cp-persp')].filter(c=>c.checked).map(c=>c.dataset.pk);
      CP_DRAFT={
        name:($('#cpName')?$('#cpName').value.trim():''),
        id:($('#cpId')?$('#cpId').value.trim():''),
        theme:($('#cpTheme')?$('#cpTheme').value:'电影叙事凝视'),
        variant:($('#cpVariant')?$('#cpVariant').value:'cinema_30s'),
        director_style:($('#cpStyle')?$('#cpStyle').value:'narrative_story'),
        min_kills:Number($('#cpMinKills')?$('#cpMinKills').value:2)||2,
        min_duration_sec:Number($('#cpMinDur')?$('#cpMinDur').value:30)||0,
        min_closeup_ratio:Number($('#cpCloseup')?$('#cpCloseup').value:0.6)||0.6,
        max_far_panoramic_ratio:Number($('#cpFarMax')?$('#cpFarMax').value:0.16)||0.16,
        required_perspectives:persps,
        allow_native_pov:Boolean($('#cpAllowPov')&&$('#cpAllowPov').checked),
        require_dual_on_first_and_last_kill:Boolean($('#cpDualFL')&&$('#cpDualFL').checked),
        include_static_pure:Boolean($('#cpStaticPure')&&$('#cpStaticPure').checked),
        include_victim_pure:Boolean($('#cpVictimPure')&&$('#cpVictimPure').checked),
        rhythm_keywords:($('#cpKeywords')?$('#cpKeywords').value.trim():''),
        avoid_rules:($('#cpAvoid')?$('#cpAvoid').value.trim():''),
        slowmo_hint:($('#cpSlowmo')?$('#cpSlowmo').value.trim():''),
        description:($('#cpDesc')?$('#cpDesc').value.trim():''),
        source_video:($('#cpVideoPath')?$('#cpVideoPath').value.trim():'')
      };
      return CP_DRAFT;
    };
    const syncDraftFromPreset=p=>{
      if(!p)return;
      CP_DRAFT={
        name:p.name||'',id:p.id||'',theme:p.theme||'电影叙事凝视',variant:p.variant||'cinema_30s',
        director_style:p.director_style||'narrative_story',min_kills:p.min_kills??2,min_duration_sec:p.min_duration_sec??30,
        min_closeup_ratio:p.min_closeup_ratio??0.6,max_far_panoramic_ratio:p.max_far_panoramic_ratio??0.16,
        required_perspectives:Array.isArray(p.required_perspectives)?p.required_perspectives:['static','over_shoulder'],
        allow_native_pov:Boolean(p.allow_native_pov),require_dual_on_first_and_last_kill:Boolean(p.require_dual_on_first_and_last_kill),
        include_static_pure:Boolean(p.include_static_pure),include_victim_pure:Boolean(p.include_victim_pure),
        rhythm_keywords:Array.isArray(p.rhythm_keywords)?p.rhythm_keywords.join(', '):(p.rhythm_keywords||''),
        avoid_rules:Array.isArray(p.avoid_rules)?p.avoid_rules.join(', '):(p.avoid_rules||''),
        slowmo_hint:p.slowmo_hint||'',description:p.description||'',source_video:p.source_video||''
      };
    };
    if($('#btnCpPickVideo'))$('#btnCpPickVideo').onclick=()=>$('#cpVideoFile').click();
    if($('#cpVideoFile'))$('#cpVideoFile').onchange=async()=>{
      const f=$('#cpVideoFile').files&&$('#cpVideoFile').files[0];if(!f)return;
      setBusy('正在上传参考视频 '+f.name);
      try{
        const up=await api('/api/creative-presets/upload-video?filename='+encodeURIComponent(f.name),{
          method:'POST',headers:{'Content-Type':'application/octet-stream','X-Filename':encodeURIComponent(f.name)},body:f
        });
        if($('#cpVideoPath'))$('#cpVideoPath').value=up.video_path;
        CP_DRAFT.source_video=up.video_path;
        if($('#cpVideoMsg'))$('#cpVideoMsg').textContent='已上传参考视频：'+up.filename+'（'+up.size_mb+' MB），可直接点击「多模态扒谱 + AI 填表」。';
        toast('参考视频上传成功');
      }catch(e){toast('上传失败：'+e.message,true)}finally{setBusy('')}
    };
    if($('#btnCpFromVideo'))$('#btnCpFromVideo').onclick=async()=>{
      const qa=readCpForm();
      if(!qa.source_video){toast('请先上传或填入参考视频路径 / 直链 URL',true);return}
      setBusy('Stage 1 多模态扒谱 → Stage 2 文本 LLM 编排中');
      try{
        const fps=Number($('#cpVideoFps')?$('#cpVideoFps').value:2)||2;
        const r=await api('/api/creative-presets/from-video',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({video_path:qa.source_video,qa,fps,use_vision:true,use_llm:true})});
        CP_AI_RES=r;
        if(r.preset)syncDraftFromPreset(r.preset);
        toast('参考视频扒谱与 AI 编排完成');
        await render();
      }catch(e){toast('视频扒谱失败：'+e.message,true)}finally{setBusy('')}
    };
    if($('#btnCpAiRefine'))$('#btnCpAiRefine').onclick=async()=>{
      const qa=readCpForm();
      setBusy('正在生成标准 JSON 并执行 AI 纠错编排');
      try{
        const r=await api('/api/creative-presets/ai-refine',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({qa,use_llm:true})});
        CP_AI_RES=r;
        if(r.preset)syncDraftFromPreset(r.preset);
        toast('AI 编排与纠错完成（共 '+(r.corrections||[]).length+' 条修正）');
        await render();
      }catch(e){toast('AI 编排失败：'+e.message,true)}finally{setBusy('')}
    };
    const saveCp=async applyAfter=>{
      readCpForm();
      let obj;
      try{obj=JSON.parse($('#cpJsonEditor').value)}catch(e){toast('JSON 语法有误：'+e.message,true);return}
      setBusy('正在保存自定义创意导演预设');
      try{
        const r=await api('/api/creative-presets/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({preset:obj})});
        CREATIVE_CAT=r.creative_presets||CREATIVE_CAT;
        toast('已保存创意导演预设：'+r.preset.name);
        if(applyAfter){applyCreativePresetToStudio(r.preset.id)}else{await render()}
      }catch(e){toast('保存失败：'+e.message,true)}finally{setBusy('')}
    };
    if($('#btnCpSave'))$('#btnCpSave').onclick=()=>saveCp(false);
    if($('#btnCpSaveApply'))$('#btnCpSaveApply').onclick=()=>saveCp(true);
    $('#stage').querySelectorAll('[data-cpapply]').forEach(b=>b.onclick=()=>applyCreativePresetToStudio(b.dataset.cpapply));
    $('#stage').querySelectorAll('[data-cpload]').forEach(b=>b.onclick=()=>{
      const p=CREATIVE_CAT.find(x=>x.id===b.dataset.cpload);
      if(p){syncDraftFromPreset(p);CP_AI_RES={mode:'loaded',ai_summary:'已载入预设「'+p.name+'」到表单，可修改后重新 AI 纠错并另存为新预设。',corrections:[],preset:p};render()}
    });
    $('#stage').querySelectorAll('[data-cpdel]').forEach(b=>b.onclick=async()=>{
      try{
        const r=await api('/api/creative-presets/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:b.dataset.cpdel})});
        CREATIVE_CAT=r.creative_presets||CREATIVE_CAT;
        toast('已删除自定义预设：'+b.dataset.cpdel);
        await render();
      }catch(e){toast('删除失败：'+e.message,true)}
    });
  }
  if(VIEW==='prefs'){
    const pairs=[
      ['pfFraming','pfFramingNum',10,24],
      ['pfDual','pfDualNum',5,18],
      ['pfSmooth','pfSmoothNum',5,16],
      ['pfCloseup','pfCloseupNum',-0.08,0.08],
      ['pfFov','pfFovNum',-10,10]
    ];
    pairs.forEach(([rid,nid,mn,mx])=>{
      const rEl=$('#'+rid), nEl=$('#'+nid);
      if(!rEl||!nEl)return;
      rEl.oninput=()=>{nEl.value=rEl.value};
      nEl.oninput=()=>{
        const v=parseFloat(nEl.value);
        if(Number.isFinite(v)){rEl.value=String(Math.max(mn,Math.min(mx,v)))}
      };
      nEl.onchange=()=>{
        let v=parseFloat(nEl.value);
        if(!Number.isFinite(v))v=parseFloat(rEl.value);
        v=Math.max(mn,Math.min(mx,v));
        nEl.value=String(v);rEl.value=String(v);
      };
    });
    $('#btnFitPrefs').onclick=async()=>{await api('/api/prefs/fit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enable:true})});toast('已拟合权重');await render()};
    $('#btnSavePrefs').onclick=async()=>{
      const numOf=(nid,rid,mn,mx)=>{
        const raw=parseFloat(($('#'+nid)&&$('#'+nid).value)||($('#'+rid)&&$('#'+rid).value)||'0');
        return Number.isFinite(raw)?Math.max(mn,Math.min(mx,raw)):0;
      };
      await api('/api/prefs/update',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:$('#prefEnable').checked,manual_overrides:{
        w_framing:numOf('pfFramingNum','pfFraming',10,24),
        w_dual:numOf('pfDualNum','pfDual',5,18),
        w_smooth:numOf('pfSmoothNum','pfSmooth',5,16),
        closeup_bias:numOf('pfCloseupNum','pfCloseup',-0.08,0.08),
        fov_bias:numOf('pfFovNum','pfFov',-10,10)
      }})});
      toast('已保存权重配置');await render();
    };
    $('#btnResetPrefs').onclick=async()=>{await api('/api/prefs/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({keep_events:false})});toast('已重置');await render()};
  }
  if(VIEW==='camera'){
    if($('#btnCamToCreative'))$('#btnCamToCreative').onclick=()=>{VIEW='creative_presets';render()};
    $('#stage').querySelectorAll('[data-usevar]').forEach(b=>b.onclick=()=>{
      ADV_CFG.variant=b.dataset.usevar;
      const found=getVariantItems().find(x=>x.id===ADV_CFG.variant);
      if(found&&found.director_style)ADV_CFG.director_style=found.director_style;
      VIEW='studio';
      render().then(()=>toast('已将当前多机位变体设为：'+ADV_CFG.variant));
    });
    $('#stage').querySelectorAll('[data-delvar]').forEach(b=>b.onclick=async()=>{
      try{
        const r=await api('/api/variants/custom/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:b.dataset.delvar})});
        VARIANTS_CAT=r.variants||VARIANTS_CAT;
        toast('已删除自定义机位方案：'+b.dataset.delvar);
        await render();
      }catch(e){toast('删除失败：'+e.message,true)}
    });
    const saveVar=async applyAfter=>{
      VAR_DRAFT={
        name:($('#varName')?$('#varName').value.trim():''),
        id:($('#varId')?$('#varId').value.trim():''),
        short_note:($('#varNote')?$('#varNote').value.trim():''),
        establish:($('#varEst')?$('#varEst').value:'map_fixed_panorama'),
        action:($('#varAct')?$('#varAct').value:'over_shoulder'),
        reaction:($('#varRea')?$('#varRea').value:'death_eye'),
        framing_pref:($('#varFraming')?$('#varFraming').value:'closeup'),
        rhythm_pref:($('#varRhythm')?$('#varRhythm').value:'balanced'),
        director_style:($('#varDStyle')?$('#varDStyle').value:'narrative_story'),
        min_kills:Number($('#varMinKills')?$('#varMinKills').value:1)||1,
        min_duration_sec:Number($('#varMinDur')?$('#varMinDur').value:0)||0,
        keywords:($('#varKeywords')?$('#varKeywords').value.trim():''),
        require_dual_subject:Boolean($('#varDual')&&$('#varDual').checked),
        allow_native_pov:Boolean($('#varPov')&&$('#varPov').checked)
      };
      if(!VAR_DRAFT.name){toast('请先填写方案中文名',true);return}
      setBusy('正在保存自定义多机位方案');
      try{
        const r=await api('/api/variants/custom/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({variant:VAR_DRAFT})});
        VARIANTS_CAT=r.variants||VARIANTS_CAT;
        const vid=r.variant.id;
        toast('已保存自定义机位方案：'+r.variant.name+'（'+vid+'）');
        if(applyAfter){
          ADV_CFG.variant=vid;
          ADV_CFG.director_style=r.variant.director_style||ADV_CFG.director_style;
          VIEW='studio';
        }
        await render();
      }catch(e){toast('保存失败：'+e.message,true)}finally{setBusy('')}
    };
    if($('#btnSaveCustomVar'))$('#btnSaveCustomVar').onclick=()=>saveVar(false);
    if($('#btnSaveApplyCustomVar'))$('#btnSaveApplyCustomVar').onclick=()=>saveVar(true);
  }
  if(VIEW==='feedback'){
    const syncFbPreview=()=>{
      const pkg=buildFeedbackPayload();
      if($('#fbPrevSubj'))$('#fbPrevSubj').textContent=pkg.subject;
      if($('#fbPrevBody'))$('#fbPrevBody').textContent=pkg.body;
    };
    $('#stage').querySelectorAll('[data-fbcat]').forEach(b=>b.onclick=()=>{FB_STATE.category=b.dataset.fbcat;render()});
    if($('#fbScene'))$('#fbScene').onchange=e=>{FB_STATE.scene=e.target.value;syncFbPreview()};
    if($('#fbContact'))$('#fbContact').oninput=e=>{FB_STATE.contact=e.target.value;syncFbPreview()};
    if($('#fbTitle'))$('#fbTitle').oninput=e=>{FB_STATE.title=e.target.value;syncFbPreview()};
    if($('#fbDesc'))$('#fbDesc').oninput=e=>{FB_STATE.desc=e.target.value;syncFbPreview()};
    if($('#fbExpect'))$('#fbExpect').oninput=e=>{FB_STATE.expect=e.target.value;syncFbPreview()};
    if($('#fbIncDiag'))$('#fbIncDiag').onchange=e=>{FB_STATE.include_diag=e.target.checked;syncFbPreview()};
    if($('#btnFbCopyEmail'))$('#btnFbCopyEmail').onclick=async()=>{
      try{await navigator.clipboard.writeText(AUTHOR_EMAIL);toast('已复制作者邮箱：'+AUTHOR_EMAIL)}catch{toast(AUTHOR_EMAIL)}
    };
    if($('#btnFbMailto'))$('#btnFbMailto').onclick=()=>{
      const pkg=buildFeedbackPayload();
      const href=`mailto:${AUTHOR_EMAIL}?subject=${encodeURIComponent(pkg.subject)}&body=${encodeURIComponent(pkg.body)}`;
      window.location.href=href;
      showLiveBanner('已唤起本机邮箱撰写反馈！','收件人 '+AUTHOR_EMAIL+' 与正文已自动填好；若未装本地邮件客户端，可直接点「Gmail 网页版一键撰写」。','done',4200);
    };
    if($('#btnFbGmail'))$('#btnFbGmail').onclick=()=>{
      const pkg=buildFeedbackPayload();
      const url=`https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(AUTHOR_EMAIL)}&su=${encodeURIComponent(pkg.subject)}&body=${encodeURIComponent(pkg.body)}`;
      window.open(url,'_blank','noopener');
      showLiveBanner('已在新标签页打开 Gmail 撰写窗口','收件人、主题与脱敏诊断正文已自动填入，点发送即可直达作者！','done',4200);
    };
    if($('#btnFbCopyAll'))$('#btnFbCopyAll').onclick=async()=>{
      const pkg=buildFeedbackPayload();
      const full=`收件人: ${AUTHOR_EMAIL}\n主题: ${pkg.subject}\n\n${pkg.body}`;
      try{await navigator.clipboard.writeText(full);toast('已复制完整反馈内容，可直接粘贴发送！')}catch{toast('复制失败，请手动选中预览正文',true)}
    };
    if($('#btnFbDownloadDiag'))$('#btnFbDownloadDiag').onclick=()=>{
      const blob=new Blob([JSON.stringify(buildSanitizedDiag(),null,2)],{type:'application/json'});
      const a=document.createElement('a');
      a.href=URL.createObjectURL(blob);
      a.download=`cs2cam_diag_${FB_STATE.ticket_id}.json`;
      a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),1500);
      toast('已下载脱敏环境诊断 JSON');
    };
  }
  if(VIEW==='settings'){
    bindAiSettingsEvents('pg',async()=>{await render()});
    bindEnvSettingsEvents('pg');
  }
}

async function showShot(id){
  const d=await api('/api/shot/'+encodeURIComponent(id));
  const cams=(d.cameras||[]).map(c=>`<span class="pill">${esc(c.role)} · ${esc(c.template)}</span>`).join(' → ');
  let h=`<div class="stage-inner"><div class="panel"><h2>${esc(d.id)} · ${esc(d.desc||'')}</h2>
    <div class="stats"><div class="stat"><div class="k">得分</div><div class="v">${esc(d.score)}</div></div><div class="stat"><div class="k">时长</div><div class="v">${esc(d.duration)}s</div></div><div class="stat"><div class="k">回合</div><div class="v">${esc(d.round)}</div></div><div class="stat"><div class="k">选手</div><div class="v" style="font-size:16px">${esc(d.player)}</div></div></div>
    <div class="kv"><span>机位分段</span><span>${cams||`<span class="pill">${esc(d.template)}</span>`}</span></div>
    <div class="kv"><span>时间</span><span>${esc(d.start_time)}s → ${esc(d.end_time)}s</span></div></div>`;
  if(d.clip)h+=`<div class="panel"><div class="row-between" style="margin-bottom:8px"><h3 style="margin:0">成片预览</h3><button type="button" class="act" data-openfolder="${esc(d.clip)}">${ico('folderOpen',14)} 打开视频所在文件夹</button></div><video controls preload="metadata" src="/media/${esc(d.clip)}"></video></div>`;
  h+=`<div class="panel"><h3>击杀明细</h3>${table(d.kills||[],[['tick',r=>esc(r.tick)],['武器',r=>`<b>${esc(r.weapon)}</b>`],['受害者',r=>esc(r.victim_name)],['爆头',r=>r.headshot?'<span class="pill ok">是</span>':'否'],['评分',r=>esc(r.score)]])}</div>`;
  h+=`<div class="row"><button class="ink" onclick="VIEW='studio';render()">← 回一键出片台</button><button class="sec" onclick="VIEW='highlights';render()">回高光列表</button><button class="sec" onclick="VIEW='director';render()">进入导演构图台</button></div></div>`;
  $('#stage').innerHTML=h;$('#pageTitle').textContent='镜头 '+d.id;
  bindFolderButtons($('#stage'));
}

async function send(){
  const inp=$('#q');const q=inp.value.trim();if(!q)return;inp.value='';
  add('user',q);
  try{const r=await api('/api/agent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,use_llm:$('#chatUseLlm').checked})});add('bot',r.answer+(r.mode==='llm_text'?' [DSH/Tier 1]':''))}
  catch(e){add('bot','请求失败：'+e.message)}
}
function add(kind,text){const m=el(`<div class="msg ${kind==='user'?'user':'bot'}">${esc(text)}</div>`);$('#msgs').appendChild(m);$('#msgs').scrollTop=1e9}

$('#demoSel').onchange=async e=>{
  await api('/api/demo/select',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({demo_name:e.target.value})});
  DIR_SHOT=0;DIR_SEG=0;PRV_SHOT=0;PRV_SEG=0;PRV_CLIP=0;SEL_SHOTS=new Set();DIFF_DATA=null;LAST_CLIP_REVIEW=null;ROUNDS_SUMMARY=null;FR_SELECTED_ROUND=null;FR_SELECTED_PLAYER=null;FR_PAGE_IDX=0;LAST_PROOF_REVIEW=null;
  await loadBase();await render();toast('已切换 Demo：'+e.target.value);
};
$('#btnToggleChat').onclick=()=>$('#shell').classList.toggle('chat-collapsed');
if($('#btnTopOpenOutFolder'))$('#btnTopOpenOutFolder').onclick=()=>openOutputFolder({});
$('#btnOpenSettingsModal').onclick=()=>openSettingsModal('ai');
$('#btnOpenPersonalize').onclick=()=>openPersonalizeDrawer();
if($('#btnToggleLang'))$('#btnToggleLang').onclick=()=>toggleUiLanguage();
$('#workStatus').onclick=()=>{if(ACTIVE_DIR_TASK&&ACTIVE_DIR_TASK.status==='running'){const el=$('#secIter');if(el)el.scrollIntoView({behavior:'smooth',block:'start'})}};
if($('#btnRailPersonalize'))$('#btnRailPersonalize').onclick=()=>openPersonalizeDrawer();
$('#btnClosePersonalize').onclick=closePersonalizeDrawer;
$('#personalizeDrawer').onclick=e=>{if(e.target===$('#personalizeDrawer'))closePersonalizeDrawer()};
$('#btnSavePersonalize').onclick=()=>saveUiPrefsServer(true);
$('#btnResetPersonalize').onclick=async()=>{const r=await api('/api/ui/prefs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({reset:true})});if(r&&r.prefs)applyUiPrefs(r.prefs,true);renderPersonalizeDrawerBody();toast('已恢复默认外观并保存到本地配置')};
$('#tierBadge').onclick=()=>openSettingsModal('ai');
$('#btnCloseSettingsModal').onclick=closeSettingsModal;
$('#mTabAi').onclick=()=>{MODAL_TAB='ai';renderSettingsModalBody()};
$('#mTabEnv').onclick=()=>{MODAL_TAB='env';renderSettingsModalBody()};
$('#settingsModal').onclick=e=>{if(e.target===$('#settingsModal'))closeSettingsModal()};
$('#btnCloseRenderModal').onclick=closeRenderModal;
$('#btnRefreshPreflight').onclick=()=>refreshRenderPreflight($('#rmPreset')?$('#rmPreset').value:(ADV_CFG.preset||'master'));
$('#renderModal').onclick=e=>{if(e.target===$('#renderModal'))closeRenderModal()};
window.addEventListener('keydown',e=>{
  if(e.key==='Escape'){
    if($('#renderModal').classList.contains('open'))closeRenderModal();
    else if($('#settingsModal').classList.contains('open'))closeSettingsModal();
    else if($('#personalizeDrawer').classList.contains('open'))closePersonalizeDrawer();
  }
});
document.querySelectorAll('#mainNav button').forEach(b=>b.onclick=async()=>{VIEW=b.dataset.view;await render()});
document.querySelectorAll('.chips button').forEach(b=>b.onclick=()=>{$('#q').value=b.textContent;send()});
$('#send').onclick=send;
$('#q').addEventListener('keydown',e=>{if(e.key==='Enter')send()});
window.addEventListener('resize',()=>{if(VIEW==='studio'&&PREVIEW_TAB==='radar')drawPreviewCanvas()});
(async()=>{try{await loadUiPrefsServer();await loadBase();await render();const act=await api('/api/tasks/active').catch(()=>null);if(act&&act.active&&act.active.status==='running'){startDirectorTaskPolling(act.active,async()=>{await loadBase();await render()})}}catch(e){$('#stage').innerHTML='<div class="stage-inner"><div class="panel">加载失败：'+esc(e.message)+'</div></div>'}})();</script>
</body>
</html>
"""
