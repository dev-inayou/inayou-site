#!/usr/bin/env python3
"""하위 페이지 생성기 — data/services.json + data/news.json → 정적 HTML.

  python3 tools/build-pages.py

만드는 페이지: /about/ /b2b/ /b2c/ /neupai/ /news/ /b2b/<서비스>/ /b2c/<서비스>/ 그리고 sitemap.xml 갱신.
생성물은 직접 고치지 말고 data/*.json 이나 이 파일을 고친 뒤 다시 실행한다.
"""
import datetime, html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data" / "services.json").read_text())
NEWS = json.loads((ROOT / "data" / "news.json").read_text())
C, S, DIV = D["company"], D["services"], D["divisions"]
SITE = "https://inayou.io"
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
e = lambda s: html.escape(s or "", quote=True)

LOGO = ('<svg class="logo-mark" viewBox="0 0 40 40" aria-hidden="true" fill="none"><circle cx="15" cy="20" r="10" stroke="var(--b2b)" stroke-width="3"/>'
        '<circle cx="25" cy="20" r="10" stroke="var(--b2c)" stroke-width="3"/><path d="M20 11.34A10 10 0 0 1 20 28.66A10 10 0 0 1 20 11.34Z" fill="var(--ink)"/></svg>')
FAVICON = "/brand/svg/inayou-symbol-color.svg"
NAV = [("/about/", "회사소개"), ("/b2b/", "B2B 사업"), ("/neupai/", "NeuPAI"), ("/b2c/", "B2C 사업"), ("/news/", "새 소식")]
SVC_LABEL = {k: v["name"] for k, v in S.items()} | {"company": "이나유"}


def inquiry_href(kind):
    return "/?inquiry=" + e(kind) + "#contact"


def nav_links(active):
    return "".join(f'<a href="{h}"{" aria-current=\"page\"" if h == active else ""}>{t}</a>' for h, t in NAV)


def page(path, title, desc, body, active=None, crumbs=(), ld=None, extra_cls=""):
    url = SITE + path
    crumbs_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + h} for i, (h, n) in enumerate([("/", "홈"), *crumbs])]}
    lds = [crumbs_ld] + ([ld] if ld else [])
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in lds)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="(주)이나유 INAYOU">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og.png">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1C6E68">
<link rel="icon" href="{FAVICON}" type="image/svg+xml">
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/assets/pages.css">
{ld_html}</head>
<body class="{extra_cls}">
<header class="nav">
  <div class="wrap nav-in">
    <a class="brand" href="/" aria-label="INAYOU 홈">{LOGO}<span class="mark">INAYOU</span><span class="ko">(주)이나유</span></a>
    <nav class="links" aria-label="주요 메뉴">{nav_links(active)}</nav>
    <div class="nav-right">
      <a class="nav-cta" href="{inquiry_href('서비스·제휴')}">문의하기</a>
    </div>
  </div>
  <nav class="subnav" aria-label="주요 메뉴"><div class="wrap">{nav_links(active)}</div></nav>
