# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT
"""Cross-check filtered WordPress REST content against the public HTML capture."""

import re
from collections import Counter
from urllib.parse import urljoin, urlsplit

import lxml.html


def _body_evidence(element, base_url: str) -> tuple[str, Counter]:
    # Only remove page chrome, not arbitrary suffixes of the article. Cloudflare
    # may mask an email in HTML even though REST serves the original text.
    for node in element.xpath(".//script | .//style | .//noscript"):
        node.drop_tree()
    text = " ".join(element.text_content().split())
    text = re.sub(r"[\w.+-]+@[\w.-]+|\[email protected\]", "@", text)
    destinations = Counter()
    for attribute in element.xpath(".//a/@href | .//iframe/@src | .//img/@src"):
        href = str(attribute)
        url = urljoin(base_url, href)
        parsed = urlsplit(url)
        if parsed.scheme in {"http", "https"} and not href.startswith("#") and parsed.path != "/cdn-cgi/l/email-protection":
            destinations[(attribute.getparent().tag, url)] += 1
    return text, destinations


def verify_article_capture(post: dict, fragment: str, page: str) -> None:
    """Fail closed on a wrong page or inconsistent REST and HTML observations."""
    if not page.strip() or not fragment.strip():
        raise ValueError("empty article capture")
    doc = lxml.html.fromstring(page)
    url = post["canonical_url"]
    # A repost may point rel=canonical at its original publisher. Prefer the
    # WordPress item identity, independent of search metadata.
    items = {
        urljoin(url, href).rstrip("/") for href in doc.xpath("//link[@type='application/json']/@href")
        if re.search(r"/wp-json/wp/v2/posts/\d+/?$", href)
    }
    if items:
        if items != {urljoin(url, f"/wp-json/wp/v2/posts/{post['id']}")}:
            raise ValueError("canonical page belongs to a different WordPress item")
    elif url.rstrip("/") not in {
        urljoin(url, href).rstrip("/") for href in doc.xpath("//link[@rel='canonical']/@href | //meta[@property='og:url']/@content")
    }:
        raise ValueError("cannot establish canonical page identity")

    # Prefer an article-body boundary to the enclosing article (which can also
    # contain a title, share controls or a comment thread).
    candidates = doc.xpath("//*[@itemprop='articleBody']")
    if not candidates:
        candidates = [
            node for node in doc.xpath("//*[@class]")
            if {"post-content", "entry-content", "wp-block-post-content"}.intersection(node.classes)
        ]
    if not candidates:
        candidates = doc.xpath("//article[not(ancestor::article)]")
    if len(candidates) != 1:
        raise ValueError("cannot identify a unique canonical article body")
    article = candidates[0]
    for node in article.xpath("./header | ./footer | ./nav"):
        node.drop_tree()
    for node in article.xpath("./*[@class]"):
        if {"last-updated", "jp-relatedposts"}.intersection(node.classes):
            node.drop_tree()
    saved = lxml.html.fragment_fromstring(fragment, create_parent="div")
    if _body_evidence(article, url) != _body_evidence(saved, url):
        raise ValueError("REST and canonical page disagree on article text, links or images")
