#!/usr/bin/env python3
"""서비스 새 소식 수집 — 매일 아침(09시 전) 실행.

  python3 tools/update-news.py            # 새 소식만 data/news.json 에 추가
  python3 tools/update-news.py --bootstrap  # 처음 한 번: 지금 있는 URL 은 '본 것'으로 표시하고 서비스별 최근 글 몇 개만 소식으로 담는다

보는 곳은 data/watch.json:
  - sitemaps: 새 URL(이전에 없던 글·페이지) → 제목·요약을 읽어 소식으로
  - stats: 서비스 첫 화면 숫자(수록 한술 533 등)가 바뀌면 소식으로 + data/services.json 숫자 갱신
  - naver: 네이버 뉴스 검색(언론 보도). 키는 ~/.config/naver/api.env (출력하지 않는다)
결과를 바꾼 게 있으면 종료 코드 0 과 함께 '변경 N건'을 출력한다. 페이지 생성은 tools/build-pages.py.
새 사실을 지어내지 않는다 — 제목·요약은 원문 페이지의 것을 그대로 쓴다.
"""
import datetime, hashlib, html, json, os, pathlib, re, sys, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(KST).date().isoformat()


def load(name, default):
    p = DATA / name
    return json.loads(p.read_text()) if p.exists() else default


def save(name, obj):
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def fetch(url, timeout=20, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def sitemap_urls(url, depth=0):
    """[(loc, lastmod or None)] — sitemap index 는 한 단계 따라간다."""
    try:
        xml = fetch(url)
    except Exception as e:
        print("  sitemap 실패", url, e)
        return []
    out = []
    if "<sitemapindex" in xml and depth == 0:
        for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml):
            out += sitemap_urls(loc, 1)
        return out
    for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
        loc = re.search(r"<loc>\s*([^<]+?)\s*</loc>", block)
        lm = re.search(r"<lastmod>\s*([^<]+?)\s*</lastmod>", block)
        if loc:
            out.append((html.unescape(loc.group(1)), lm.group(1)[:10] if lm else None))
    return out


def meta(url):
    """원문 페이지의 제목·요약(og 우선)."""
    try:
        h = fetch(url)
    except Exception:
        return None, None
    def m(prop):
        r = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]+content="([^"]*)"' % prop, h) or \
            re.search(r'<meta[^>]+content="([^"]*)"[^>]+(?:property|name)="%s"' % prop, h)
        return html.unescape(r.group(1)).strip() if r else None
    title = m("og:title") or (lambda t: html.unescape(t.group(1)).strip() if t else None)(re.search(r"<title[^>]*>([^<]*)</title>", h))
    if title:
        # 사이트 이름 꼬리 떼기: "글 제목 | presfi", "글 제목 · unimates", "글 제목 - 한술"
        parts = re.split(r"\s+[|·\-–—]\s+", title)
        if len(parts) > 1 and len(parts[-1]) <= 24:
            title = " · ".join(parts[:-1]) if len(parts) > 2 else parts[0]
    desc = m("og:description") or m("description")
    if title and "Just a moment" in title:
        return None, None
    return title, desc


def item_id(url):
    return hashlib.sha1(url.encode()).hexdigest()[:10]


def naver_news(q):
    env = pathlib.Path.home() / ".config" / "naver" / "api.env"
    if not env.exists():
        return []
    kv = dict(l.split("=", 1) for l in env.read_text().splitlines() if "=" in l and not l.startswith("#"))
    cid, sec = kv.get("NAVER_CLIENT_ID", "").strip().strip('"'), kv.get("NAVER_CLIENT_SECRET", "").strip().strip('"')
    if not cid or not sec:
        return []
    url = "https://naverapihub.apigw.ntruss.com/search/v1/news?" + urllib.parse.urlencode({"query": q, "display": 20, "sort": "date"})
    try:
        data = json.loads(fetch(url, headers={"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": sec}))
    except Exception as e:
        print("  네이버 뉴스 실패", q, e)
        return []
    out = []
    for it in data.get("items", []):
        strip = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s or ""))
        try:
            d = datetime.datetime.strptime(it.get("pubDate", ""), "%a, %d %b %Y %H:%M:%S %z").date().isoformat()
        except ValueError:
            d = TODAY
        out.append({"title": strip(it.get("title")), "summary": strip(it.get("description")),
                    "url": it.get("originallink") or it.get("link"), "date": d})
    return out


