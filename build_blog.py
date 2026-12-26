#!/usr/bin/env python3
"""Static blog & SEO generator for Altum Systems (altumtec.com).

Reads Markdown files with YAML-style frontmatter from ./posts/,
generates /blog/index.html, /blog/<slug>/index.html, /sitemap.xml, and /robots.txt.
Uses Python standard library only.
"""

from __future__ import annotations

import datetime
import html
import json
import math
import pathlib
import re
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent
POSTS_DIR = ROOT / "posts"
BLOG_DIR = ROOT / "blog"
SITE_URL = "https://altumtec.com"
TODAY = datetime.date.today().isoformat()


def parse_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    """Parse simple YAML frontmatter delimited by --- lines."""
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, raw

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break

    if end_idx is None:
        return {}, raw

    meta: dict[str, Any] = {}
    current_list_key: str | None = None

    for line in lines[1:end_idx]:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("- ") and current_list_key is not None:
            val = stripped[2:].strip().strip('"').strip("'")
            meta[current_list_key].append(val)
            continue

        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val == "":
                meta[key] = []
                current_list_key = key
            else:
                current_list_key = None
                meta[key] = val.strip('"').strip("'")

    body = "\n".join(lines[end_idx + 1 :]).strip()
    return meta, body


def format_inline(text: str) -> str:
    """Convert inline markdown (images, links, bold, italic, code) to HTML."""
    # Escape HTML first
    escaped = html.escape(text, quote=False)

    # Images: ![alt](src)
    escaped = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: (
            f'<figure class="blog-figure">'
            f'<img src="{html.escape(m.group(2), quote=True)}" alt="{html.escape(m.group(1), quote=True)}" loading="lazy">'
            f'<figcaption>{m.group(1)}</figcaption>'
            f"</figure>"
        ),
        escaped,
    )

    # Links: [text](url)
    escaped = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<a href="{html.escape(m.group(2), quote=True)}">{m.group(1)}</a>',
        escaped,
    )

    # Bold: **text**
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)

    # Italic: *text*
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)

    # Inline code: `code`
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)

    return escaped


def markdown_to_html(md: str) -> str:
    """Convert Markdown subset to clean semantic HTML."""
    lines = md.splitlines()
    out: list[str] = []
    in_ul = False
    in_ol = False
    para_buf: list[str] = []
    first_h1_skipped = False

    def flush_para() -> None:
        if para_buf:
            joined = " ".join(para_buf).strip()
            if joined:
                # If the paragraph is solely an image figure, don't wrap in <p>
                rendered = format_inline(joined)
                if rendered.startswith('<figure class="blog-figure">') and rendered.endswith("</figure>"):
                    out.append(rendered)
                else:
                    out.append(f"<p>{rendered}</p>")
            para_buf.clear()

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    for line in lines:
        stripped = line.strip()

        if not stripped:
            flush_para()
            close_lists()
            continue

        if stripped == "---":
            flush_para()
            close_lists()
            out.append("<hr>")
            continue

        if stripped.startswith("# ") and not first_h1_skipped:
            # Main title is rendered in the article hero header
            first_h1_skipped = True
            flush_para()
            close_lists()
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading_match:
            flush_para()
            close_lists()
            level = len(heading_match.group(1))
            content = format_inline(heading_match.group(2))
            out.append(f"<h{level}>{content}</h{level}>")
            continue

        ul_match = re.match(r"^[-*]\s+(.*)$", stripped)
        if ul_match:
            flush_para()
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{format_inline(ul_match.group(1))}</li>")
            continue

        ol_match = re.match(r"^\d+\.\s+(.*)$", stripped)
        if ol_match:
            flush_para()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{format_inline(ol_match.group(1))}</li>")
            continue

        close_lists()
        para_buf.append(stripped)

    flush_para()
    close_lists()
    return "\n".join(out)


def estimate_read_time(text: str) -> int:
    words = len(re.findall(r"\w+", text))
    return max(1, math.ceil(words / 200))


def format_date(date_str: str) -> str:
    try:
        dt = datetime.date.fromisoformat(date_str)
        return dt.strftime("%B %d, %Y")
    except ValueError:
        return date_str


