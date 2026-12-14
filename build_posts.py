# 블로그 JSON(naver_read.py 출력) -> posts/<id>.html + 글 목록/사이트맵 생성
# 사용: py -X utf8 build_posts.py <json_folder>
# 제품명이 들어간 글은 생성하지 않고 SKIP으로 보고한다 (사이트에는 제품명 없음 원칙)
import json, sys, re, html
from pathlib import Path
from datetime import date

SITE = "https://aroma-yaksa.github.io"
PRODUCT_WORDS = ["EF2001", "EF-2001", "테라데일리", "테라3000", "테라 3000", "프로핏", "투윅스", "맘스아로마"]

PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} | 약사 최현선</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{site}/posts/{id}.html">
<link rel="stylesheet" as="style" crossorigin href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Article","headline":{title_json},"datePublished":"{pubdate}","author":{{"@type":"Person","name":"최현선","jobTitle":"약사"}}}}</script>
<style>
  :root {{ --charcoal:#2b2a28; --ink:#3d3a36; --beige:#f4efe8; --cream:#faf7f2; --brown:#9c7a5b; --brown-dark:#7a5c41; --line:#e3dcd2; }}
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family:"Pretendard Variable",Pretendard,-apple-system,sans-serif; color:var(--ink); background:var(--cream); font-size:18px; line-height:1.85; word-break:keep-all; }}
  .wrap {{ max-width:720px; margin:0 auto; padding:0 24px; }}
  header {{ background:var(--charcoal); padding:20px 0; }}
  header a {{ color:var(--beige); text-decoration:none; font-weight:700; font-size:17px; }}
  h1 {{ font-size:27px; font-weight:700; color:var(--charcoal); line-height:1.45; margin:44px 0 10px; }}
  .meta {{ font-size:15px; color:#8a8072; margin-bottom:36px; padding-bottom:18px; border-bottom:1px solid var(--line); }}
  article p {{ margin:0 0 16px; }}
  article .h {{ font-size:20px; font-weight:700; color:var(--charcoal); margin:34px 0 12px; }}
  .cta {{ background:var(--beige); border:1px solid var(--line); border-radius:14px; padding:24px 24px; margin:48px 0 0; font-size:16.5px; }}
  .cta a {{ color:var(--brown-dark); font-weight:700; }}
  footer {{ padding:36px 0 48px; text-align:center; font-size:14px; color:#a2988a; }}
  @media (max-width:480px) {{ h1 {{ font-size:23px; }} body {{ font-size:17px; }} }}
</style>
</head>
<body>
<header><div class="wrap"><a href="../">약사 최현선 | 항암부작용 · 암환자 장 건강</a></div></header>
<main class="wrap">
<h1>{title}</h1>
<div class="meta">{pubdate_ko} · 암환자 상담 10년차 약사 최현선</div>
<article>
{body}
</article>
<div class="cta">
항암 중 궁금한 점은 1:1로 상담해드립니다<br>
<a href="https://www.instagram.com/aroma_yaksa/" target="_blank" rel="noopener">인스타그램 DM으로 문의하기</a> · <a href="{origin}" target="_blank" rel="noopener">네이버 블로그에서 보기</a>
</div>
</main>
<footer><div class="wrap">약사 최현선 · 이 글은 일반적인 정보 제공을 위한 것으로, 진단·치료를 대신하지 않습니다</div></footer>
</body>
</html>
"""

HEAD_RE = re.compile(r"^(▶|■|[0-9]+[.)]\s|[①-⑮])")

def body_html(text):
    out = []
    for para in re.split(r"\n\s*\n", text.strip()):
        lines = [l.strip() for l in para.strip().splitlines() if l.strip()]
        if not lines:
            continue
        if len(lines) == 1 and HEAD_RE.match(lines[0]) and len(lines[0]) < 60:
            out.append('<p class="h">%s</p>' % html.escape(lines[0]))
        else:
            out.append("<p>%s</p>" % "<br>\n".join(html.escape(l) for l in lines))
    return "\n".join(out)

def main(folder):
    root = Path(__file__).parent
    posts_dir = root / "posts"
    posts_dir.mkdir(exist_ok=True)
    made, skipped = [], []
    for f in sorted(Path(folder).glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        pid = f.stem
        title = data.get("title", "").strip()
        content = data.get("content", "").strip()
        pub = (data.get("date") or data.get("published") or "").strip()
        hits = [w for w in PRODUCT_WORDS if w.lower() in (title + content).lower()]
        if hits:
            skipped.append((pid, title, ",".join(hits)))
            continue
        # 날짜: dates.txt(id iso) 우선, 없으면 본문 날짜, 그것도 없으면 오늘
        dates = {}
        df = root / "dates.txt"
        if df.exists():
            for line in df.read_text(encoding="utf-8").split("\n"):
                parts = line.split()
                if len(parts) == 2:
                    dates[parts[0]] = parts[1]
        m = re.search(r"(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})", pub)
        if pid in dates:
            iso = dates[pid]
        elif m:
            iso = "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3)))
        else:
            iso = str(date.today())
        y, mo, d = iso.split("-")
        ko = "%s년 %d월 %d일" % (y, int(mo), int(d))
        desc = re.sub(r"\s+", " ", content)[:90]
        page = PAGE.format(
            title=html.escape(title), title_json=json.dumps(title, ensure_ascii=False),
            desc=html.escape(desc), site=SITE, id=pid, pubdate=iso, pubdate_ko=ko,
            body=body_html(content), origin="https://blog.naver.com/aromapharmacist/" + pid,
        )
        (posts_dir / (pid + ".html")).write_text(page, encoding="utf-8")
        made.append((iso, pid, title))
    made.sort(reverse=True)
    # 글 목록·사이트맵은 배치가 아니라 posts/ 전체 기준으로 만든다
    dates = {}
    df = root / "dates.txt"
    if df.exists():
        for line in df.read_text(encoding="utf-8").split("\n"):
            parts = line.split()
            if len(parts) == 2:
                dates[parts[0]] = parts[1]
    all_posts = []
    for pf in posts_dir.glob("*.html"):
        pid = pf.stem
        m = re.search(r"<h1>(.*?)</h1>", pf.read_text(encoding="utf-8"), re.S)
        t = html.unescape(m.group(1).strip()) if m else pid
        all_posts.append((dates.get(pid, str(date.today())), pid, t))
    all_posts.sort(reverse=True)
    items = "\n".join(
        '<li><a href="posts/%s.html">%s</a><span class="d">%s</span></li>' % (pid, html.escape(t), iso)
        for iso, pid, t in all_posts)
    (root / "_list_fragment.html").write_text(items, encoding="utf-8")
    # sitemap
    urls = [SITE + "/"] + [SITE + "/posts/%s.html" % pid for _, pid, _ in all_posts]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "\n".join("<url><loc>%s</loc></url>" % u for u in urls) + "\n</urlset>\n"
    (root / "sitemap.xml").write_text(sm, encoding="utf-8")
    print("MADE %d" % len(made))
    for iso, pid, t in made: print("  %s %s %s" % (iso, pid, t))
    print("SKIPPED %d" % len(skipped))
    for pid, t, w in skipped: print("  %s %s [%s]" % (pid, t, w))

if __name__ == "__main__":
    main(sys.argv[1])