def main():
    bootstrap = "--bootstrap" in sys.argv
    watch = load("watch.json", {})
    services = load("services.json", {})
    news = load("news.json", [])
    seen = load("seen.json", {})
    have = {n["id"] for n in news}
    cap = watch.get("maxPerServicePerDay", 2)
    changes = 0

    def add(service, kind, title, summary, url, date, source):
        nonlocal changes
        iid = item_id(url + (kind if kind == "stat" else ""))
        if iid in have or not title:
            return False
        news.append({"id": iid, "service": service, "kind": kind, "date": date or TODAY, "title": title[:120],
                     "summary": (summary or "")[:220], "url": url, "source": source, "addedAt": TODAY})
        have.add(iid)
        changes += 1
        print(f"  + [{service}] {title[:60]}")
        return True

    for key, w in watch.get("services", {}).items():
        print("·", key)
        svc = services["services"][key]
        seen_set = set(seen.get(key, []))
        found = []
        for sm in w.get("sitemaps", []):
            for loc, lm in sitemap_urls(sm):
                if re.search(w["include"], loc) and not (w.get("exclude") and re.search(w["exclude"], loc)):
                    found.append((loc, lm))
        new = [(u, lm) for u, lm in found if u not in seen_set]
        if bootstrap:
            # 최근 것부터(lastmod 있으면 그 순, 없으면 사이트맵 순서 그대로) 3개만 소식으로
            pick = sorted(new, key=lambda x: x[1] or "", reverse=True)[:3] if any(lm for _, lm in new) else new[:3]
        else:
            pick = sorted(new, key=lambda x: x[1] or "", reverse=True)[:cap]
        for u, lm in pick:
            t, d = meta(u)
            add(key, "post", t, d, u, lm, w.get("label", "업데이트"))
        seen[key] = sorted(seen_set | {u for u, _ in found})

        # 숫자 변화
        pages = {}
        for st in w.get("stats", []):
            if st["page"] not in pages:
                try:
                    raw = fetch(st["page"])
                    raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
                    pages[st["page"]] = "|".join(s.strip() for s in html.unescape(re.sub(r"<[^>]+>", "\n", raw)).splitlines() if s.strip())
                except Exception as e:
                    print("  숫자 페이지 실패", e)
                    pages[st["page"]] = ""
            m = re.search(st["re"], pages[st["page"]])
            if not m:
                continue
            val = st["fmt"].format(m.group(1))
            stat = next((s for s in svc["stats"] if s["id"] == st["id"]), None)
            if stat and stat["n"] != val:
                old = stat["n"]
                stat["n"] = val
                changes += 1
                if not bootstrap:
                    add(key, "stat", f"{svc['name']} {stat['l']} {old} → {val}", f"{svc['domain']} 첫 화면 기준으로 {stat['l']}가 {old}에서 {val}(으)로 바뀌었습니다.",
                        svc["url"] + f"#stat-{st['id']}-{val}", TODAY, "지표 변화")
                print(f"  숫자 {stat['l']}: {old} → {val}")

        # 언론 보도
        for nq in w.get("naver", []):
            for it in naver_news(nq["q"]):
                text = (it["title"] + " " + it["summary"]).lower()
                if any(k.lower() in text for k in nq["must"]):
                    add(key, "press", it["title"], it["summary"], it["url"], it["date"], "언론 보도")

    for nq in watch.get("company", {}).get("naver", []):
        print("· company")
        for it in naver_news(nq["q"]):
            t = it["title"] + " " + it["summary"]
            if any(k in t for k in nq["must"]) and (not nq.get("also") or any(k.lower() in t.lower() for k in nq["also"])):
                add("company", "press", it["title"], it["summary"], it["url"], it["date"], "언론 보도")

    news.sort(key=lambda n: (n["date"], n["addedAt"]), reverse=True)
    save("news.json", news[:300])
    save("seen.json", seen)
    save("services.json", services)
    print(f"변경 {changes}건")


if __name__ == "__main__":
    main()
