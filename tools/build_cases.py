"""시공사례 페이지 생성기.

사진을 누르면 img/cases/z/<사진이름>.webp (가로 1600px 큰 사진)이 열린다. 없으면 페이지 사진을 그대로 크게 보여준다.

cases/cases.json 을 읽어서 아래를 만든다.
- cases/<slug>.html : 현장별 상세 페이지
- cases/index.html  : 전체 시공사례 목록
- index.html 의 <!-- cases:start --> ~ <!-- cases:end --> 사이 : 메인 카드
- sitemap.xml 의 시공사례 주소

실행: python tools/card_thumbs.py && python tools/build_cases.py
"""
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://bounwin.co.kr"
BLOG = "https://blog.naver.com/bounwin"
KAKAO = "https://open.kakao.com/o/sxc6RfOi"
MAIN_LIMIT = 12
MAIN_LIMIT_M = 10  # 모바일
REGIONS = ["서울", "고양", "김포", "파주", "인천", "의정부", "구리", "하남", "경기"]

e = html.escape


def page_url(c):
    return f"{SITE}/cases/{c['slug']}.html"


def has_before(c):
    return any(s["before"] for s in c["spaces"])


def space_names(c):
    out = []
    for s in c["spaces"]:
        if s["title"] not in out:
            out.append(s["title"])
    return out


def logo(brand, prefix=""):
    """브랜드는 글자 대신 로고 이미지로."""
    if brand.startswith("LX"):
        return f'<img class="cblogo" src="{prefix}img/lx-zin-logo.png" width="73" height="14" alt="LX Z:IN">'
    return f'<img class="cblogo" src="{prefix}img/kcc-logo.png" width="43" height="24" alt="KCC">'


def pic(src, w, h, alt, lazy=True, prefix="", zoom=False):
    z = f' data-zoom="{prefix}img/cases/z/{src.rsplit("/", 1)[-1]}.webp"' if zoom else ""
    return (f'<picture><source type="image/webp" srcset="{prefix}{src}.webp">'
            f'<img src="{prefix}{src}.jpg" width="{w}" height="{h}" loading="{"lazy" if lazy else "eager"}" alt="{e(alt)}"{z}></picture>')


def land(w, h):
    return w > h


def thumb(c, prefix=""):
    """카드 썸네일: 배지를 잘라낸 사진(tools/card_thumbs.py)을 쓴다. 전후가 있으면 반반, 없으면 시공 후 한 장."""
    t = c["thumb"]
    a = pic(t["after"], t["after_w"], t["after_h"], c["name"] + " 시공 후", prefix=prefix)
    if t.get("before"):
        b = pic(t["before"], t["before_w"], t["before_h"], c["name"] + " 시공 전", prefix=prefix)
        return (f'<div class="cth"><div>{b}<span>BEFORE</span></div>'
                f'<div>{a}<span class="a">AFTER</span></div></div>')
    return f'<div class="cth one"><div>{a}<span class="a">AFTER</span></div></div>'


def card(c, prefix, href, hidden=False):
    hid = ' hidden' if hidden else ''
    q = " ".join([c["name"], c["loc"], c["brand"]] + c["tags"] + space_names(c))
    return (f'<a class="ccard" href="{href}" data-region="{e(c["region"])}" data-q="{e(q)}"{hid}>{thumb(c, prefix)}'
            f'<div class="cbody"><small>{e(c["loc"])}{logo(c["brand"], prefix)}</small><b>{e(c["name"])}</b>'
            f'<span>공간 {len(space_names(c))}곳 · {"시공 전후" if has_before(c) else "시공 후"} 사진</span><em>자세히 보기 ›</em></div></a>')


def chips(cases):
    regs = REGIONS + sorted({c["region"] for c in cases} - set(REGIONS))
    counts = {r: sum(1 for c in cases if c["region"] == r) for r in regs}
    out = [f'<button type="button" class="chip" data-region="" aria-pressed="true">전체 <small>{len(cases)}</small></button>']
    for r in regs:
        if counts[r]:
            out.append(f'<button type="button" class="chip" data-region="{r}" aria-pressed="false">{r} <small>{counts[r]}</small></button>')
    return '<div class="chips" role="group" aria-label="지역 선택">' + "".join(out) + "</div>"


