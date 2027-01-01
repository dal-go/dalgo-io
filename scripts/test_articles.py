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
            self.assertIn('"name":"Sneat Co."', page)
            self.assertNotIn('"name":"DALgo","url":"https://dalgo.io/"', page)
            self.assertNotIn('"@type":"TechArticle"', page)
            self.assertNotIn("BreadcrumbList", page)
            self.assertNotIn("FAQPage", page)

    def test_techarticle_adds_breadcrumb_and_faq(self):
        article = parse_front_matter(SAMPLE, "example.md")
        page = render_article(article, [article])
        self.assertIn('"@type":"TechArticle"', page)
        self.assertIn('"dependencies":"Go"', page)
        self.assertIn(
            '"publisher":{"@type":"Organization","@id":"https://dalgo.io/#organization","name":"Sneat Co.","url":"https://sneat.co/"}',
            page,
        )
        self.assertNotIn('"publisher":{"@type":"Organization","name":"DALgo"', page)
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

    def test_updated_front_matter_sets_date_modified_only(self):
        source = SAMPLE.replace("date: 2026-11-07", "date: 2026-11-07\nupdated: 2026-12-11", 1)
        article = parse_front_matter(source, "example.md")
        page = render_article(article, [article])
        self.assertIn('"datePublished":"2026-11-07"', page)
        self.assertIn('"dateModified":"2026-12-11"', page)
        self.assertIn('datetime="2026-11-07"', page)
        self.assertIn("Updated <time datetime=\"2026-12-11\">11 December 2026</time>", page)
        self.assertIn('article:modified_time" content="2026-12-11"', page)
        self.assertIn('article:published_time" content="2026-11-07"', page)

    def test_updated_before_the_published_date_is_rejected(self):
        source = SAMPLE.replace("date: 2026-11-07", "date: 2026-11-07\nupdated: 2026-01-01", 1)
        with self.assertRaises(SystemExit):
            parse_front_matter(source, "example.md")

    def test_abstraction_article_defines_the_data_abstraction_layer(self):
        articles = load_articles()
        article = next(item for item in articles if item.slug == "go-database-abstraction-layer")
        self.assertEqual(article.date.isoformat(), "2026-11-07")
        self.assertEqual(article.updated.isoformat(), "2026-12-30")
        self.assertGreaterEqual(len(article.description), 120)
        self.assertLessEqual(len(article.description), 160)
        self.assertIn("data abstraction layer", article.description)
        page = render_article(article, articles)
        prose = page.split('<div class="article-prose">', 1)[1]
        first = prose.split("</p>", 1)[0]
        self.assertIn("data abstraction layer", first)
        self.assertIn("database abstraction layer", first)
        self.assertIn("object-relational mapper", first)
        self.assertIn("Structured Query Language", first)
        self.assertIn("create, read, update, and delete", first)
        self.assertIn(
            'id="data-abstraction-layer-database-abstraction-layer-data-access-layer-same-thing"',
            page,
        )
        self.assertIn("What is a data abstraction layer?", page)
        self.assertIn("Is a data access layer the same as a database abstraction layer?", page)
        faq = page.split('"@type":"FAQPage"', 1)[1]
        self.assertIn("What is a data abstraction layer?", faq)
        self.assertIn("Is a data access layer the same as a database abstraction layer?", faq)
        self.assertNotIn("golang orm comparison", page)
        self.assertIn(
            'and in <a href="/articles/go-orm-comparison-2026/">Go ORM and data-access libraries compared (2026)</a>, which sets GORM, ent, bun, sqlc, sqlx, and <code>database/sql</code> side by side.',
            page,
        )
        self.assertIn("sqlc transactions", page)
        self.assertIn('"datePublished":"2026-11-07"', page)
        self.assertIn('"dateModified":"2026-12-30"', page)

    def test_typescript_article_covers_plugins_and_addons(self):
        articles = load_articles()
        article = next(item for item in articles if item.slug == "typescript-database-abstraction")
        self.assertEqual(article.date.isoformat(), "2026-11-27")
        self.assertEqual(article.updated.isoformat(), "2027-01-01")
        self.assertGreaterEqual(len(article.description), 120)
        self.assertLessEqual(len(article.description), 160)
        self.assertIn("plugins", article.description)
        self.assertIn("models records and queries", article.description)
        self.assertIn("Kysely vs Drizzle", article.description)
        self.assertEqual(article.title, "Database abstraction layer for TypeScript: @dalgo/core")
        page = render_article(article, articles)
        prose = page.split('<div class="article-prose">', 1)[1]
        first = prose.split("</p>", 1)[0]
        self.assertIn("database abstraction layer, or DAL", first)
        self.assertIn("object-relational mapper", first)
        self.assertIn("Structured Query Language", first)
        self.assertIn("create, read, update, and delete", first)
        self.assertIn("software development kit", first)
        self.assertIn("plugins and add-ons", first)
        self.assertIn(
            'id="plugins-and-add-ons-how-backends-plug-into-dalgo-core"',
            page,
        )
        self.assertIn("no plugin registry", page)
        self.assertIn("Prisma ORM 8", page)
        self.assertIn("implements Database", page)
        self.assertIn("KyselyPlugin", page)
        self.assertIn("Does @dalgo/core have plugins or add-ons?", page)
        faq = page.split('"@type":"FAQPage"', 1)[1]
        self.assertIn("Does @dalgo/core have plugins or add-ons?", faq)
        self.assertIn('"datePublished":"2026-11-27"', page)
        self.assertIn('"dateModified":"2027-01-01"', page)


if __name__ == "__main__":
    unittest.main()
