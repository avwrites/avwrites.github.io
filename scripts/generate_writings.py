
import json
import re
import html
from datetime import datetime, timezone
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "content" / "writings.json"
OUTPUT_DIR = ROOT / "writings"
SITEMAP_FILE = ROOT / "sitemap.xml"

BASE_URL = "https://avwrites.github.io"
AUTHOR = "Abhishek Verma"
GA_MEASUREMENT_ID = "G-CZJSQ6Z877"

ALLOWED_TAGS = {
    "p", "br", "h2", "blockquote",
    "ul", "ol", "li", "strong", "b", "em", "i"
}

VOID_TAGS = {"br"}


class SafeHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in ALLOWED_TAGS:
            self.output.append(f"<{tag}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ALLOWED_TAGS and tag not in VOID_TAGS:
            self.output.append(f"</{tag}>")

    def handle_data(self, data):
        self.output.append(html.escape(data))

    def get_html(self):
        return "".join(self.output)


def safe_content(value):
    parser = SafeHTMLParser()
    parser.feed(str(value or ""))
    parser.close()
    return parser.get_html()


def clean_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def parse_date(value):
    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)

    try:
        parsed = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return datetime.min.replace(tzinfo=timezone.utc)


def make_page(item, previous_item=None, next_item=None):
    writing_id = str(item["id"])
    title = clean_text(item.get("title")) or "Untitled"
    excerpt = clean_text(item.get("excerpt"))
    category = clean_text(item.get("label") or item.get("category"))
    body = safe_content(item.get("body"))

    page_url = f"{BASE_URL}/writings/{writing_id}.html"

    description = excerpt or f"Read {title} by {AUTHOR}."
    description = description[:300]

    cover = ""

    if item.get("coverImage"):
        image_url = html.escape(
            str(item["coverImage"]), quote=True
        )

        cover = f"""
        <img class="reading-cover"
             src="{image_url}"
             alt="{html.escape(title, quote=True)}">
        """

    published_date = item.get("publishedAt", "")

    date_html = ""

    if published_date:
        date_html = f"""
        <p class="reading-date">
          Published: {html.escape(published_date[:10])}
        </p>
        """

    def navigation_link(other_item, label, arrow):
        if not other_item:
            return ""

        other_id = html.escape(str(other_item["id"]), quote=True)
        other_title = html.escape(
            clean_text(other_item.get("title"))
        )

        return f"""
        <a class="reading-nav-link" href="{other_id}.html">
          <span class="reading-nav-label">{arrow} {label}</span>
          <span class="reading-nav-title">{other_title}</span>
        </a>
        """

    previous_html = navigation_link(
        previous_item, "Previous Read", "←"
    )

    next_html = navigation_link(
        next_item, "Next Read", "→"
    )

    structured_data = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": description,
        "author": {
            "@type": "Person",
            "@id": f"{BASE_URL}/about.html#author",
            "name": AUTHOR,
            "url": f"{BASE_URL}/about.html"
        },
        "mainEntityOfPage": page_url,
        "datePublished": published_date or None,
        "dateModified": item.get("updatedAt") or None,
        "image": item.get("coverImage") or None,
        "inLanguage": "hi"
    }

    structured_data = {
        key: value
        for key, value in structured_data.items()
        if value is not None
    }

    return f"""<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">

  <!-- Google Analytics 4 -->
  <script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{GA_MEASUREMENT_ID}');
  </script>

  <title>{html.escape(title)} | {AUTHOR}</title>

  <meta name="description"
        content="{html.escape(description, quote=True)}">
  <meta name="author" content="{AUTHOR}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{page_url}">

  <meta property="og:type" content="article">
  <meta property="og:title" content="{html.escape(title, quote=True)}">
  <meta property="og:description"
        content="{html.escape(description, quote=True)}">
  <meta property="og:url" content="{page_url}">
  <meta property="og:site_name" content="{AUTHOR}">
  <meta property="og:locale" content="hi_IN">

  {f'<meta property="og:image" content="{html.escape(str(item["coverImage"]), quote=True)}">' if item.get("coverImage") else ''}

  <meta name="twitter:card"
        content="{'summary_large_image' if item.get('coverImage') else 'summary'}">
  <meta name="twitter:title" content="{html.escape(title, quote=True)}">
  <meta name="twitter:description"
        content="{html.escape(description, quote=True)}">
  {f'<meta name="twitter:image" content="{html.escape(str(item["coverImage"]), quote=True)}">' if item.get("coverImage") else ''}

  <script type="application/ld+json">
  {json.dumps(structured_data, ensure_ascii=False, indent=2)}
  </script>

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Noto+Serif+Devanagari:wght@400;500;600;700&display=swap" rel="stylesheet">

  <style>
    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      background: #f4f0e8;
      color: #302820;
    }}

    .site-header {{
      padding: 22px 5%;
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid #d7cfc2;
      font-family: "DM Sans", sans-serif;
    }}

    .logo {{
      font-size: 24px;
      font-weight: 700;
      color: #25221f;
      text-decoration: none;
    }}

    .logo span {{ color: #8c4b3d; }}

    .text-link, .back-link {{
      color: #8c4b3d;
      text-decoration: none;
      font-family: "DM Sans", sans-serif;
      font-size: 14px;
    }}

    .reading-page {{
      max-width: 850px;
      margin: 0 auto;
      padding: 65px 24px 90px;
    }}

    .back-link {{
      display: inline-block;
      margin-bottom: 45px;
    }}

    .reading-category {{
      color: #8c4b3d;
      letter-spacing: 2px;
      font: 600 12px "DM Sans", sans-serif;
      text-transform: uppercase;
    }}

    h1 {{
      font: 500 clamp(34px, 6vw, 58px)/1.55
        "Noto Serif Devanagari", serif;
      margin: 18px 0;
    }}

    .reading-excerpt {{
      color: #716b63;
      font: 19px/2 "Noto Serif Devanagari", serif;
      margin-bottom: 30px;
    }}

    .reading-date {{
      color: #716b63;
      font: 12px "DM Sans", sans-serif;
    }}

    .reading-cover {{
      display: block;
      width: 100%;
      height: auto;
      max-height: none;
      object-fit: contain;
      object-position: center center;
      margin: 35px auto;
      border-radius: 4px;
    }}

    .reading-body {{
      max-width: 720px;
      margin: 50px auto 0;
      font: 20px/2.2 "Noto Serif Devanagari", serif;
      overflow-wrap: anywhere;
    }}

    .reading-body p {{ margin: 0 0 30px; }}

    .reading-body h2 {{
      font-size: 28px;
      line-height: 1.7;
      margin: 45px 0 20px;
    }}

    .reading-body blockquote {{
      border-left: 3px solid #b49a78;
      padding: 8px 0 8px 22px;
      margin: 38px 0;
      color: #75624e;
      font-style: italic;
    }}

    .reading-body ul, .reading-body ol {{
      padding-left: 30px;
      margin: 25px 0;
    }}

    .reading-actions {{
      max-width: 720px;
      margin: 65px auto 0;
      padding-top: 30px;
      border-top: 1px solid #d7cfc2;
      font-family: "DM Sans", sans-serif;
    }}

    .share-heading {{
      font-size: 13px;
      color: #716b63;
      letter-spacing: 1.5px;
      text-transform: uppercase;
      margin-bottom: 18px;
    }}

    .share-buttons {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }}

    .share-button {{
      display: inline-block;
      padding: 10px 15px;
      border: 1px solid #cfc4b5;
      border-radius: 3px;
      color: #8c4b3d;
      text-decoration: none;
      background: transparent;
      font: 500 13px "DM Sans", sans-serif;
      cursor: pointer;
    }}

    .share-button:hover,
    .reading-nav-link:hover {{
      background: #ebe3d7;
    }}

    .reading-navigation {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      margin-top: 55px;
    }}

    .reading-nav-link {{
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 18px;
      border: 1px solid #d7cfc2;
      border-radius: 3px;
      color: #302820;
      text-decoration: none;
      min-width: 0;
    }}

    .reading-nav-label {{
      color: #8c4b3d;
      font: 600 11px "DM Sans", sans-serif;
      letter-spacing: 1px;
      text-transform: uppercase;
    }}

    .reading-nav-title {{
      font: 16px/1.8 "Noto Serif Devanagari", serif;
      overflow-wrap: anywhere;
    }}

    .reading-nav-empty {{
      visibility: hidden;
    }}

    footer {{
      text-align: center;
      border-top: 1px solid #d7cfc2;
      padding: 25px;
      color: #716b63;
      font: 12px "DM Sans", sans-serif;
    }}

    @media(max-width: 600px) {{
      .reading-page {{ padding: 35px 20px 65px; }}
      h1 {{ font-size: 34px; line-height: 1.6; }}
      .reading-body {{ font-size: 18px; line-height: 2.15; }}
      .reading-excerpt {{ font-size: 17px; }}
      .reading-body h2 {{ font-size: 24px; }}

      .reading-navigation {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>

<body>
  <header class="site-header">
    <a class="logo" href="{BASE_URL}/">AV<span>.</span></a>
    <a href="{BASE_URL}/" class="text-link">Back to portfolio</a>
  </header>

  <main class="reading-page">
    <a href="{BASE_URL}/" class="back-link">← Back to all writings</a>

    <p class="reading-category">{html.escape(category)}</p>

    <h1>{html.escape(title)}</h1>

    {f'<p class="reading-excerpt">{html.escape(excerpt)}</p>' if excerpt else ''}

    {date_html}

    {cover}

    <article class="reading-body">
      {body}
    </article>

    <section class="reading-actions">
      <p class="share-heading">Share this writing</p>

      <div class="share-buttons">
        <a class="share-button"
           href="https://api.whatsapp.com/send?text={html.escape(title, quote=True)}%20{page_url}"
           target="_blank" rel="noopener noreferrer">WhatsApp</a>

        <a class="share-button"
           href="https://www.facebook.com/sharer/sharer.php?u={page_url}"
           target="_blank" rel="noopener noreferrer">Facebook</a>

        <a class="share-button"
           href="https://twitter.com/intent/tweet?text={html.escape(title, quote=True)}&url={page_url}"
           target="_blank" rel="noopener noreferrer">X</a>

        <button class="share-button" id="copy-link" type="button">
          Copy Link
        </button>

        <button class="share-button" id="native-share" type="button">
          Share
        </button>
      </div>

      <nav class="reading-navigation" aria-label="More writings">
        {previous_html or '<span class="reading-nav-empty"></span>'}
        {next_html or '<span class="reading-nav-empty"></span>'}
      </nav>
    </section>
  </main>

  <footer>
    © {AUTHOR} · Written with feeling.
  </footer>

  <script>
    const pageTitle = {json.dumps(title, ensure_ascii=False)};
    const pageUrl = window.location.href;

    document.getElementById("copy-link").addEventListener("click", async () => {{
      const button = document.getElementById("copy-link");

      try {{
        await navigator.clipboard.writeText(pageUrl);
        button.textContent = "Link Copied!";
      }} catch (error) {{
        window.prompt("Copy this link:", pageUrl);
      }}
    }});

    document.getElementById("native-share").addEventListener("click", async () => {{
      if (navigator.share) {{
        try {{
          await navigator.share({{
            title: pageTitle,
            url: pageUrl
          }});
        }} catch (error) {{
          if (error.name !== "AbortError") {{
            window.prompt("Copy this link:", pageUrl);
          }}
        }}
      }} else {{
        window.prompt("Copy this link:", pageUrl);
      }}
    }});
  </script>
</body>
</html>
"""


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Missing file: {DATA_FILE}")

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    writings = data.get("writings", [])

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    published = [
        item for item in writings
        if isinstance(item, dict)
        and item.get("id")
        and item.get("title")
        and item.get("status") == "published"
    ]

    # Assign a stable publication date to existing and new writings.
    changed = False

    for item in published:
        if not item.get("publishedAt"):
            item["publishedAt"] = (
                item.get("updatedAt")
                or datetime.now(timezone.utc).isoformat()
            )
            changed = True

    if changed:
        DATA_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8"
        )
        print("Saved publication dates to content/writings.json")

    # Latest published writing comes first.
    published.sort(
        key=lambda item: parse_date(item.get("publishedAt")),
        reverse=True
    )

    active_files = set()

    for index, item in enumerate(published):
        writing_id = str(item["id"])

        if not re.fullmatch(r"[a-zA-Z0-9_-]+", writing_id):
            print(f"Skipping invalid writing ID: {writing_id}")
            continue

        filename = f"{writing_id}.html"
        active_files.add(filename)

        # Previous = newer writing; Next = older writing.
        previous_item = published[index - 1] if index > 0 else None
        next_item = (
            published[index + 1]
            if index < len(published) - 1
            else None
        )

        output_file = OUTPUT_DIR / filename
        output_file.write_text(
            make_page(item, previous_item, next_item),
            encoding="utf-8"
        )

        print(f"Generated: writings/{filename}")

    # Remove only obsolete UUID-style generated pages.
    for old_file in OUTPUT_DIR.glob("*.html"):
        if (
            re.fullmatch(r"[0-9a-fA-F-]{36}\.html", old_file.name)
            and old_file.name not in active_files
        ):
            old_file.unlink()
            print(f"Removed obsolete page: {old_file.name}")

    # Generate sitemap.
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", namespace)

    urlset = ET.Element(f"{{{namespace}}}urlset")

    homepage = ET.SubElement(urlset, f"{{{namespace}}}url")
    ET.SubElement(homepage, f"{{{namespace}}}loc").text = BASE_URL + "/"

    for item in published:
        writing_id = str(item["id"])

        if not re.fullmatch(r"[a-zA-Z0-9_-]+", writing_id):
            continue

        url = ET.SubElement(urlset, f"{{{namespace}}}url")
        ET.SubElement(url, f"{{{namespace}}}loc").text = (
            f"{BASE_URL}/writings/{writing_id}.html"
        )

    tree = ET.ElementTree(urlset)
    tree.write(
        SITEMAP_FILE,
        encoding="UTF-8",
        xml_declaration=True
    )

    print(f"Generated sitemap with {len(published) + 1} URLs.")


if __name__ == "__main__":
    main()
