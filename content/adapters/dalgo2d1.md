---
title: "Cloudflare D1 in Go with DALgo: the dalgo2d1 adapter"
slug: dalgo2d1
date: 2026-12-10
updated: 2026-12-28
description: "Cloudflare D1 in Go with DALgo: dalgo2d1 is a read-only adapter that sends typed JSON queries to a Worker and implements dal.ReadSession."
summary: dalgo2d1 is the read-only Go adapter for Cloudflare D1. It implements dal.ReadSession, posts allowlisted JSON queries to a Worker, and does not send SQL or implement dal.DB.
order: 5
schema: techarticle
repo: https://github.com/dal-go/dalgo2d1
matrix: cloudflare-d1
---

[DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) database abstraction layer for [Go](https://go.dev/); the Go module is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo). A DAL, short for [database abstraction layer](/articles/go-database-abstraction-layer/), is a library that sits between application code and a database so the program can store and load records without calling one vendor's client. An adapter is the package that implements that interface for one store. [Cloudflare D1](https://developers.cloudflare.com/d1/) is Cloudflare's managed, serverless database with SQLite's SQL semantics and Worker and HTTP API access. SQL is short for Structured Query Language. HTTP is short for Hypertext Transfer Protocol. An API is an application programming interface. [`dalgo2d1`](https://github.com/dal-go/dalgo2d1) is the [MIT-licensed](https://github.com/dal-go/dalgo2d1/blob/main/LICENSE) read-only D1 adapter for DALgo. [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), short for create, read, update, and delete, names the four record operations; this module implements the read.

This page is the reference for [`github.com/dal-go/dalgo2d1`](https://github.com/dal-go/dalgo2d1). [Cloudflare D1 from Go with DALgo](/articles/cloudflare-d1-go/) is the walkthrough, including the plain D1 HTTP query API and the SQLite rehearsal. The [adapter matrix](/adapters/#adapter-cloudflare-d1) is the inventory row. [SQLite in Go with DALgo: pure-Go dalgo2sqlite adapter](/adapters/dalgo2sqlite/) is the in-process engine that accepted the same read functions. The [quick start](/quickstart/) and the [FAQ](/faq/) are the shorter product pages.

## What dalgo2d1 is

The module README calls dalgo2d1 a read-only adapter. Its package comment says it never accepts or sends SQL text. `New(baseURL, schema, options...)` returns a `*Database`. Compile-time assertions in `query.go` require `*Database` to be a `dal.ReadSession` and a `dal.QueryExecutor`. Assigning `*Database` to `dal.DB` does not compile. The compiler, on 10 December 2026, named the missing method `Adapter`. There is no `Close` method.

The README's first sentence names DALgo v0.90.2. `go.mod` at the commit below requires [dalgo v0.105.0](https://github.com/dal-go/dalgo/tree/v0.105.0) and [record `v0.1.6-0.20261201094123-a7001b3b931a`](https://github.com/dal-go/record/commit/a7001b3b931a). The `go` line is 1.27.0. The repository had no Git tags on 10 December 2026. The check used commit [`0b4593288c34c33b8b4595a9b2d47fdaa45576da`](https://github.com/dal-go/dalgo2d1/commit/0b4593288c34c33b8b4595a9b2d47fdaa45576da) and the pseudo-version `v0.0.0-20261206023145-0b4593288c34`. `go test` in the module passed that day.

```text
go get github.com/dal-go/dalgo2d1@v0.0.0-20261206023145-0b4593288c34
```

## How it connects

`New` requires an absolute HTTPS URL with no user info, query, or fragment. Loopback HTTP is allowed only with `WithInsecureLoopbackForTesting`. The client then calls `GET /v1/metadata` and `POST /v1/query` on that origin. The query JSON has `version`, `collection`, optional `columns`, `filters`, `orders`, `limit`, and `offset`. Protocol version in the source is 1.

`WithBearerToken` sets `Authorization: Bearer`. `WithExpectedSchemaVersion` and `WithExpectedSeedVersion` set `X-Dalgo-Schema-Version` and `X-Dalgo-Seed-Version`. `WithDatabaseID` checks database-qualified collection references. `WithPageSize` must be from 1 to 1000; the default is 100. The module README says that 100 matches the Worker's default query cap, and that a custom value must not exceed the Worker's configured limit. `createD1ReadHandler` sets `maxQueryLimit` to 100 when the option is omitted, and rejects a request limit above that cap. The `@dalgo/d1` README says the query page size is bounded. `WithMaxRows` defaults to 10,000. `WithMaxResponseBytes` defaults to 16 MiB. `WithHTTPClient` keeps the caller's transport and disables redirects. A client without a timeout gets 20 seconds.

The Go repository does not include the Worker. `createD1ReadHandler` in [`@dalgo/d1`](https://github.com/dal-go/dalgo-http-adapters/blob/31ad826e925348826e9a47ad962e897d7ece60d0/packages/d1/README.md) is the documented handler for these two routes. That README says the handler compiles leaf queries to SQLite SQL on a D1 binding and rejects caller SQL. This page did not run the Go client against that handler. Cloudflare's own [HTTP query API](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/) is a different request: it posts SQL to `https://api.cloudflare.com/client/v4/accounts/{account_id}/d1/database/{database_id}/query`. [Cloudflare D1 from Go with DALgo](/articles/cloudflare-d1-go/) shows that call beside this adapter.

## What the read API accepts

`Get`, `Exists`, and `GetMulti` read allowlisted collections that have a primary key. `GetMulti` issues one `Get` per record and skips `record.IsNotFound`. A missing row from `Get` is `dal.NewErrNotFoundByKey`. Parent keys and keyless collections fail `Get` and `Exists` with `dal.ErrNotSupported` before HTTP. Composite keys use `record.FieldVal` values, and the filters are emitted in `PrimaryKey` order.

`ExecuteQueryToRecordsReader` and `ExecuteQueryToRecordsetReader` accept one flat collection. Finish the builder with `SelectIntoRecord`, `SelectColumns`, `SelectKeysOnly`, or `SelectIntoRecordset`; those return a `dal.StructuredQuery`, which is a `dal.Query`. Filters are AND of direct field comparisons: `==`, `!=`, `<`, `<=`, `>`, `>=`, `in`, and `not-in`, plus null checks. An `in` list holds 1 to 100 values, and a query binds at most 100 filter values. Ordering, limit, and offset are supported. Projection is a direct field or an unaliased wildcard. Joins, `GROUP BY`, `HAVING`, OR, cursors, and SQL text return `dal.ErrNotSupported`. The join message says DALgo federation should evaluate it. The module test `TestDALgoFederatedJoinAndAggregateOverPagedHTTPLeaves` does that with `dal.ExecuteFederatedQuery` and two `*Database` values.

Unbounded scans page in primary-key order. The README says those pages are not a snapshot. A result over `WithMaxRows` is `ErrResultTooLarge`. A pinned version that the Worker rejects is `ErrVersionMismatch`. `Metadata` checks the allowlist against `GET /v1/metadata`.

BLOB columns named in `BlobColumns` use `{"$type":"blob","base64":"..."}`. Integers have to fit in JavaScript's safe range, `1<<53 - 1`. A `time.Time` filter is an RFC 3339 nanosecond string. Response dates stay strings, which is what the README says.

## A short read example

The functions below are the ones [the article](/articles/cloudflare-d1-go/) ran. `OpenD1` was called with an HTTPS URL and sent no request. `LoadCustomer` and `ListCustomers` ran against `httptest` with `WithInsecureLoopbackForTesting`, and against [dalgo2sqlite](/adapters/dalgo2sqlite/) v0.6.10 on `:memory:`. They were not pointed at a live D1 database.

```go
package customers

import (
	"context"
	"errors"

	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/dalgo2d1"
	"github.com/dal-go/record"
)

func customerSchema() dalgo2d1.Schema {
	return dalgo2d1.Schema{
		"Customer": {
			Columns:    []string{"id", "name"},
			PrimaryKey: []string{"id"},
		},
	}
}

func OpenD1(baseURL string) (*dalgo2d1.Database, error) {
	return dalgo2d1.New(baseURL, customerSchema(), dalgo2d1.WithDatabaseID("northwind-d1"))
}

func LoadCustomer(ctx context.Context, session dal.ReadSession, id string) (map[string]any, error) {
	loaded := record.NewRecordWithData(record.NewKeyWithID("Customer", id), map[string]any{})
	if err := session.Get(ctx, loaded); err != nil {
		return nil, err
	}
	data, ok := loaded.Data().(map[string]any)
	if !ok {
		return nil, errors.New("customer data is not a map")
	}
	return data, nil
}

func ListCustomers(ctx context.Context, session dal.ReadSession) ([]map[string]any, error) {
	query := dal.From(dal.NewRootCollectionRef("Customer", "")).NewQuery().
		WhereField("name", dal.Equal, "Ada").
		OrderBy(dal.AscendingField("id")).
		Limit(20).
		SelectIntoRecord(nil)
	reader, err := session.ExecuteQueryToRecordsReader(ctx, query)
	if err != nil {
		return nil, err
	}
	defer reader.Close()
	var out []map[string]any
	for {
		rec, err := reader.Next()
		if errors.Is(err, dal.ErrNoMoreRecords) {
			return out, nil
		}
		if err != nil {
			return nil, err
		}
		data, ok := rec.Data().(map[string]any)
		if !ok {
			return nil, errors.New("customer row is not a map")
		}
		out = append(out, data)
	}
}

func Missing(err error) bool { return record.IsNotFound(err) }
```

## When to choose this adapter

Choose dalgo2d1 when the rows already live in D1 and the Go code should read them through `dal.ReadSession`, with the SQL kept on a Worker that speaks this protocol. Choose the [D1 HTTP API](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/) when the Go process should send SQL itself. Choose [dalgo2sqlite](/adapters/dalgo2sqlite/) when the database should be an in-process SQLite file, including writes and `RunReadwriteTransaction`. [Using multiple databases in one Go service with DALgo](/articles/multi-database-go/) is the shape where this read session sits beside another handle.

The [adapter matrix](/adapters/#adapter-cloudflare-d1) leaves the Go cells for read, write, queries, transactions, and schema discovery unverified. The earlier inventory note lists point-read, structured-query, and schema, and points at commit `b3d857b761674d2af2ef86a9d3945ef24444b707`. This page does not rewrite that row.

## FAQ

### What is dalgo2d1?

dalgo2d1 is the read-only Go adapter that reads Cloudflare D1 through a Worker JSON protocol. `New` returns a `*Database` that implements `dal.ReadSession`. The module is [`github.com/dal-go/dalgo2d1`](https://github.com/dal-go/dalgo2d1). [Cloudflare D1 from Go with DALgo](/articles/cloudflare-d1-go/) is the longer page.

### Does dalgo2d1 call the D1 HTTP API?

The client calls `GET /v1/metadata` and `POST /v1/query` on the base URL you pass to `New`. The body is typed JSON for one allowlisted collection. Cloudflare's HTTP query API is `POST /accounts/{account_id}/d1/database/{database_id}/query` with a SQL string. This module does not build that request.

### Can dalgo2d1 write or take part in a DALgo transaction?

`*Database` has no insert, update, delete, or `RunReadwriteTransaction` method, and it does not implement `dal.DB`. D1's own Worker [`batch()`](https://developers.cloudflare.com/d1/worker-api/d1-database/#batch) is a SQL transaction on the binding. That call is outside this package. [Database transactions in Go](/articles/go-database-transactions/) covers adapters that implement the closure.

### Can I test these reads with dalgo2sqlite?

The `LoadCustomer` and `ListCustomers` functions take `dal.ReadSession`. On 10 December 2026 they returned a row from dalgo2sqlite v0.6.10 on `:memory:` and from an `httptest` stand-in of `POST /v1/query`. A join is refused by this adapter with `dal.ErrNotSupported`. [SQLite in Go with DALgo](/adapters/dalgo2sqlite/) is that in-process adapter.

## Sources

Checked on 10 December 2026. Module tests passed. The read listing ran against `httptest` and dalgo2sqlite `:memory:`. No live D1 database was used.

- [dal-go/dalgo2d1](https://github.com/dal-go/dalgo2d1) commit `0b4593288c34c33b8b4595a9b2d47fdaa45576da`. License: [MIT](https://github.com/dal-go/dalgo2d1/blob/main/LICENSE).
- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.105.0 (required by the module) and v0.105.1 (resolved by the SQLite consumer). License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [dalgo2sqlite](https://github.com/dal-go/dalgo2sqlite) v0.6.10. License: [MIT](https://github.com/dal-go/dalgo2sqlite/blob/main/LICENSE).
- [`@dalgo/d1` README](https://github.com/dal-go/dalgo-http-adapters/blob/31ad826e925348826e9a47ad962e897d7ece60d0/packages/d1/README.md) at `31ad826e925348826e9a47ad962e897d7ece60d0`.
- [Cloudflare D1](https://developers.cloudflare.com/d1/), [HTTP query](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/), [Worker `batch()`](https://developers.cloudflare.com/d1/worker-api/d1-database/#batch).
- [Adapter matrix](/adapters/#adapter-cloudflare-d1).
