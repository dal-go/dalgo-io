"""Extra explanation for the DataTug and film topic pages.

The home page keeps its short teasers. These strings are appended only when
the dedicated routes are rendered. Facts are limited to the DALgo, DataTug,
and film documentation named in the links.
"""
from __future__ import annotations

import re

# The opening sentences of each DataTug locale are the existing home-page claims.
_DATATUG_CLAIM = {
    "en": (
        '<a href="https://datatug.app">DataTug</a> helps developers explore database schemas, '
        "write and run queries, and understand their results. DALgo provides a data-access seam "
        "in DataTug\u2019s development ecosystem. Read "
        '<a href="https://datatug.app/en/under-the-hood/tools-we-built/">how DataTug\u2019s development tools were built</a>.'
    ),
    "ru": (
        '<a href="https://datatug.app">DataTug</a> помогает разработчикам изучать схемы баз данных, '
        "писать и запускать запросы и понимать их результаты. DALgo служит швом доступа к данным "
        "в среде разработки DataTug. Прочитайте, "
        '<a href="https://datatug.app/en/under-the-hood/tools-we-built/">как создавались инструменты разработки DataTug</a> '
        "(на английском)."
    ),
}

DATATUG = {
    "en": f"""<div class="topic-notes">
<p>A database abstraction layer, or DAL, is a library that lets application code store and load records, run queries, and use transactions without calling one database vendor\u2019s client. An adapter is the package that implements that interface for one store. SQL, short for Structured Query Language, is the language relational databases use for queries. An API, short for application programming interface, is the set of types and functions a program calls. DALgo is an <a href="https://github.com/dal-go/dalgo" rel="noopener">open-source</a> DAL for Go and TypeScript. {_DATATUG_CLAIM["en"]}</p>
<h2>What DataTug is</h2>
<p>The <a href="https://github.com/datatug/datatug" rel="noopener">DataTug repository</a> describes DataTug as a context-aware, semantic data exploration and troubleshooting environment across operational data sources. It says project files are stored as Git-native content and can be used from the terminal, the browser, and AI agents, and that the product turns distributed operational data into a navigable graph of meaning, relationships, and reusable queries. The same README names four surfaces: the DataTug CLI (a command-line interface, a terminal UI, and a local server started with <code>datatug serve</code> or <code>datatug demo</code>), the <a href="https://datatug.app" rel="noopener">web app</a>, <a href="https://github.com/datatug/datatug-core" rel="noopener">datatug-core</a>, the core Go engine, project model, and storage abstractions, and <a href="https://github.com/datatug/datatug-demo-projects" rel="noopener">datatug-demo-projects</a>, sample Git-native DataTug projects and datasets. The <a href="https://github.com/dal-go/dalgo#projects-using-dalgo" rel="noopener">DALgo README</a> lists DataTug among projects using DALgo, as a context-aware data viewer and collaborative query manager.</p>
<h2>Where DALgo sits</h2>
<p>The <a href="https://github.com/dal-go/dalgo#dalgo-in-datatug-development" rel="noopener">DALgo README</a> says DALgo provides the data-access seam in DataTug\u2019s development ecosystem. The <a href="https://datatug.app/en/under-the-hood/tools-we-built/#implement" rel="noopener">tools article</a> describes that job: DALgo gives Go code a shared API for records, queries, transactions, and access policies across adapters. An adapter reports a capability it cannot support, so differences between Firestore, SQL, and a test store stay visible. The article says DALgo was built because wiring business rules directly to Firestore, SQL, or a test store would duplicate that logic.</p>
<p>In datatug-core, <a href="https://github.com/datatug/datatug-core/tree/main/pkg/storage/dalgostore" rel="noopener"><code>pkg/storage/dalgostore</code></a> is the storage backend implemented via DALgo. Its <code>Store</code> is a <code>storage.Store</code> backed by a <code>dal.DB</code> the caller constructs and hands in. The package works over the DALgo interfaces. The caller supplies the <code>dal.DB</code>, so this package names no driver, and the same store code runs on any backend a <code>dal.DB</code> can front. Creating a project inserts one record inside a read-write transaction on that handle. A separate <a href="https://github.com/datatug/datatug-core/tree/main/pkg/storage/filestore" rel="noopener">filestore</a> driver keeps a project on the local filesystem. The module\u2019s <a href="https://github.com/datatug/datatug-core/blob/main/go.mod" rel="noopener"><code>go.mod</code></a> requires <code>github.com/dal-go/dalgo</code>. <a href="/articles/go-database-transactions/">Database transactions in Go: the closure pattern, read-only vs read-write</a> is the page about that closure.</p>
<p>The <a href="https://github.com/dal-go/dalgo-js#datatug-and-the-go-implementation" rel="noopener">TypeScript README</a> says that in DataTug, current DALgo work uses the Go implementation, and that <code>@dalgo/core</code> remains a separate codebase. The <a href="https://github.com/datatug/datatug-apps/blob/main/package.json" rel="noopener">datatug-apps</a> workspace, the browser workbench, also depends on <code>@dalgo/core</code>, on <code>@dalgo/adapter-runtime</code>, and on these adapters: <code>@dalgo/firestore</code>, <code>@dalgo/indexeddb</code>, <code>@dalgo/sqlite-sql</code>, <code>@dalgo/sqlite-wasm</code>, <code>@dalgo/dalgo2couchdb</code>, <code>@dalgo/dalgo2libsql</code>, and <code>@dalgo/dalgo2postgrest</code>. The manifest records the packages the workspace depends on. Which screens call which adapter is a separate fact, and this <code>package.json</code> does not record it.</p>
<p>The DataTug README says the design for session storage on OVDB (OpenVaultDB) is still in progress. The write-up is <a href="https://datatug.app/en/under-the-hood/ovdb-session-storage/" rel="noopener">Why DataTug uses OVDB for working context</a>.</p>
<h2>Queries</h2>
<p>The DataTug README points the web app at portable queries in <a href="https://tugql.org/" rel="noopener">TugQL</a>. TugQL gives DALgo structured queries a readable YAML representation. The Go package lives in <a href="https://github.com/dal-go/dalgo/tree/main/tugql" rel="noopener">dalgo/tugql</a>, and this site documents it at <a href="/tugql/">TugQL</a>. The tools article says older DataTug libraries and documents still use the former name DTQL, and that running a query on one database remains the adapter\u2019s job, with its limits made explicit. <a href="/queries/">Queries and schema</a> is the DALgo query page. On this site, <a href="/dtql/">/dtql/</a> redirects to TugQL.</p><p>For a practical explainer of the YAML query format, see <a href="/articles/what-is-tugql/">What is TugQL?</a></p>
<h2>Read next</h2>
<ul>
<li><a href="/go/">DALgo for Go</a> and <a href="/typescript/">DALgo for TypeScript</a></li>
<li><a href="/interfaces/">Interfaces</a> and <a href="/adapters/">Adapters and runtime support</a></li>
<li><a href="/articles/go-database-abstraction-layer/">Database abstraction layer in Go: what it is and when you need one</a></li>
<li><a href="/articles/why-use-dalgo/">Why use DALgo</a>, including how DataTug sits on the seam</li>
<li><a href="/articles/when-to-use-dalgo/">When to use DALgo, and when not to</a></li>
<li><a href="/articles/typescript-database-abstraction/">Database abstraction layer for TypeScript: @dalgo/core</a></li>
<li><a href="/articles/go-database-transactions/">Database transactions in Go: the closure pattern, read-only vs read-write</a></li>
</ul>
</div>""",
    "ru": f"""<div class="topic-notes">
<p>Слой абстракции базы данных (DAL, database abstraction layer) — это библиотека, которая позволяет коду приложения сохранять и загружать записи, выполнять запросы и пользоваться транзакциями, не вызывая клиента одного поставщика базы данных. Адаптер — пакет, который реализует этот интерфейс для одного хранилища. SQL (Structured Query Language) — язык запросов реляционных баз данных. API (application programming interface, интерфейс программирования) — набор типов и функций, которые вызывает программа. DALgo — <a href="https://github.com/dal-go/dalgo" rel="noopener">DAL с открытым исходным кодом</a> для Go и TypeScript. {_DATATUG_CLAIM["ru"]}</p>
<h2>Что такое DataTug</h2>
<p><a href="https://github.com/datatug/datatug" rel="noopener">Репозиторий DataTug</a> описывает DataTug как среду исследования и разбора операционных данных с учётом контекста и смысла. Файлы проекта хранятся как содержимое Git и доступны из терминала, браузера и AI-агентов; продукт собирает распределённые операционные данные в обозримый граф смысла, связей и повторно используемых запросов. Тот же README называет четыре поверхности: CLI DataTug (командная строка, терминальный интерфейс и локальный сервер — <code>datatug serve</code> или <code>datatug demo</code>), <a href="https://datatug.app" rel="noopener">веб-приложение</a>, <a href="https://github.com/datatug/datatug-core" rel="noopener">datatug-core</a> — ядро на Go, модель проекта и абстракции хранения, и <a href="https://github.com/datatug/datatug-demo-projects" rel="noopener">datatug-demo-projects</a> — примеры Git-проектов и наборов данных DataTug. <a href="https://github.com/dal-go/dalgo#projects-using-dalgo" rel="noopener">README DALgo</a> перечисляет DataTug среди проектов на DALgo: средство просмотра данных с учётом контекста и совместной работы с запросами.</p>
<h2>Где здесь DALgo</h2>
<p><a href="https://github.com/dal-go/dalgo#dalgo-in-datatug-development" rel="noopener">README DALgo</a> говорит, что DALgo даёт шов доступа к данным в среде разработки DataTug. <a href="https://datatug.app/en/under-the-hood/tools-we-built/#implement" rel="noopener">Статья об инструментах</a> (англ.) описывает ту же роль: DALgo даёт коду на Go общий API для записей, запросов, транзакций и политик доступа через адаптеры. Адаптер сообщает о возможности, которую не поддерживает, поэтому различия Firestore, SQL и тестового хранилища остаются видимыми. Статья объясняет, зачем появился DALgo: привязка бизнес-правил напрямую к Firestore, SQL или тестовому хранилищу дублировала бы одну и ту же логику.</p>
<p>В datatug-core пакет <a href="https://github.com/datatug/datatug-core/tree/main/pkg/storage/dalgostore" rel="noopener"><code>pkg/storage/dalgostore</code></a> — бэкенд хранения на DALgo. Его <code>Store</code> реализует <code>storage.Store</code> поверх <code>dal.DB</code>, который создаёт и передаёт вызывающий код. Пакет работает через интерфейсы DALgo. Вызывающий код передаёт <code>dal.DB</code>, поэтому пакет не называет драйвер, и тот же код хранилища работает на любом бэкенде, который можно поставить за <code>dal.DB</code>. Создание проекта вставляет одну запись внутри транзакции чтения и записи. Отдельный драйвер <a href="https://github.com/datatug/datatug-core/tree/main/pkg/storage/filestore" rel="noopener">filestore</a> хранит проект в локальной файловой системе. <a href="https://github.com/datatug/datatug-core/blob/main/go.mod" rel="noopener"><code>go.mod</code></a> модуля требует <code>github.com/dal-go/dalgo</code>. Про замыкание транзакции — статья <a href="/articles/go-database-transactions/">Database transactions in Go: the closure pattern, read-only vs read-write</a> (англ.).</p>
<p><a href="https://github.com/dal-go/dalgo-js#datatug-and-the-go-implementation" rel="noopener">README TypeScript</a> говорит, что текущая работа DataTug с DALgo идёт на реализации для Go, а <code>@dalgo/core</code> остаётся отдельной кодовой базой. Рабочее пространство <a href="https://github.com/datatug/datatug-apps/blob/main/package.json" rel="noopener">datatug-apps</a>, браузерный верстак, также зависит от <code>@dalgo/core</code>, от <code>@dalgo/adapter-runtime</code> и от этих адаптеров: <code>@dalgo/firestore</code>, <code>@dalgo/indexeddb</code>, <code>@dalgo/sqlite-sql</code>, <code>@dalgo/sqlite-wasm</code>, <code>@dalgo/dalgo2couchdb</code>, <code>@dalgo/dalgo2libsql</code> и <code>@dalgo/dalgo2postgrest</code>. Манифест перечисляет пакеты, от которых зависит пространство. Какие экраны вызывают какой адаптер — отдельный факт, и этот <code>package.json</code> его не фиксирует.</p>
<p>README DataTug говорит, что проект хранения сессий на OVDB (OpenVaultDB) ещё в работе. Описание — в статье <a href="https://datatug.app/en/under-the-hood/ovdb-session-storage/" rel="noopener">Why DataTug uses OVDB for working context</a> (англ.).</p>
<h2>Запросы</h2>
<p>README DataTug связывает веб-приложение с переносимыми запросами <a href="https://tugql.org/" rel="noopener">TugQL</a>. TugQL задаёт структурированным запросам DALgo читаемое представление YAML. Пакет на Go живёт в <a href="https://github.com/dal-go/dalgo/tree/main/tugql" rel="noopener">dalgo/tugql</a>, а этот сайт описывает его на странице <a href="/tugql/">TugQL</a>. Статья об инструментах говорит, что старые библиотеки и документы DataTug всё ещё используют прежнее имя DTQL, а выполнение запроса на конкретной базе остаётся делом адаптера, с явными пределами. Страница запросов DALgo — <a href="/ru/queries/">Запросы и схема</a>. На этом сайте <a href="/dtql/">/dtql/</a> перенаправляет на TugQL.</p>
<h2>Дальше</h2>
<ul>
<li><a href="/ru/go/">DALgo для Go</a> и <a href="/ru/typescript/">DALgo для TypeScript</a></li>
<li><a href="/ru/interfaces/">Интерфейсы</a> и <a href="/ru/adapters/">Адаптеры и среды выполнения</a></li>
<li><a href="/articles/go-database-abstraction-layer/">Database abstraction layer in Go: what it is and when you need one</a> (англ.)</li>
<li><a href="/articles/why-use-dalgo/">Why use DALgo</a> (англ.), в том числе о том, как DataTug стоит на этом шве</li>
<li><a href="/articles/when-to-use-dalgo/">When to use DALgo, and when not to</a> (англ.)</li>
<li><a href="/articles/typescript-database-abstraction/">Database abstraction layer for TypeScript: @dalgo/core</a> (англ.)</li>
<li><a href="/articles/go-database-transactions/">Database transactions in Go: the closure pattern, read-only vs read-write</a> (англ.)</li>
</ul>
</div>""",
}