FILTER_JS = """<script>
(function(){var box=document.currentScript.parentNode,lim=+box.getAttribute('data-limit')||0,limM=+box.getAttribute('data-limit-m')||lim,
q=box.querySelector('.csearch input'),em=box.querySelector('.cempty'),r='';
function go(){var n=0,L=matchMedia('(max-width:640px)').matches?limM:lim,w=q?q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean):[];
box.querySelectorAll('.ccard').forEach(function(c){var t=(c.getAttribute('data-q')||'').toLowerCase(),ok=(!r||c.getAttribute('data-region')===r)&&w.every(function(x){return t.indexOf(x)>=0});if(ok)n++;c.hidden=!ok||(L&&n>L)});
if(em)em.hidden=n>0;var a=box.querySelector('.call');if(a){a.href='cases/'+(r?'#'+encodeURIComponent(r):'')}}
box.querySelectorAll('.chip').forEach(function(b){b.addEventListener('click',function(){r=b.getAttribute('data-region');
box.querySelectorAll('.chip').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});go()});});
if(q){q.addEventListener('input',go);q.form.addEventListener('submit',function(ev){ev.preventDefault();go();q.blur()})}
if(!lim&&location.hash){var h=decodeURIComponent(location.hash.slice(1)),t=box.querySelector('.chip[data-region="'+h+'"]');if(t)t.click()}else go()})();
</script>"""


def tnav(is_list):
    home = '<a href="../"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11.5 12 4l9 7.5M5.5 10v10h13V10"/></svg><span class="d">홈으로</span><span class="m">홈</span></a>'
    return home if is_list else home + '<a class="go" href="./"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/></svg><span class="d">시공사례 목록</span><span class="m">사례 목록</span></a>'


def head(title, desc, url, image, prefix, og_type="website", ld=None, is_list=False):
    ld_tag = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n' if ld else ""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="보운창호">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="og:locale" content="ko_KR">
<link rel="icon" href="{prefix}favicon.ico" sizes="48x48 96x96 144x144">
<link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="case.css">
{ld_tag}</head>
<body>
<header class="top"><div class="wrap">
  <a class="logo" href="../" aria-label="보운창호 홈으로"><img src="../img/kcc-logo.png" srcset="../img/kcc-logo@2x.png 2x" width="72" height="40" alt="KCC"><img class="lx" src="../img/lx-zin-logo.png" srcset="../img/lx-zin-logo@2x.png 2x" width="111" height="22" alt="LX Z:IN"><i class="sep" aria-hidden="true"></i><span class="txt">보운창호</span></a>
  <nav class="tnav" aria-label="이동">{tnav(is_list)}</nav>