</header>
<main>
{body}
</main>
{footer()}
<script>
  (function(){{var b=document.getElementById('themeBtn'),r=document.documentElement;
    b.addEventListener('click',function(){{var c=r.getAttribute('data-theme');if(!c){{c=matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light';}}r.setAttribute('data-theme',c==='dark'?'light':'dark');}});}})();
  (function(){{var row=document.querySelector('.filter-row');if(!row)return;
    row.addEventListener('click',function(ev){{var b=ev.target.closest('button');if(!b)return;
      row.querySelectorAll('button').forEach(function(x){{x.setAttribute('aria-pressed',x===b?'true':'false');}});
      var f=b.getAttribute('data-f');document.querySelectorAll('.news-item').forEach(function(it){{it.hidden=!(f==='all'||it.getAttribute('data-s')===f||it.getAttribute('data-d')===f);}});}});}})();
</script>
</body>
</html>
"""


def footer():
    b2b = "".join(f'<a href="{S[k]["path"]}">{e(S[k]["name"])}{(" · " + e(S[k]["sub"])) if k == "dominus" else ""}</a>' for k in DIV["b2b"]["services"])
    b2c = "".join(f'<a href="{S[k]["path"]}">{e(S[k]["name"])}{(" " + e(S[k]["sub"])) if k == "hansool" else ""}</a>' for k in DIV["b2c"]["services"])
    return f"""<footer class="ft">
  <div class="wrap">
    <div class="ft-top">
      <div>
        <div class="brand">{LOGO}<span class="mark">INAYOU</span><span class="ko">(주)이나유</span></div>
        <p class="ft-desc">AI와 데이터로 B2B·B2C 서비스를 기획하고 운영하는 벤처 스튜디오 — 브랜드는 발견되게, 사람은 원하는 것과 연결되게.</p>
      </div>
      <div class="ft-cols">
        <div class="ft-col"><h5>B2B</h5>{b2b}</div>
        <div class="ft-col"><h5>B2C</h5>{b2c}</div>
        <div class="ft-col"><h5>Company</h5><a href="/about/">회사소개</a><a href="/news/">새 소식</a><a href="{inquiry_href('서비스·제휴')}">문의</a><a href="/brand/">브랜드 자료</a><a href="/ir/">IR 자료</a></div>
      </div>
    </div>
    <div class="ft-biz">
      <address class="ft-biz-info">{biz_lines()}</address>
      <a class="ft-inq" href="{inquiry_href('서비스·제휴')}">서비스·제휴 문의 &rarr;</a>
    </div>
    <div class="ft-bottom">
      <span>© 2026 INAYOU Inc. (주)이나유.</span>
      <button class="theme-toggle" id="themeBtn" type="button">◐ 테마 전환</button>
    </div>
  </div>
</footer>"""


def biz_lines():
    return (f'상호 {e(C["name"])} · 대표 {e(C["ceo"])} · 사업자등록번호 {e(C["bizNo"])} · 법인등록번호 {e(C["corpNo"])}<br>'
            f'주소 {e(C["address"])}')


def hero(cls_tag, tag, h1, lead, actions="", crumbs="", side=""):
    inner = f"""<div class="crumbs">{crumbs}</div>
      <span class="division-tag {cls_tag}"><span class="sw"></span>{tag}</span>
      <h1>{h1}</h1>
      <p class="lead">{lead}</p>
      {f'<div class="actions">{actions}</div>' if actions else ''}"""
    if side:
        inner = f'<div class="hero-split"><div>{inner}</div>{side}</div>'
    return f'<section class="page-hero"><div class="wrap">{inner}</div></section>'


def crumb_html(items):
    out = ['<a href="/">홈</a>']
    for h, n in items:
        out.append("<span>/</span>" + (f'<a href="{h}">{e(n)}</a>' if h else f"<span>{e(n)}</span>"))
    return "".join(out)


def preview(svc):
    if not svc.get("image"):
        return ""
    return (f'<div class="card-preview"><div class="bchrome"><span class="bdot"></span><span class="bdot"></span><span class="bdot"></span>'
            f'<span class="burl">{e(svc["domain"])}</span></div><img class="shot" src="{svc["image"]}" alt="{e(svc["name"])} {e(svc["domain"])} 화면" loading="eager"></div>')


def news_items(items, show_service=True, limit=None):
    if not items:
        return '<p class="news-empty">아직 등록된 소식이 없습니다. 매일 아침 새 소식을 확인해 올립니다.</p>'
    rows = []
    for n in items[:limit]:
        svc = S.get(n["service"])
        div = svc["division"] if svc else "b2b"
        tag = f'<span class="news-tag {"b2c" if div == "b2c" else ""}">{e(SVC_LABEL.get(n["service"], n["service"]))}</span>' if show_service else ""
        ext = n["url"].startswith("http") and not n["url"].startswith(SITE)
        a = f'<a href="{e(n["url"])}"{" target=\"_blank\" rel=\"noopener\"" if ext else ""}>{e(n["title"])}</a>'
        rows.append(f"""<article class="news-item" data-s="{e(n['service'])}" data-d="{div}">
      <time datetime="{n['date']}">{n['date'].replace('-', '.')}</time>
      <div><div class="news-meta">{tag}<span class="news-src">{e(n.get('source', ''))}</span></div>
      <h3>{a}</h3>{f"<p>{e(n['summary'])}</p>" if n.get('summary') else ''}</div>
    </article>""")
    return '<div class="news-list">' + "\n".join(rows) + "</div>"


def service_page(key):
    svc = S[key]
    div = svc["division"]
    div_path, div_name = ("/b2b/", "B2B 사업") if div == "b2b" else ("/b2c/", "B2C 사업")
    crumbs = [(div_path, div_name), (svc["path"], svc["name"])] if key != "neupai" else [("/b2b/", "B2B 사업"), ("/neupai/", "NeuPAI")]
    actions = ""
    if svc.get("url"):
        actions += f'<a class="btn-primary" href="{svc["url"]}" target="_blank" rel="noopener">{e(svc["domain"])} 바로가기 &rarr;</a>'
    actions += f'<a class="btn-ghost" href="{inquiry_href(svc["inquiry"])}">도입·제휴 문의</a>'
    sub = f'<small>{e(svc["sub"])}{" · " if svc["sub"] else ""}{e(svc["kind"])}</small>'
    h = hero(div, DIV[div]["label"], f'{e(svc["name"])}{sub}', e(svc["summary"]), actions,
             crumb_html([(div_path, div_name), (None, svc["name"])]), preview(svc))
    stats = "".join(f'<div class="stat" id="stat-{s["id"]}"><span class="n">{e(s["n"])}</span><span class="l">{e(s["l"])}</span></div>' for s in svc["stats"])
    feats = "".join(f'<div class="feat"><span class="fi">{i:02d}</span><h3>{e(f["h"])}</h3><p>{e(f["p"])}</p></div>' for i, f in enumerate(svc["features"], 1))
    links = "".join(f'<a href="{e(l["u"])}" target="_blank" rel="noopener">{e(l["t"])} ↗</a>' for l in svc["links"])
    items = [n for n in NEWS if n["service"] == key]
    feat_title = "적용 사례" if key == "neupai" else "핵심 기능"
    body = f"""{h}
<section class="block tight">
  <div class="wrap">
    <div class="sec-head"><div><span class="eyebrow">At a glance</span><h2 style="margin-top:14px">{e(svc["tagline"])}</h2></div></div>
    <div class="stat-grid" style="margin-top:0">{stats}</div>
  </div>
</section>
<section class="block tight band">
  <div class="wrap">
    <div class="sec-head"><div><span class="eyebrow">{"Case Studies" if key == "neupai" else "Features"}</span><h2 style="margin-top:14px">{feat_title}</h2></div></div>
    <div class="feat-grid">{feats}</div>
    <div class="link-row">{links}</div>
  </div>
</section>
<section class="block tight">
  <div class="wrap">
    <div class="sec-head"><div><span class="eyebrow">Updates</span><h2 style="margin-top:14px">{e(svc["name"])} 새 소식</h2></div><p>서비스에 새로 올라온 글과 바뀐 내용을 매일 아침 확인해 자동으로 올립니다.</p></div>
    {news_items(items, show_service=False, limit=8)}
    <div class="news-more"><a class="btn-ghost" href="/news/">전체 소식 보기 &rarr;</a></div>
  </div>
</section>
<section class="block tight" style="padding-top:0">
  <div class="wrap"><div class="cta-strip"><div><h2>{e(svc["name"])} 도입·제휴를 검토 중이신가요?</h2><p>목표와 상황을 남겨 주시면 담당자가 확인 후 연락드립니다.</p></div>
  <a class="btn-primary" href="{inquiry_href(svc["inquiry"])}">문의하기 &rarr;</a></div></div>
</section>"""
    ld = {"@context": "https://schema.org", "@type": "Service", "name": svc["name"], "description": svc["summary"],
          "provider": {"@type": "Organization", "name": C["name"], "url": SITE + "/"}, "serviceType": svc["kind"]}
    if svc.get("url"):
        ld["url"] = svc["url"]
    title = f'{svc["name"]} — {svc["tagline"]} | (주)이나유'
    return page(svc["path"], title, svc["summary"], body, active=div_path if key != "neupai" else "/neupai/",
                crumbs=crumbs, ld=ld, extra_cls="t-b2c-page" if div == "b2c" else "")


def division_page(div):
    d = DIV[div]
    path = f"/{div}/"
    cards = []
    for i, k in enumerate(d["services"], 1):
        s = S[k]
        pv = preview(s) if s.get("image") else ('<div class="card-preview"><div class="bchrome"><span class="bdot"></span><span class="bdot"></span><span class="bdot"></span>'
                                                '<span class="burl">SEO · AEO · GEO</span></div><img class="shot" src="/images/brown.jpg" alt="NeuPAI 적용 사례 화면" loading="lazy"></div>')
        cards.append(f"""<a class="card t-{div}" href="{s['path']}">
        {pv}
        <span class="idx">{div.upper()} / {i:02d}</span>
        <h3>{e(s['name'])}</h3>
        <span class="domain">{e(s['domain'] or s['sub'])}</span>
        <p class="desc">{e(s['summary'])}</p>
        <div class="foot"><span class="kind">{e(s['kind'])}</span><span class="go">자세히 보기 &rarr;</span></div>
      </a>""")
    items = [n for n in NEWS if n["service"] in d["services"]]
    body = f"""{hero(div, d['label'], e(d['title']), e(d['lead']), crumbs=crumb_html([(None, 'B2B 사업' if div == 'b2b' else 'B2C 사업')]))}
<section class="block tight">
  <div class="wrap">
    <div class="cards {'two' if len(cards) % 2 == 0 else ''}">{''.join(cards)}</div>
  </div>
</section>
<section class="block tight band">
  <div class="wrap">
    <div class="sec-head"><div><span class="eyebrow">Updates</span><h2 style="margin-top:14px">{'B2B' if div == 'b2b' else 'B2C'} 새 소식</h2></div></div>
    {news_items(items, limit=8)}
    <div class="news-more"><a class="btn-ghost" href="/news/">전체 소식 보기 &rarr;</a></div>
  </div>
</section>"""
    name = "B2B 사업" if div == "b2b" else "B2C 사업"
    return page(path, f"{name} — {d['title']} | (주)이나유", d["lead"], body, active=path, crumbs=[(path, name)],
                extra_cls="t-b2c-page" if div == "b2c" else "")


def about_page():
    rows = [("상호", f'{C["name"]} ({C["nameEn"]})'), ("대표", C["ceo"]), ("설립일", C["founded"].replace("-", ". ") + "."),
            ("사업자등록번호", C["bizNo"]), ("법인등록번호", C["corpNo"]), ("주소", C["address"]),
            ("업태", C["bizType"]), ("종목", " · ".join(C["bizItems"]))]
    info = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in rows)
    biz = []
    for div in ("b2b", "b2c"):
        lis = "".join(f'<div class="feat"><span class="fi">{e(S[k]["kind"])}</span><h3><a href="{S[k]["path"]}">{e(S[k]["name"])} &rarr;</a></h3><p>{e(S[k]["tagline"])}</p></div>' for k in DIV[div]["services"])
        biz.append(f'<div><span class="division-tag {div}"><span class="sw"></span>{DIV[div]["label"]}</span><h3 style="font-size:1.3rem;font-weight:800;margin:14px 0 18px;letter-spacing:-.02em">{e(DIV[div]["title"])}</h3><div class="feat-grid" style="grid-template-columns:1fr">{lis}</div></div>')
    ch = "".join(f'<a href="{e(c["url"])}" target="_blank" rel="noopener">{e(c["name"])} ↗</a>' for c in C["channels"])
    body = f"""{hero('b2b', 'About INAYOU', e(C['tagline']), e(C['intro']), f'<a class="btn-primary" href="{inquiry_href("서비스·제휴")}">문의하기 &rarr;</a><a class="btn-ghost" href="/ir/">IR 자료</a><a class="btn-ghost" href="/brand/">브랜드 자료</a>', crumb_html([(None, '회사소개')]))}
<section class="block tight">
  <div class="wrap">
    <div class="sec-head"><div><span class="eyebrow">Business</span><h2 style="margin-top:14px">사업 영역</h2></div><p>기업을 위한 B2B 솔루션과, 사람들의 일상을 위한 B2C 브랜드를 함께 만듭니다.</p></div>
    <div class="two-col">{''.join(biz)}</div>
  </div>
</section>
<section class="block tight band">
  <div class="wrap">
    <div class="sec-head"><div><span class="eyebrow">Company</span><h2 style="margin-top:14px">기업 정보</h2></div></div>
    <dl class="info-grid">{info}</dl>
    <div class="link-row">{ch}<a href="/news/">새 소식 &rarr;</a></div>
  </div>
</section>"""
    ld = {"@context": "https://schema.org", "@type": "Organization", "name": C["name"], "alternateName": C["nameEn"], "url": SITE + "/",
          "logo": SITE + "/logo.png", "foundingDate": C["founded"], "taxID": C["bizNo"], "founder": {"@type": "Person", "name": C["ceo"]},
          "address": {"@type": "PostalAddress", "streetAddress": "자하문로 312-7, 301호", "addressLocality": "종로구", "addressRegion": "서울특별시", "addressCountry": "KR"},
          "sameAs": [c["url"] for c in C["channels"]]}
    return page("/about/", "회사소개 — (주)이나유 INAYOU", C["intro"], body, active="/about/", crumbs=[("/about/", "회사소개")], ld=ld)


def news_page():
    btns = ['<button type="button" data-f="all" aria-pressed="true">전체</button>', '<button type="button" data-f="b2b" aria-pressed="false">B2B</button>',
            '<button type="button" data-f="b2c" aria-pressed="false">B2C</button>']
    btns += [f'<button type="button" data-f="{k}" aria-pressed="false">{e(S[k]["name"])}</button>' for k in S if any(n["service"] == k for n in NEWS)]
    body = f"""{hero('b2b', 'Newsroom', '이나유 새 소식', '이나유가 운영하는 서비스의 새 글, 바뀐 내용, 언론 보도를 매일 아침 확인해 자동으로 모읍니다.', crumbs=crumb_html([(None, '새 소식')]))}
<section class="block tight">
  <div class="wrap">
    <div class="filter-row" role="group" aria-label="서비스별 보기">{''.join(btns)}</div>
    {news_items(NEWS, limit=120)}
  </div>
</section>"""
    return page("/news/", "새 소식 — (주)이나유 INAYOU", "이나유 서비스(Dominus·Presfi·Unimate·NeuPAI·한술·K-TravelMate)의 새 소식과 언론 보도.", body, active="/news/", crumbs=[("/news/", "새 소식")])


def write(path, content):
    p = ROOT / path.strip("/") / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p.read_text() == content:
        return None  # 바뀐 게 없으면 sitemap lastmod 도 그대로
    p.write_text(content)
    return path


def update_sitemap(paths):
    sm = ROOT / "sitemap.xml"
    xml = sm.read_text()
    for path in paths:
        loc = SITE + path
        entry = f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{TODAY}</lastmod>\n  </url>\n"
        if f"<loc>{loc}</loc>" in xml:
            xml = re.sub(rf"(<loc>{re.escape(loc)}</loc>\s*<lastmod>)[^<]*(</lastmod>)", rf"\g<1>{TODAY}\g<2>", xml)
        else:
            xml = xml.replace("</urlset>", entry + "</urlset>")
    sm.write_text(xml)


def main():
    done = [write("/about/", about_page()), write("/b2b/", division_page("b2b")), write("/b2c/", division_page("b2c")), write("/news/", news_page())]
    for k in S:
        done.append(write(S[k]["path"], service_page(k)))
    changed = [d for d in done if d]
    update_sitemap(changed)
    print("바뀐 페이지:", " ".join(changed) or "없음")


if __name__ == "__main__":
    main()