def site_header(active_blog: bool = True) -> str:
    blog_cls = "nav-link active" if active_blog else "nav-link"
    return f"""  <!-- Top Corporate Utility Bar -->
  <div class="utility-bar">
    <div class="container utility-inner">
      <div class="utility-left">
        <span>24/7 On-Machine Retrofit Quality Partner</span>
        <span class="utility-sep">|</span>
        <span>Engineered in Coimbatore for Global Knitting Mills</span>
      </div>
      <div class="utility-right">
        <a href="tel:+919655918908">+91 96559 18908</a>
        <span class="utility-sep">|</span>
        <a href="mailto:prakash@altumtec.com">prakash@altumtec.com</a>
        <span class="utility-sep">|</span>
        <a href="https://www.linkedin.com/company/altumsystems/" target="_blank" rel="noopener noreferrer" class="utility-social" aria-label="Altum Systems on LinkedIn">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77z"/></svg>
          <span>LinkedIn</span>
        </a>
      </div>
    </div>
  </div>

  <!-- Sticky Corporate Header -->
  <header class="site-header" id="header">
    <div class="container nav-container">
      <a href="/" class="brand-logo" aria-label="Altum Systems Home">
        <img src="/altum-logo.png" alt="Altum Systems" class="logo-img">
      </a>

      <nav class="main-nav" id="main-nav" aria-label="Primary Navigation">
        <ul class="nav-links">
          <li><a href="/#how-it-works" class="nav-link">How it works</a></li>
          <li><a href="/#defects" class="nav-link">Defects</a></li>
          <li><a href="/#mill-conditions" class="nav-link">Compatibility</a></li>
          <li><a href="/#roi" class="nav-link">Proof</a></li>
          <li><a href="/blog/" class="{blog_cls}">Blog</a></li>
          <li><a href="/#contact" class="nav-link">Contact</a></li>
        </ul>
      </nav>

      <div class="nav-actions">
        <a href="https://wa.me/919655918908?text=Hello%20Altum%2C%20I%20want%20to%20check%20a%20circular%20knitting%20machine.%20Make%3A%20__%20Fabric%3A%20__" target="_blank" rel="noopener noreferrer" class="btn-whatsapp-icon" aria-label="Chat on WhatsApp">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12.04 2c-5.46 0-9.91 4.45-9.91 9.91 0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01A9.816 9.816 0 0 0 12.04 2m5.81 14.12c-.24.68-1.41 1.3-1.95 1.38-.51.08-1.15.11-1.85-.11-.43-.14-.98-.32-1.69-.62-2.97-1.28-4.91-4.27-5.06-4.47-.15-.2-1.21-1.61-1.21-3.07 0-1.46.77-2.18 1.04-2.48.27-.3.59-.37.79-.37.2 0 .4 0 .57.01.18.01.43-.07.67.51.24.59.84 2.05.91 2.2.07.15.12.32.02.52-.1.2-.15.32-.3.5-.15.17-.32.39-.45.52-.15.15-.31.31-.13.61.18.3.79 1.3 1.7 2.11 1.17 1.04 2.15 1.36 2.45 1.51.3.15.48.13.66-.07.18-.2.76-.88.96-1.19.2-.3.4-.25.67-.15.27.1 1.73.82 2.03.97.3.15.5.22.57.34.07.12.07.7-.17 1.38Z"/></svg>
        </a>
        <a href="/#contact" class="btn btn-corp-primary nav-cta">Book a Free One-Machine Trial</a>
        <button class="menu-toggle" id="menu-toggle" aria-label="Toggle Navigation Menu" aria-expanded="false">
          <span class="hamburger-bar"></span>
          <span class="hamburger-bar"></span>
          <span class="hamburger-bar"></span>
        </button>
      </div>
    </div>
  </header>

  <!-- Mobile Dropdown Menu -->
  <div class="mobile-menu" id="mobile-menu" aria-hidden="true">
    <ul class="mobile-nav-links">
      <li><a href="/#how-it-works" class="mobile-nav-link">How it works</a></li>
      <li><a href="/#defects" class="mobile-nav-link">Defects</a></li>
      <li><a href="/#mill-conditions" class="mobile-nav-link">Compatibility</a></li>
      <li><a href="/#roi" class="mobile-nav-link">Proof</a></li>
      <li><a href="/blog/" class="mobile-nav-link">Blog</a></li>
      <li><a href="/#contact" class="mobile-nav-link">Contact</a></li>
      <li><a href="/#contact" class="btn btn-corp-primary btn-full mobile-cta">Book a Free One-Machine Trial</a></li>
    </ul>
  </div>"""