</div></header>
"""


ZOOM = r"""<dialog class="zoom" aria-label="사진 크게 보기"><div class="ztrack"></div><p class="zcap"></p>
<button type="button" class="zbtn zclose" aria-label="닫기">×</button><button type="button" class="zbtn zprev" aria-label="이전 사진">‹</button><button type="button" class="zbtn znext" aria-label="다음 사진">›</button></dialog>
<script>
(function(){var d=document.querySelector('.zoom'),tr=d.querySelector('.ztrack'),cap=d.querySelector('.zcap'),
pics=[].slice.call(document.querySelectorAll('.shots img')),n=pics.length,cur=0;
pics.forEach(function(p){var f=p.closest('figure'),b=f.querySelector('b'),t=f.classList.contains('pair')?(p.alt.indexOf('시공 전')>-1?'시공 전':'시공 후'):'',
s=document.createElement('div'),im=document.createElement('img');s.className='zs';im.alt=p.alt;
im.dataset.src=p.getAttribute('data-zoom')||p.currentSrc||p.src;im.dataset.fb=p.src;
im.onerror=function(){if(im.src!==im.dataset.fb)im.src=im.dataset.fb};
im.dataset.cap=(b?b.textContent:'')+(t?' · '+t:'');s.appendChild(im);tr.appendChild(s);
p.style.cursor='zoom-in';p.addEventListener('click',function(){open(pics.indexOf(p))})});
var ims=tr.querySelectorAll('img');
function load(i){if(i>=0&&i<n&&!ims[i].src)ims[i].src=ims[i].dataset.src}
function show(i){cur=i;load(i-1);load(i);load(i+1);cap.textContent=(i+1)+' / '+n+'  '+ims[i].dataset.cap}
function go(i){i=Math.max(0,Math.min(n-1,i));tr.scrollTo({left:i*tr.clientWidth,behavior:'smooth'})}
function open(i){d.showModal();tr.style.scrollBehavior='auto';tr.scrollLeft=i*tr.clientWidth;tr.style.scrollBehavior='';show(i)}
var tm;tr.addEventListener('scroll',function(){clearTimeout(tm);tm=setTimeout(function(){var i=Math.round(tr.scrollLeft/tr.clientWidth);if(i!==cur)show(i)},60)});
d.querySelector('.zprev').onclick=function(){go(cur-1)};d.querySelector('.znext').onclick=function(){go(cur+1)};
d.querySelector('.zclose').onclick=function(){d.close()};
tr.addEventListener('click',function(e){if(e.target.tagName!=='IMG')d.close()});
d.addEventListener('keydown',function(e){if(e.key==='ArrowLeft')go(cur-1);if(e.key==='ArrowRight')go(cur+1)});})();
</script>
"""

FOOT = """<footer><div class="wrap">주식회사 보운창호 · 경기도 고양시 일산동구 지영로 201 · 010-3018-3039</div></footer>
</body>
</html>
"""


def detail(c, cases):
    n = c["name"]
    names = space_names(c)
    both = has_before(c)
    where = c["addr"] or c["loc"]
    size = f" {c['size']}" if c["size"] else ""
    kind = "시공 전후" if both else "시공 후"
    title = f"{n} 샤시교체 시공사례 | {c['loc']}{size} | 보운창호"
    desc = f"{where} {n}{size} 샤시교체 시공사례. {c['brand']} {', '.join(names[:4])} 등 {len(names)}곳 {kind} 사진과 모델·유리 사양. 보운창호 010-3018-3039"
    first = c["spaces"][0]["after"]
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": f"{n} 샤시교체 시공사례",
         "image": [f"{SITE}/{first}.jpg"], "author": {"@type": "Organization", "name": "주식회사 보운창호", "url": SITE + "/"},
         "publisher": {"@type": "Organization", "name": "주식회사 보운창호"}, "about": f"{where} {n}{size} 샤시교체", "mainEntityOfPage": page_url(c)},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "시공사례", "item": SITE + "/cases/"},
            {"@type": "ListItem", "position": 3, "name": n, "item": page_url(c)}]},
    ]
    shots = []
    for i, s in enumerate(c["spaces"]):
        model = (s["product"] or "").split(" · ")[0]
        alt_tail = f", {model}" if model else ""
        cap = f'<figcaption><b>{e(s["title"])}</b>{"<span>" + e(s["product"]) + "</span>" if s["product"] else ""}</figcaption>'
        # 규칙: 사진은 자르지 않는다. 틀은 사진 비율 그대로(가로는 가로, 세로는 세로).
        if s["before"]:
            both_land = land(s["bw"], s["bh"]) and land(s["w"], s["h"])
            shots.append(
                # 전후 사진 높이가 같도록 비율대로 칸 너비를 나눈다 (사진에 BEFORE/AFTER 배지가 이미 있음)
                f'<figure class="shot pair{" land" if both_land else ""}"><div class="ba" style="grid-template-columns:{s["bw"] / s["bh"]:.3f}fr {s["w"] / s["h"]:.3f}fr">'
                f'<div class="ph">{pic(s["before"], s["bw"], s["bh"], f"{n} {s["title"]} 시공 전", i > 0, "../", True)}</div>'
                f'<div class="ph">{pic(s["after"], s["w"], s["h"], f"{n} {s["title"]} 샤시교체 시공 후{alt_tail}", i > 0, "../", True)}</div>'
                f'</div>{cap}</figure>')
        else:
            shots.append(
                f'<figure class="shot{" land" if land(s["w"], s["h"]) else ""}"><div class="ph">{pic(s["after"], s["w"], s["h"], f"{n} {s["title"]} 샤시교체 시공 후{alt_tail}", i > 0, "../", True)}</div>{cap}</figure>')
    meta = "".join(f"<li>{e(x)}</li>" for x in ([c["size"]] if c["size"] else []) + [f"시공 공간 {len(names)}곳"])
    same = [o for o in cases if o is not c and o["region"] == c["region"]]
    rest = [o for o in cases if o is not c and o["region"] != c["region"]]
    rel = (same + rest)[:3]
    rel_title = f"{c['region']} 지역 다른 시공사례" if len(same) >= len(rel) else "다른 시공사례"
    tags = f'<ul class="meta tags">{"".join(f"<li>{e(t)}</li>" for t in c["tags"])}</ul>' if c["tags"] else ""
    body = f"""<main class="wrap">
  <nav class="crumb" aria-label="현재 위치"><a href="../">홈</a> › <a href="./">시공사례</a> › <a href="./#{e(c['region'])}">{e(c['region'])}</a></nav>
  <p class="eyebrow">{e(c['loc'])}{logo(c['brand'], '../')}</p>
  <h1>{e(n)} 샤시교체</h1>
  <ul class="meta">{meta}</ul>
  <p class="intro">{e(where)} {e(n)}{e(size)}{e(c.get('unit', ' 세대'))}의 {e(c['brand'])} 샤시교체 현장입니다. <br class="m-br">공간별 {kind} 사진과 사용한 모델, 유리 사양을 정리했습니다.</p>
  <div class="shots{' pairs' if both else ''}">{''.join(shots)}</div>
  {tags}
  <div class="cta">
    <a class="c-blog" href="{BLOG}" target="_blank" rel="noopener">블로그에서 시공 과정 자세히 보기 ›</a>
    <a class="c-kakao" href="{KAKAO}" target="_blank" rel="noopener">카카오톡 상담</a>
    <a class="c-tel" href="tel:01030183039">전화 상담 010-3018-3039</a>
  </div>
  <section class="rel"><h2>{rel_title}</h2><div class="cgrid three">{''.join(card(o, '../', o['slug'] + '.html') for o in rel)}</div></section>