FILM_LEAD = {
    "en": (
        '<p class="topic-lead">A database abstraction layer, or DAL, is a library that sits between '
        "application code and a database, so the program can store and load records without calling "
        "one vendor\u2019s client. An adapter is the package that implements that interface for one "
        "kind of store. These films are the short introduction to DALgo, an "
        '<a href="https://github.com/dal-go/dalgo" rel="noopener">open-source</a> DAL for Go and '
        "TypeScript: one interface, with the database behind an adapter.</p>"
    ),
    "ru": (
        '<p class="topic-lead">Слой абстракции базы данных (DAL, database abstraction layer) — это '
        "библиотека между кодом приложения и базой данных: программа сохраняет и загружает записи, "
        "не вызывая клиента одного поставщика. Адаптер — пакет, который реализует этот интерфейс для "
        "одного хранилища. DALgo — такой слой с "
        '<a href="https://github.com/dal-go/dalgo" rel="noopener">открытым исходным кодом</a> для Go и '
        "TypeScript: один интерфейс, а база данных остаётся за адаптером. На этой странице русский "
        "разбор: тот же код, другой адаптер.</p>"
    ),
}

FILM_MORE = {
    "en": """<div class="topic-notes">
<h2>What these films are</h2>
<p>The <a href="https://github.com/dal-go/dalgo#video" rel="noopener">DALgo repository</a> publishes the films. The first is the pitch <a href="https://youtu.be/w0ARYlWoG9g" rel="noopener">DALgo: one interface for every database</a> (1:19), also captioned \u201cDALgo in 79 seconds\u201d. The short pitch on this page is that film: one Go interface, any database behind it. The second is the developer walkthrough <a href="https://youtu.be/wtkqlcjfzQA" rel="noopener">How it works: swap the adapter</a> (1:45): the same code, a different adapter. Pressing play loads the video from YouTube (youtube-nocookie.com). Until then, the page makes no request to YouTube.</p>
<p>The Russian walkthrough (1:57) is on <a href="/ru/film/">the Russian film page</a>. The DALgo README lists it as <a href="https://youtu.be/ekU0IUfgkGY" rel="noopener">the Russian version</a>.</p>
<h2>The same idea in the docs</h2>
<p>An adapter is what you swap. Application code keeps calling the DAL, and <code>main</code> passes another implementation of <code>dal.DB</code>. The written definition is <a href="/articles/go-database-abstraction-layer/">Database abstraction layer in Go: what it is and when you need one</a>. <a href="/go/">DALgo for Go</a> is the overview, <a href="/interfaces/">Interfaces</a> is the handle, and <a href="/adapters/">Adapters and runtime support</a> is the matrix of what each backend implements. <a href="/quickstart/">Quick Start</a> opens a database locally. <a href="/articles/switch-postgres-to-firestore/">Switching between PostgreSQL and Firestore in Go without rewriting business code</a> is the written walkthrough of keeping one repository and opening it on more than one store. <a href="/articles/why-use-dalgo/">Why use DALgo</a> is the longer case, and <a href="/articles/when-to-use-dalgo/">When to use DALgo, and when not to</a> is the limit list.</p>
<p>The core README states the limit in plain language: DALgo does not try to hide every database difference, and an adapter can return <code>dal.ErrNotSupported</code>.</p>
</div>""",
    "ru": """<div class="topic-notes">
<h2>Что это за фильм</h2>
<p>Фильмы опубликованы в разделе Video <a href="https://github.com/dal-go/dalgo#video" rel="noopener">репозитория DALgo</a>. На этой странице русская версия (1:57); README указывает её как <a href="https://youtu.be/ekU0IUfgkGY" rel="noopener">русскую версию</a>. Короткий фильм: тот же код, другой адаптер. Нажатие на кнопку загружает видео с YouTube (youtube-nocookie.com). До этого страница не обращается к YouTube.</p>
<p>Английская страница <a href="/film/">DALgo films</a> показывает два фильма: питч <a href="https://youtu.be/w0ARYlWoG9g" rel="noopener">DALgo: one interface for every database</a> (1:19) и разбор <a href="https://youtu.be/wtkqlcjfzQA" rel="noopener">How it works: swap the adapter</a> (1:45).</p>
<h2>Та же идея в документации</h2>
<p>Меняют адаптер. Код приложения продолжает вызывать DAL, а <code>main</code> передаёт другую реализацию <code>dal.DB</code>. Определение слоя — в статье <a href="/articles/go-database-abstraction-layer/">Database abstraction layer in Go: what it is and when you need one</a> (англ.). Обзор — <a href="/ru/go/">DALgo для Go</a>, контракт — <a href="/ru/interfaces/">Интерфейсы</a>, возможности бэкендов — <a href="/ru/adapters/">Адаптеры и среды выполнения</a>. Локальный старт — <a href="/ru/quickstart/">Быстрый старт</a>. Письменный разбор одного репозитория на разных хранилищах — статья <a href="/articles/switch-postgres-to-firestore/">Switching between PostgreSQL and Firestore in Go without rewriting business code</a> (англ.). Зачем нужен слой — <a href="/articles/why-use-dalgo/">Why use DALgo</a>, границы — <a href="/articles/when-to-use-dalgo/">When to use DALgo, and when not to</a> (обе на английском).</p>
<p>README ядра формулирует границу прямо: DALgo не пытается скрыть все различия баз данных, и адаптер может вернуть <code>dal.ErrNotSupported</code>.</p>
</div>""",
}


def _replace_first_paragraph(body: str, replacement: str) -> str:
    updated, count = re.subn(r"<p>[\s\S]*?</p>", replacement, body, count=1)
    if count != 1:
        raise SystemExit("datatug page: expected one opening paragraph to replace")
    return updated


def _insert_before_section_close(body: str, extra: str) -> str:
    close = body.rfind("</section>")
    if close < 0:
        raise SystemExit("film page: section has no closing tag")
    div = body.rfind("</div>", 0, close)
    if div < 0:
        return body[:close] + extra + body[close:]
    return body[:div] + extra + "\n" + body[div:]


def explain_topic(slug: str, locale: str, body: str) -> str:
    if slug == "datatug":
        return _replace_first_paragraph(body, DATATUG[locale])
    if slug == "film":
        if "</h1>" not in body:
            raise SystemExit("film page: expected an h1 before the explanation")
        body = body.replace("</h1>", "</h1>\n      " + FILM_LEAD[locale], 1)
        return _insert_before_section_close(body, FILM_MORE[locale])
    return body
