import json
import re
import unittest
from pathlib import Path
from unittest.mock import patch

import render_site as site
from site_pages import adapter_inventory
from site_shell import TITLES, title, theme_styles


class TopicPages(unittest.TestCase):
    def test_every_topic_has_both_locales_with_unique_metadata(self):
        outputs = site.build()
        for locale in ('en', 'ru'):
            for slug in TITLES:
                path = site.PUBLIC / ('ru' if locale == 'ru' else '') / slug / 'index.html'
                page = outputs[path]
                self.assertIn(f'<html lang="{locale}">', page)
                self.assertEqual(len(re.findall(r'<h1\b', page)), 1, (locale, slug))
                self.assertIn(title(slug, locale), page)
                route = ('/ru/' if locale == 'ru' else '/') + slug + '/'
                self.assertIn(f'<link rel="canonical" href="https://dalgo.io{route}"', page)
                self.assertIn(f'hreflang="ru" href="https://dalgo.io/ru/{slug}/"', page)
                self.assertIn(f'hreflang="en" href="https://dalgo.io/{slug}/"', page)
                nav = re.search(r'<nav class="AppHeader-nav"[^>]*>(.*?)</nav>', page, re.S)[1]
                self.assertEqual(len(re.findall('<a ', nav)), 4)
                self.assertIn('data-theme-switch', page)
                self.assertNotIn('cytoscape', page)

    def test_home_preserves_anchors_and_links_to_each_topic(self):
        outputs = site.build()
        for locale in ('en', 'ru'):
            page = outputs[site.LOCALE_INFO[locale]['out']]
            prefix = '/ru/' if locale == 'ru' else '/'
            for slug in TITLES:
                self.assertIn(f'href="{prefix}{slug}/"', page)
            for anchor in ('adapters', 'typescript', 'quickstart', 'collections', 'interfaces', 'queries'):
                self.assertIn(f'id="{anchor}"', page)
            self.assertIn('dalgo-theme-change', page)
            self.assertIn('diagramStyles()', page)

    def test_sitemap_includes_new_routes_without_previous_generated_files(self):
        planned = {site.PUBLIC / prefix / slug / 'index.html' for prefix in ('', 'ru') for slug in TITLES}
        with patch.object(Path, 'rglob', return_value=iter([])):
            xml = site.sitemap(planned)
        for slug in TITLES:
            self.assertIn(f'<loc>https://dalgo.io/{slug}/</loc>', xml)
            self.assertIn(f'<loc>https://dalgo.io/ru/{slug}/</loc>', xml)

    def test_matrix_keeps_languages_and_runtimes_separate(self):
        inventory = adapter_inventory(site.SRC / 'adapter-status.json')
        self.assertGreaterEqual(len(inventory['adapters']), 49)
        by_id = {row['id']: row for row in inventory['adapters']}
        self.assertIn('supabase', by_id)
        self.assertIn('turso', by_id)
        self.assertEqual(len(inventory['capabilityMatrix']['requestedProviders']), 20)
        outputs = site.build()
        for locale, prefix in (('en', ''), ('ru', 'ru')):
            page = outputs[site.PUBLIC / prefix / 'adapters/index.html']
            self.assertEqual(page.count('<details class="cap-adapter"'), len(inventory['adapters']))
            self.assertIn('TypeScript · Node.js', page)
            self.assertIn('TypeScript · ' + ('browser' if locale == 'en' else 'браузер'), page)
            self.assertNotIn('name="accordion"', page)
        self.assertEqual(json.loads(outputs[site.PUBLIC / 'adapters/status.json']), inventory)

    def test_quick_start_has_working_setup_for_both_languages(self):
        page = site.build()[site.PUBLIC / 'quickstart/index.html']
        self.assertIn('go get github.com/dal-go/dalgo', page)
        self.assertIn('npm install @dalgo/core@0.8.1 @dalgo/indexeddb@0.4.1', page)
        self.assertIn('await import(', page)
        self.assertIn('runReadwriteTransaction', page)
        self.assertNotIn('{{', page)

    def test_manual_pages_and_generated_articles_share_the_theme(self):
        outputs = site.build()
        for path in ('privacy/index.html', 'tugql/index.html', 'tugql/examples/index.html'):
            self.assertIn('data-theme-switch', outputs[site.PUBLIC / path])
        from render_articles import load_articles, render_article
        articles = load_articles()
        for article in articles:
            self.assertIn('data-theme-switch', render_article(article, articles))

    def test_datatug_and_film_pages_explain_the_products_and_keep_the_teasers(self):
        outputs = site.build()
        home = outputs[site.PUBLIC / "index.html"]
        russian_home = outputs[site.PUBLIC / "ru" / "index.html"]
        datatug = outputs[site.PUBLIC / "datatug" / "index.html"]
        russian_datatug = outputs[site.PUBLIC / "ru" / "datatug" / "index.html"]
        film = outputs[site.PUBLIC / "film" / "index.html"]
        russian_film = outputs[site.PUBLIC / "ru" / "film" / "index.html"]

        self.assertIn("database abstraction layer, or DAL", datatug)
        self.assertIn("Structured Query Language", datatug)
        self.assertIn("application programming interface", datatug)
        self.assertIn("helps developers explore database schemas, write and run queries, and understand their results", datatug)
        self.assertIn("data-access seam in DataTug\u2019s development ecosystem", datatug)
        self.assertIn("how DataTug\u2019s development tools were built", datatug)
        self.assertIn("https://github.com/datatug/datatug-core/tree/main/pkg/storage/dalgostore", datatug)
        self.assertIn("https://github.com/dal-go/dalgo-js#datatug-and-the-go-implementation", datatug)
        self.assertIn('href="/articles/why-use-dalgo/"', datatug)
        self.assertIn('href="/articles/go-database-transactions/"', datatug)
        self.assertIn('href="/tugql/"', datatug)
        self.assertIn("names four surfaces", datatug)
        self.assertIn("https://github.com/datatug/datatug-demo-projects", datatug)
        self.assertNotIn("three surfaces", datatug)
        for package in (
            "@dalgo/adapter-runtime",
            "@dalgo/firestore",
            "@dalgo/indexeddb",
            "@dalgo/sqlite-sql",
            "@dalgo/sqlite-wasm",
            "@dalgo/dalgo2couchdb",
            "@dalgo/dalgo2libsql",
            "@dalgo/dalgo2postgrest",
        ):
            self.assertIn(package, datatug)
        self.assertIn("still in progress", datatug)
        self.assertNotIn("dalgostore", home)
        self.assertNotIn("youtu.be", home)

        self.assertIn("Слой абстракции базы данных (DAL, database abstraction layer)", russian_datatug)
        self.assertIn("помогает разработчикам изучать схемы баз данных", russian_datatug)
        self.assertIn("швом доступа к данным в среде разработки DataTug", russian_datatug)
        self.assertIn("называет четыре поверхности", russian_datatug)
        self.assertIn("datatug-demo-projects", russian_datatug)
        self.assertIn("@dalgo/dalgo2postgrest", russian_datatug)
        self.assertNotIn("три поверхности", russian_datatug)
        self.assertNotIn("dalgostore", russian_home)

        lead = re.search(r'<p class="topic-lead">(.*?)</p>', film, re.S).group(1)
        self.assertIn("database abstraction layer, or DAL", lead)
        self.assertIn("An adapter is the package", lead)
        self.assertLess(film.find('class="topic-lead"'), film.find('class="section-kicker"'))
        self.assertIn("one Go interface, any database behind it", film)
        self.assertIn("the same code, a different adapter", film)
        self.assertIn("youtube-nocookie.com", film)
        self.assertIn("Until then, the page makes no request to YouTube", film)
        self.assertIn("https://youtu.be/w0ARYlWoG9g", film)
        self.assertIn("https://youtu.be/wtkqlcjfzQA", film)
        self.assertIn("https://github.com/dal-go/dalgo#video", film)
        self.assertIn('href="/articles/go-database-abstraction-layer/"', film)
        self.assertIn('href="/articles/switch-postgres-to-firestore/"', film)
        self.assertIn('href="/adapters/"', film)
        self.assertIn("dal.ErrNotSupported", film)
        self.assertEqual(len(re.findall(r"<h1\b", film)), 1)
        self.assertEqual(re.findall(r'data-video-id="([^"]+)"', film), ["w0ARYlWoG9g", "wtkqlcjfzQA"])

        russian_lead = re.search(r'<p class="topic-lead">(.*?)</p>', russian_film, re.S).group(1)
        self.assertIn("Слой абстракции базы данных (DAL, database abstraction layer)", russian_lead)
        self.assertIn("тот же код, другой адаптер", russian_film)
        self.assertIn("youtube-nocookie.com", russian_film)
        self.assertEqual(re.findall(r'data-video-id="([^"]+)"', russian_film), ["ekU0IUfgkGY"])
        self.assertIn('href="/film/"', russian_film)

    def test_explicit_dark_feedback_palette_preserves_conditional_banner_position(self):
        css = theme_styles((site.PUBLIC / 'styles.css').read_text(encoding='utf-8'))
        rule = re.search(r':root\[data-theme="dark"\] \.site-feedback button\{([^}]+)\}', css)[1]
        self.assertIn('background: #293d32', rule)
        self.assertIn('color: #e2efd4', rule)
        self.assertNotIn('bottom:', rule)


if __name__ == '__main__':
    unittest.main()