def site_footer() -> str:
    return """  <!-- CORPORATE FOOTER -->
  <footer class="corp-footer">
    <div class="container corp-footer-grid">
      <div class="footer-col-brand">
        <img src="/altum-logo.png" alt="Altum Systems" class="footer-logo-img">
        <p>
          24/7 On-Machine Retrofit Quality Partner for Circular Knitting Machines. Engineered in Coimbatore for Global Knitting Mills.
        </p>
        <div class="footer-social">
          <a href="https://www.linkedin.com/company/altumsystems/" target="_blank" rel="noopener noreferrer" class="footer-social-link" aria-label="Altum Systems on LinkedIn">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77z"/></svg>
            <span>Follow on LinkedIn</span>
          </a>
        </div>
      </div>

      <div class="footer-col">
        <h4>Solutions</h4>
        <ul>
          <li><a href="/#how-it-works">How It Works</a></li>
          <li><a href="/#mill-conditions">Machine Compatibility</a></li>
          <li><a href="/#defects">Defect Intelligence</a></li>
          <li><a href="/#roi">Measured Mill Impact</a></li>
        </ul>
      </div>

      <div class="footer-col">
        <h4>Platform</h4>
        <ul>
          <li><a href="/#dashboard">Centralized QC Dashboard</a></li>
          <li><a href="/#trial-faq">30-Day Free Trial &amp; FAQ</a></li>
          <li><a href="/blog/">Engineering Blog</a></li>
          <li><a href="/privacy/">Privacy Notice</a></li>
          <li><a href="/#contact">Book a Free One-Machine Trial</a></li>
        </ul>
      </div>

      <div class="footer-col">
        <h4>Headquarters</h4>
        <ul>
          <li>Altum Systems</li>
          <li>S.F.No. 7/178/1, Vellanaipatti, Coimbatore - 641048</li>
          <li><a href="tel:+919655918908">+91 96559 18908</a></li>
          <li><a href="mailto:prakash@altumtec.com">prakash@altumtec.com</a></li>
        </ul>
      </div>
    </div>

    <div class="container corp-footer-bottom">
      <span>&copy; 2026 Altum Systems. All rights reserved.</span>
      <span><a href="/privacy/" style="color: inherit; text-decoration: underline;">Privacy Notice</a> &middot; www.altumtec.com</span>
    </div>
  </footer>

  <!-- Mobile Sticky Action Bar -->
  <div class="mobile-sticky-bar" aria-label="Quick Contact Actions">
    <a href="https://wa.me/919655918908?text=Hello%20Altum%2C%20I%20want%20to%20check%20a%20circular%20knitting%20machine.%20Make%3A%20__%20Fabric%3A%20__" target="_blank" rel="noopener noreferrer" class="sticky-action sticky-wa">WhatsApp</a>
    <a href="tel:+919655918908" class="sticky-action sticky-call">Call</a>
    <a href="/#contact" class="sticky-action sticky-trial">Book Trial</a>
  </div>
  <script src="/script.js?v=6"></script>"""


