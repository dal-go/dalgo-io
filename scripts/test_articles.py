import re
import unittest

from render_articles import extract_faq, load_articles, parse_front_matter, render_article, render_index


SAMPLE = """---
title: Example title
slug: example-title
date: 2026-11-07
description: An example description with a keyword.
summary: A short summary.
order: 1
schema: techarticle
---

A database abstraction layer is a library.

## Before

### Not a question

This heading is not in the FAQ.

## FAQ

### What is a database abstraction layer?

A [database abstraction layer](https://dalgo.io/) keeps **storage** behind one API.

### Can the same code use two stores?

Yes. `dal.DB` is the handle.

## After

This section is not part of the FAQ.
"""


class ArticleSchema(unittest.TestCase):
    def test_existing_articles_keep_the_article_type(self):
        articles = load_articles()
        self.assertGreaterEqual(len(articles), 2)
        for article in articles:
            if article.schema == "techarticle":
                continue
            page = render_article(article, articles)
            self.assertIn('"@type":"Article"', page)
            self.assertNotIn('"@type":"TechArticle"', page)
            self.assertNotIn("BreadcrumbList", page)
            self.assertNotIn("FAQPage", page)

    def test_techarticle_adds_breadcrumb_and_faq(self):
        article = parse_front_matter(SAMPLE, "example.md")
        page = render_article(article, [article])
        self.assertIn('"@type":"TechArticle"', page)
        self.assertIn('"dependencies":"Go"', page)
        self.assertIn("BreadcrumbList", page)
        self.assertIn("https://dalgo.io/articles/", page)
        self.assertIn('"@type":"FAQPage"', page)
        self.assertIn("What is a database abstraction layer?", page)
        self.assertIn("keeps storage behind one API.", page)
        self.assertNotIn("Not a question", page.split("FAQPage", 1)[-1])
        self.assertNotIn("This section is not part of the FAQ.", page.split("FAQPage", 1)[-1])

    def test_techarticle_dependencies_can_be_overridden(self):
        source = SAMPLE.replace("schema: techarticle", "schema: techarticle\ndependencies: TypeScript", 1)
        article = parse_front_matter(source, "example.md")
        page = render_article(article, [article])
        self.assertIn('"dependencies":"TypeScript"', page)
        self.assertNotIn('"dependencies":"Go"', page)

    def test_faq_extractor_stops_at_the_next_h2(self):
        items = extract_faq(SAMPLE.split("---", 2)[-1])
        self.assertEqual(
            [question for question, _ in items],
            [
                "What is a database abstraction layer?",
                "Can the same code use two stores?",
            ],
        )
        self.assertEqual(items[0][1], "A database abstraction layer keeps storage behind one API.")
        self.assertIn("dal.DB", items[1][1])

    def test_index_defines_terms_and_groups_every_article_once(self):
        articles = load_articles()
        page = render_index(articles)
        self.assertEqual(len(re.findall(r"<h1\b", page)), 1)
        lede = re.search(r'<p class="hero-lede">(.*?)</p>', page, re.S).group(1)
        self.assertIn("database abstraction layer, or DAL", lede)
        self.assertIn("object-relational mapper", lede)
        self.assertIn("Structured Query Language", lede)
        self.assertIn("An adapter is the package", lede)
        self.assertIn("where a database driver is the better tool", lede)
        self.assertIn("one Markdown file in the site repository", lede)
        for heading in ("Getting started", "Adapters", "Transactions and patterns", "Comparisons"):
            self.assertIn(f"<h2>{heading}</h2>", page)
        for article in articles:
            self.assertEqual(page.count(f'href="{article.url_path}"'), 1, article.slug)
            self.assertIn(f"<h3>{article.title}</h3>", page)

    def test_abstraction_article_links_transactions_sqlc_and_orm_pages_in_place(self):
        articles = load_articles()
        article = next(item for item in articles if item.slug == "go-database-abstraction-layer")
        page = render_article(article, articles)
        self.assertIn(
            'That callback is the subject of <a href="/articles/go-database-transactions/">Database transactions in Go',
            page,
        )
        self.assertIn(
            'The choice among them is written up in <a href="/articles/dalgo-vs-sqlc/">DALgo vs sqlc vs ent vs bun',
            page,
        )
        self.assertIn(
            '<a href="/articles/go-orm-comparison-2026/">Go ORM and data-access libraries compared (2026)</a>',
            page,
        )
        self.assertIn("Those one-engine choices are compared in", page)
        self.assertIn("SaveUser writes inside the closure described in", page.replace("<code>", "").replace("</code>", ""))

    def test_unknown_schema_is_rejected(self):
        text = SAMPLE.replace("schema: techarticle", "schema: blog")
        with self.assertRaises(SystemExit):
            parse_front_matter(text, "example.md")


if __name__ == "__main__":
    unittest.main()