</main>
"""
    return head(title, desc, page_url(c), f"{SITE}/{first}.jpg", "../", "article", ld) + body + ZOOM + FOOT


def listing(cases):
    title = "시공사례 | 서울·고양·김포 샤시교체 현장 | 보운창호"
    desc = f"보운창호가 직접 시공한 샤시교체 현장 {len(cases)}곳. 지역별로 단지를 골라 공간별 시공 사진과 KCC·LX 모델, 유리 사양을 볼 수 있습니다."
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "보운창호 시공사례", "url": SITE + "/cases/",
          "hasPart": [{"@type": "Article", "headline": f"{c['name']} 샤시교체 시공사례", "url": page_url(c)} for c in cases]}
    body = f"""<main class="wrap">
  <nav class="crumb" aria-label="현재 위치"><a href="../">홈</a> › 시공사례</nav>
  <h1>시공사례</h1>
  <p class="intro">보운창호가 직접 시공한 현장 사진입니다.<br>지역을 선택하거나 검색을 하시면 시공 사진을 볼 수 있습니다.</p>
  <div class="cfilter" data-limit="0"><form class="csearch" role="search"><label><span class="sr">시공사례 검색</span><input type="search" placeholder="단지명, 동네, 모델명으로 검색" autocomplete="off" enterkeyhint="search"></label><button type="submit" aria-label="검색"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4"/></svg></button></form>{chips(cases)}<div class="cgrid">{''.join(card(c, '../', c['slug'] + '.html') for c in cases)}</div><p class="cempty" hidden>검색 결과가 없습니다. 다른 단어로 찾아보세요.</p>{FILTER_JS}</div>
  <div class="cta one"><a class="c-blog" href="{BLOG}" target="_blank" rel="noopener">더 많은 시공 사진은 블로그에서 보기 ›</a></div>
</main>
"""
    return head(title, desc, SITE + "/cases/", f"{SITE}/{cases[0]['spaces'][0]['after']}.jpg", "../", "website", ld, is_list=True) + body + FOOT


def main_block(cases):
    # 메인: 전체 현장을 지역별로 (전후 현장 먼저). PC 12개, 모바일 10개까지
    shown = sorted(cases, key=lambda c: not has_before(c))
    cards = "".join(card(c, "", f"cases/{c['slug']}.html", hidden=i >= MAIN_LIMIT) for i, c in enumerate(shown))
    return (f'<!-- cases:start (tools/build_cases.py 가 만드는 부분, 직접 고치지 마세요) -->\n'
            f'      <div class="cfilter" data-limit="{MAIN_LIMIT}" data-limit-m="{MAIN_LIMIT_M}">{chips(shown)}<div class="cgrid">{cards}</div>'
            f'<div class="cmore"><a class="call" href="cases/">시공사례 전체보기 ›</a></div>{FILTER_JS}</div>\n'
            f'      <!-- cases:end -->')


def main():
    cases = json.loads((ROOT / "cases/cases.json").read_text(encoding="utf-8"))
    cases.sort(key=lambda c: not c.get("featured"))
    for c in cases:
        (ROOT / f"cases/{c['slug']}.html").write_text(detail(c, cases), encoding="utf-8", newline="\n")
    (ROOT / "cases/index.html").write_text(listing(cases), encoding="utf-8", newline="\n")

    idx = ROOT / "index.html"
    s = idx.read_text(encoding="utf-8")
    s, n = re.subn(r"<!-- cases:start.*?<!-- cases:end -->", lambda m: main_block(cases), s, flags=re.S)
    if n != 1:
        raise SystemExit("index.html 에 cases:start/end 표시가 없습니다")
    idx.write_text(s, encoding="utf-8", newline="")

    sm = ROOT / "sitemap.xml"
    x = sm.read_text(encoding="utf-8")
    x = re.sub(r"\s*<url><loc>https://bounwin\.co\.kr/cases/[^<]*</loc>.*?</url>", "", x)
    today = date.today().isoformat()
    add = f"  <url><loc>{SITE}/cases/</loc><lastmod>{today}</lastmod></url>\n" + "".join(
        f"  <url><loc>{page_url(c)}</loc><lastmod>{today}</lastmod></url>\n" for c in cases)
    x = x.replace("</urlset>", add + "</urlset>")
    sm.write_text(x, encoding="utf-8", newline="\n")
    print(f"사례 {len(cases)}곳 생성 완료")


if __name__ == "__main__":
    main()