def render_post_page(post: dict[str, Any], all_posts: list[dict[str, Any]]) -> str:
    slug = post["slug"]
    canonical = f"{SITE_URL}/blog/{slug}/"
    title = html.escape(post["title"])
    meta_title = html.escape(post.get("metaTitle") or f"{post['title']} | Altum Systems")
    desc = html.escape(post["description"], quote=True)
    keywords_str = html.escape(", ".join(post.get("keywords", [])), quote=True)
    image_path = post.get("featuredImage", "/assets/hero-machine.png")
    image_url = f"{SITE_URL}{image_path}" if image_path.startswith("/") else image_path
    image_alt = html.escape(post.get("featuredImageAlt", post["title"]), quote=True)
    category = html.escape(post.get("category", "Knitting Intelligence"))
    author = html.escape(post.get("author", "Altum Systems"))
    date_iso = post.get("date", TODAY)
    date_human = format_date(date_iso)
    read_time = post["read_time"]

    article_schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": post["title"],
        "description": post["description"],
        "image": image_url,
        "datePublished": date_iso,
        "dateModified": date_iso,
        "author": {"@type": "Organization", "name": post.get("author", "Altum Systems"), "url": SITE_URL, "sameAs": ["https://www.linkedin.com/company/altumsystems/"]},
        "publisher": {
            "@type": "Organization",
            "name": "Altum Systems",
            "url": SITE_URL,
            "sameAs": ["https://www.linkedin.com/company/altumsystems/"],
            "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/altum-logo.png"},
        },
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "keywords": ", ".join(post.get("keywords", [])),
    }

    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE_URL}/blog/"},
            {"@type": "ListItem", "position": 3, "name": post["title"], "item": canonical},
        ],
    }

    keywords_badges = "\n".join(
        f'            <span class="blog-tag">{html.escape(kw)}</span>'
        for kw in post.get("keywords", [])
    )

    related = [p for p in all_posts if p["slug"] != slug][:3]
    related_html = ""
    if related:
        cards = []
        for rp in related:
            r_img = html.escape(rp.get("featuredImage", "/assets/hero-machine.png"), quote=True)
            r_alt = html.escape(rp.get("featuredImageAlt", rp["title"]), quote=True)
            cards.append(
                f"""          <article class="blog-card">
            <a href="/blog/{rp['slug']}/" class="blog-card-img-wrap">
              <img src="{r_img}" alt="{r_alt}" loading="lazy">
            </a>
            <div class="blog-card-body">
              <div class="blog-card-meta">
                <span class="blog-category-pill">{html.escape(rp.get('category', 'AI Fabric Inspection'))}</span>
                <span>{rp['read_time']} min read</span>
              </div>
              <h3><a href="/blog/{rp['slug']}/">{html.escape(rp['title'])}</a></h3>
              <p>{html.escape(rp['description'])}</p>
              <a href="/blog/{rp['slug']}/" class="blog-read-more">Read Article &rarr;</a>
            </div>
          </article>"""
            )
        related_html = f"""
    <section class="blog-related-section">
      <div class="container">
        <h2 class="blog-section-heading">More from Altum Engineering</h2>
        <div class="blog-grid">
{chr(10).join(cards)}
        </div>
      </div>
    </section>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{meta_title}</title>
  <meta name="description" content="{desc}">
  <meta name="keywords" content="{keywords_str}">
  <meta name="author" content="{author}">
  <link rel="canonical" href="{canonical}">

  <!-- Open Graph -->
  <meta property="og:type" content="article">
  <meta property="og:title" content="{meta_title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{html.escape(image_url, quote=True)}">
  <meta property="og:site_name" content="Altum Systems">
  <meta property="article:published_time" content="{html.escape(date_iso, quote=True)}">

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{meta_title}">
  <meta name="twitter:description" content="{desc}">
  <meta name="twitter:image" content="{html.escape(image_url, quote=True)}">

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/styles.css?v=17">
  <link rel="icon" type="image/png" href="/assets/altum-favicon.png?v=3">

  <script type="application/ld+json">{json.dumps(article_schema, ensure_ascii=False)}</script>
  <script type="application/ld+json">{json.dumps(breadcrumb_schema, ensure_ascii=False)}</script>
</head>
<body>
{site_header(active_blog=True)}

  <main>
    <article class="blog-article-page">
      <header class="blog-article-hero">
        <div class="container blog-article-container">
          <nav class="blog-breadcrumb" aria-label="Breadcrumb">
            <a href="/">Home</a>
            <span>/</span>
            <a href="/blog/">Blog</a>
            <span>/</span>
            <span aria-current="page">{category}</span>
          </nav>

          <div class="blog-article-meta">
            <span class="blog-category-pill">{category}</span>
            <span>{date_human}</span>
            <span>&bull;</span>
            <span>{read_time} min read</span>
            <span>&bull;</span>
            <span>By {author}</span>
          </div>

          <h1 class="blog-article-title">{title}</h1>
          <p class="blog-article-lead">{html.escape(post['description'])}</p>

          <div class="blog-featured-image">
            <img src="{html.escape(image_path, quote=True)}" alt="{image_alt}">
          </div>
        </div>
      </header>

      <div class="container blog-article-container">
        <div class="blog-prose">
{post['body_html']}
        </div>

        <div class="blog-tags-box">
          <span class="blog-tags-label">Topics:</span>
          <div class="blog-tags-list">
{keywords_badges}
          </div>
        </div>

        <aside class="blog-cta-banner">
          <div class="blog-cta-text">
            <h3>Stop Full-Roll Rejections on Your Knitting Floor</h3>
            <p>Test <strong>Altum AI Fabric Scanner</strong> (Single-Camera Standard or Dual-Camera Lycra variant) on one circular knitting machine&mdash;free up to customer satisfaction, max 30 days from handover.</p>
          </div>
          <a href="/#contact" class="btn btn-corp-primary btn-lg">Book a Free One-Machine Trial</a>
        </aside>
      </div>
    </article>
{related_html}
  </main>

{site_footer()}
</body>
</html>
"""


def render_blog_index(posts: list[dict[str, Any]]) -> str:
    canonical = f"{SITE_URL}/blog/"
    categories = sorted({p.get("category", "AI Fabric Inspection") for p in posts})

    cat_counts: dict[str, int] = {}
    for p in posts:
        c = p.get("category", "AI Fabric Inspection")
        cat_counts[c] = cat_counts.get(c, 0) + 1

    filter_buttons = [
        f'<button type="button" class="editorial-topic-btn active" data-category="all"><span>All Articles</span><span class="topic-count">{len(posts)}</span></button>'
    ]
    for cat in categories:
        filter_buttons.append(
            f'<button type="button" class="editorial-topic-btn" data-category="{html.escape(cat, quote=True)}"><span>{html.escape(cat)}</span><span class="topic-count">{cat_counts.get(cat, 0)}</span></button>'
        )

    rows_html = []
    for p in posts:
        cat = p.get("category", "AI Fabric Inspection")
        img = html.escape(p.get("featuredImage", "/assets/hero-machine.png"), quote=True)
        alt = html.escape(p.get("featuredImageAlt", p["title"]), quote=True)
        rows_html.append(
            f"""          <article class="editorial-post-row" data-category="{html.escape(cat, quote=True)}">
            <a href="/blog/{p['slug']}/" class="editorial-post-thumb">
              <img src="{img}" alt="{alt}" loading="lazy">
            </a>
            <div class="editorial-post-content">
              <h2><a href="/blog/{p['slug']}/">{html.escape(p['title'])}</a></h2>
              <div class="editorial-post-meta">
                <span>{format_date(p.get('date', TODAY))}</span>
                <span>&bull;</span>
                <span>{p['read_time']} min read</span>
                <span>&bull;</span>
                <span class="editorial-cat-label">{html.escape(cat)}</span>
              </div>
              <p>{html.escape(p['description'])}</p>
            </div>
          </article>"""
        )

    blog_schema = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": "Altum Systems Engineering & Knitting Quality Blog",
        "description": "Technical guides on AI fabric inspection, Lycra defect detection, circular knitting stop-motion automation, and OEE tracking.",
        "url": canonical,
        "publisher": {"@type": "Organization", "name": "Altum Systems", "url": SITE_URL, "sameAs": ["https://www.linkedin.com/company/altumsystems/"]},
    }

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Circular Knitting AI &amp; Quality Control Blog | Altum Systems</title>
  <meta name="description" content="Technical articles on AI fabric inspection, Lycra cut detection, needle line prevention, and OEE optimization for circular knitting mills.">
  <meta name="keywords" content="circular knitting blog, AI fabric inspection, Lycra defect detection, knitting mill OEE, Altum Systems">
  <link rel="canonical" href="{canonical}">

  <meta property="og:type" content="website">
  <meta property="og:title" content="Circular Knitting AI &amp; Quality Control Blog | Altum Systems">
  <meta property="og:description" content="Technical articles on AI fabric inspection, Lycra cut detection, needle line prevention, and OEE optimization for circular knitting mills.">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{SITE_URL}/assets/hero-machine.png">

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/styles.css?v=17">
  <link rel="icon" type="image/png" href="/assets/altum-favicon.png?v=3">
  <script type="application/ld+json">{json.dumps(blog_schema, ensure_ascii=False)}</script>
</head>
<body>
{site_header(active_blog=True)}

  <main class="editorial-blog-main">
    <div class="container">
      <div class="editorial-blog-top">
        <h1>Circular Knitting Quality &amp; AI Inspection Journal</h1>
        <p>Practical notes from Coimbatore &amp; Tiruppur knitting floors on stopping needle lines, Lycra faults, and roll rejections.</p>
      </div>

      <div class="editorial-blog-layout">
        <!-- LEFT COLUMN: EDITORIAL ARTICLE FEED -->
        <div class="editorial-main-col">
          <div class="editorial-section-bar">
            <span class="editorial-tab-label">Latest Articles</span>
          </div>
          <div class="editorial-post-list" id="blog-grid">
{chr(10).join(rows_html)}
          </div>
        </div>

        <!-- RIGHT SIDEBAR: FEATURED, TOPICS & SPECS -->
        <aside class="editorial-sidebar" aria-label="Blog Sidebar">
          <div class="editorial-side-block">
            <div class="editorial-section-bar">
              <span class="editorial-tab-label">Featured Trial</span>
            </div>
            <div class="editorial-feature-card">
              <img src="/assets/hero-machine.png" alt="Altum AI Fabric Scanner on circular knitting machine">
              <div class="editorial-feature-overlay">
                <span class="feature-badge">FREE 30-DAY TRIAL</span>
                <h3>Test Altum AI Fabric Scanner on One Machine</h3>
                <p>Free up to customer satisfaction (max 30 days from handover). Stops faults within max 2 inches.</p>
                <a href="/#contact" class="btn btn-corp-primary btn-full">Book a Free One-Machine Trial</a>
              </div>
            </div>
          </div>

          <div class="editorial-side-block">
            <div class="editorial-section-bar">
              <span class="editorial-tab-label">Topics</span>
            </div>
            <div class="editorial-topics-list" id="blog-filter-bar">
              {"".join(filter_buttons)}
            </div>
          </div>

          <div class="editorial-side-block">
            <div class="editorial-section-bar">
              <span class="editorial-tab-label">Scanner Variants</span>
            </div>
            <div class="editorial-specs-box">
              <p><strong>Standard (1 Camera):</strong> Holes, needle drop, needle line, thick yarn, slub.</p>
              <p><strong>Lycra (2 Cameras):</strong> Adds Lycra cut, jump, elastane-cotton &amp; count mix-ups.</p>
              <a href="/#how-it-works" class="editorial-specs-link">See how it works &rarr;</a>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </main>

{site_footer()}
  <script>
    document.querySelectorAll('#blog-filter-bar .editorial-topic-btn').forEach((btn) => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('#blog-filter-bar .editorial-topic-btn').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        const cat = btn.dataset.category;
        document.querySelectorAll('#blog-grid .editorial-post-row').forEach((row) => {{
          row.style.display = (cat === 'all' || row.dataset.category === cat) ? 'flex' : 'none';
        }});
      }});
    }});
  </script>
</body>
</html>
"""


def write_sitemap(posts: list[dict[str, Any]]) -> None:
    urls = [
        (f"{SITE_URL}/", TODAY, "weekly", "1.0"),
        (f"{SITE_URL}/blog/", TODAY, "weekly", "0.9"),
    ]
    for p in posts:
        urls.append((f"{SITE_URL}/blog/{p['slug']}/", p.get("date", TODAY), "monthly", "0.8"))

    entries = "\n".join(
        f"""  <url>
    <loc>{loc}</loc>
    <lastmod>{lastmod}</lastmod>
    <changefreq>{freq}</changefreq>
    <priority>{prio}</priority>
  </url>"""
        for loc, lastmod, freq, prio in urls
    )

    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries}
</urlset>
"""
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")


def write_robots() -> None:
    robots = f"""User-agent: *
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
"""
    (ROOT / "robots.txt").write_text(robots, encoding="utf-8")


def build() -> None:
    posts: list[dict[str, Any]] = []
    for md_file in sorted(POSTS_DIR.glob("*.md")):
        raw = md_file.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        if not meta.get("slug") or not meta.get("title"):
            print(f"Skipping {md_file.name}: missing required 'slug' or 'title'")
            continue
        meta["body_html"] = markdown_to_html(body)
        meta["read_time"] = estimate_read_time(body)
        posts.append(meta)

    posts.sort(key=lambda p: p.get("date", ""), reverse=True)

    BLOG_DIR.mkdir(parents=True, exist_ok=True)
    (BLOG_DIR / "index.html").write_text(render_blog_index(posts), encoding="utf-8")

    for post in posts:
        post_dir = BLOG_DIR / post["slug"]
        post_dir.mkdir(parents=True, exist_ok=True)
        (post_dir / "index.html").write_text(render_post_page(post, posts), encoding="utf-8")

    write_sitemap(posts)
    write_robots()
    print(f"Built {len(posts)} blog post(s), /blog/index.html, sitemap.xml, and robots.txt.")


if __name__ == "__main__":
    build()
