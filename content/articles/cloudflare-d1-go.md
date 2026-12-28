---
title: Cloudflare D1 from Go with DALgo
slug: cloudflare-d1-go
date: 2026-12-10
updated: 2026-12-28
description: "Cloudflare D1 from Go: the D1 HTTP query API, and DALgo's read-only dalgo2d1 adapter, which sends typed queries to a Worker."
summary: Cloudflare D1 is a serverless database with SQLite's SQL semantics. A Go service can POST SQL to the D1 HTTP API, or read through dalgo2d1, which implements dal.ReadSession and talks to a Worker instead of sending SQL.
order: 1
schema: techarticle
---

[DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) database abstraction layer (DAL) for [Go](https://go.dev/): a library that sits between application code and a database, so the program can load and store records without calling one vendor's client. [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) is the longer definition. An adapter is the DALgo module that implements that interface for one store; the inventory is the [adapter matrix](/adapters/). [Cloudflare D1](https://developers.cloudflare.com/d1/) is Cloudflare's managed, serverless database with SQLite's SQL semantics, built-in disaster recovery, and Worker and HTTP API access. SQL is short for Structured Query Language, the language relational databases use for queries. HTTP is short for Hypertext Transfer Protocol. An API is an application programming interface. [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), short for create, read, update, and delete, names the four record operations. [`dalgo2d1`](https://github.com/dal-go/dalgo2d1) is the [MIT-licensed](https://github.com/dal-go/dalgo2d1/blob/main/LICENSE) Go adapter for D1. On the commit checked for this page it implements [`dal.ReadSession`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#ReadSession). It does not implement [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB).

This page is for a Go service that wants to read a D1 database. It says what D1 is, how the documented HTTP query API looks from Go, and which reads `dalgo2d1` actually performs. The [adapter page](/adapters/dalgo2d1/) is the module reference. [SQLite in Go with DALgo: pure-Go dalgo2sqlite adapter](/adapters/dalgo2sqlite/) is the in-process SQLite adapter the same read functions ran on below. [Using multiple databases in one Go service with DALgo](/articles/multi-database-go/) is how a service holds more than one handle. [Testing Go code without a database](/articles/test-go-without-database-mocks/) compares stand-ins. [Database transactions in Go](/articles/go-database-transactions/) is the closure pattern this adapter does not offer. The [quick start](/quickstart/) and the [FAQ](/faq/) are the shorter product pages. The rest of the notes are the [articles index](/articles/).

The facts about `dalgo2d1` were checked against [commit `0b4593288c34c33b8b4595a9b2d47fdaa45576da`](https://github.com/dal-go/dalgo2d1/commit/0b4593288c34c33b8b4595a9b2d47fdaa45576da) on `main` (10 December 2026). That commit's `go.mod` requires [dalgo v0.105.0](https://github.com/dal-go/dalgo/tree/v0.105.0) and [record `v0.1.6-0.20261201094123-a7001b3b931a`](https://github.com/dal-go/record/commit/a7001b3b931a). The module's `go` line is 1.27.0. The repository had no Git tags that day, so there is no version tag to pin; the check used the pseudo-version `v0.0.0-20261206023145-0b4593288c34`. The README's opening line still calls the module a read-only DALgo v0.90.2 adapter. `go.mod` on the same commit requires v0.105.0.

## What Cloudflare D1 is, and when a Go service would use it

D1's own product page describes it as a managed, serverless database with SQLite's SQL semantics, disaster recovery, and access from [Workers](https://developers.cloudflare.com/workers/) and from an HTTP API. The [query guide](https://developers.cloudflare.com/d1/best-practices/query-d1/) says D1 is compatible with most of SQLite's SQL convention because it uses SQLite's query engine, and lists three ways to run SQL: the [Workers binding API](https://developers.cloudflare.com/d1/worker-api/), the [REST API](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/), and Wrangler commands. The [SQL statements page](https://developers.cloudflare.com/d1/sql-api/sql-statements/) names a subset of SQLite extensions, including FTS5, the JSON functions, and the math functions, plus some `PRAGMA` statements.

Cloudflare's [storage options](https://developers.cloudflare.com/workers/platform/storage-options/) page says D1 fits persistent relational data and ad-hoc SQL, and workloads with a high ratio of reads to writes. The same page says a database is at most 10 GB, and that a larger working set is a reason to split into several databases. The [limits page](https://developers.cloudflare.com/d1/platform/limits/) gives the account numbers: Workers Paid includes the first 100,000 databases and allows 1,000,000, at $0.10 per extra database per month; the Free plan allows 10. Maximum size is 10 GB on Workers Paid and 500 MB on Free. The page says the 10 GB limit of one database cannot be raised. It also says each database is single-threaded and processes queries one at a time, so throughput follows how long each query takes.

A Worker reaches D1 through a [binding](https://developers.cloudflare.com/workers/databases/connecting-to-databases/), which Cloudflare describes as access without a network connection. A Go process that is not a Worker does not hold that binding. Cloudflare's comparison of D1 with SQLite in Durable Objects says application servers are typically Workers, and that D1 also supports external, non-Worker access through the [HTTP API](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/). That is the path a standalone Go service uses when it wants to talk to D1 itself.

A few limits from the same [limits page](https://developers.cloudflare.com/d1/platform/limits/), read on 10 December 2026:

| Limit | Workers Paid | Free |
| --- | --- | --- |
| Maximum database size | 10 GB | 500 MB |
| Queries per Worker invocation | 1000 | 50 |
| Maximum SQL statement length | 100 KB | 100 KB |
| Maximum bound parameters per query | 100 | 100 |
| Maximum SQL query duration | 30 seconds | 30 seconds |
| Maximum query result size | 50 MB | 50 MB |

The page says those per-query limits apply to each statement inside a batch, with one exception: a `db.batch()` call counts as a single query against the per-invocation limit. The full table, including column counts, row size, and Time Travel, is on that page. This article does not add numbers of its own.

## Calling the D1 HTTP API from Go

The documented query method is `POST https://api.cloudflare.com/client/v4/accounts/{account_id}/d1/database/{database_id}/query`. The [API reference](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/) says the preferred authorization is `Authorization: Bearer` with an API token, and that accepted token permissions include D1 Read and D1 Write. The body is JSON. A single query has a required `sql` string and an optional `params` array of strings. The same page says `sql` can contain several statements joined by semicolons, and that those statements run as a batch. A second body shape is `{ "batch": [ { "sql": "...", "params": ["..."] } ] }`.

The [D1 release notes](https://developers.cloudflare.com/d1/platform/release-notes/) for 2 May 2025 say a permissions bug was fixed, and that `D1:Edit` is required for any database write through the HTTP API. A token that could previously write with `D1:Read` plus an Edit permission on another product needs `D1:Edit` after that fix.

Cloudflare's tutorial [Build an API to access D1 using a proxy Worker](https://developers.cloudflare.com/d1/tutorials/build-an-api-to-access-d1/) says the built-in REST API is best suited to administrative use, because the global Cloudflare API rate limit applies, and that access from outside a Worker project is done by putting a Worker in front of the database. That tutorial's Worker still accepts SQL. `dalgo2d1` is a different client: the next section describes the protocol it actually sends.

`D1QueryRequest` builds that documented request with the standard-library HTTP client. The check on 10 December 2026 constructed the request and read the body back. It did not call `Do`, and it did not contact Cloudflare.

```go
package d1query

import (
	"bytes"
	"context"
	"encoding/json"
	"net/http"
)

func D1QueryRequest(ctx context.Context, accountID, databaseID, token, statement string, params []string) (*http.Request, error) {
	payload := map[string]any{"sql": statement}
	if params != nil {
		payload["params"] = params
	}
	body, err := json.Marshal(payload)
	if err != nil {
		return nil, err
	}
	endpoint := "https://api.cloudflare.com/client/v4/accounts/" + accountID + "/d1/database/" + databaseID + "/query"
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, endpoint, bytes.NewReader(body))
	if err != nil {
		return nil, err
	}
	req.Header.Set("Authorization", "Bearer "+token)
	req.Header.Set("Content-Type", "application/json")
	return req, nil
}
```

On the Worker binding, [`batch()`](https://developers.cloudflare.com/d1/worker-api/d1-database/#batch) sends several prepared statements in one call. Cloudflare's description says D1 operates in auto-commit, that the statements run sequentially, and that batched statements are SQL transactions: if one statement fails, the sequence aborts or rolls back. The HTTP `sql` field's semicolon form is the batch shape on that API. `dalgo2d1` has no method that sends either form.

## What dalgo2d1 actually does

`dalgo2d1` is a read-only client of a small JSON protocol. The package comment says it never accepts or sends SQL text. `New` takes an absolute base URL and a `Schema` allowlist. HTTPS is required. Plain HTTP is accepted only for `localhost` and loopback addresses, and only when the caller passes `WithInsecureLoopbackForTesting`. A URL with user info, a query string, or a fragment is rejected. The schema map must name at least one collection, and each collection must list its columns. Primary-key and BLOB columns have to be members of that column list.

The client calls `GET /v1/metadata` and `POST /v1/query`. A query body carries protocol `version` (the constant in the source is 1), an allowlisted `collection`, optional `columns`, AND-ed `filters`, `orders`, and `limit` / `offset`. It does not carry SQL. `WithBearerToken` sets `Authorization: Bearer` and no other header. `WithExpectedSchemaVersion` and `WithExpectedSeedVersion` send `X-Dalgo-Schema-Version` and `X-Dalgo-Seed-Version`. Redirects are refused. The default HTTP timeout is 20 seconds when the caller does not set one. The default page size is 100, the default row budget is 10,000, and the default response cap is 16 MiB. `WithPageSize` must be from 1 to 1000. The [dalgo2d1 README](https://github.com/dal-go/dalgo2d1/blob/0b4593288c34c33b8b4595a9b2d47fdaa45576da/README.md) says that default of 100 matches the Worker's default query cap, and that a custom `WithPageSize` must not exceed the Worker's configured limit. `createD1ReadHandler` in [`@dalgo/d1`](https://github.com/dal-go/dalgo-http-adapters/blob/31ad826e925348826e9a47ad962e897d7ece60d0/packages/d1/src/http.ts) sets `maxQueryLimit` to 100 when the option is omitted (the option accepts 1 to 1000), and `compileD1Request` rejects a limit above that cap. The [package README](https://github.com/dal-go/dalgo-http-adapters/blob/31ad826e925348826e9a47ad962e897d7ece60d0/packages/d1/README.md) says the query page size is bounded.

The Go module does not contain the Worker. A Worker that serves these two routes and compiles the JSON into D1 prepared statements is documented as `createD1ReadHandler` in the TypeScript package [`@dalgo/d1`](https://github.com/dal-go/dalgo-http-adapters/blob/31ad826e925348826e9a47ad962e897d7ece60d0/packages/d1/README.md), at the commit the [adapter matrix](/adapters/#adapter-cloudflare-d1) already cites. That README says the handler uses the D1 binding, prepared statements, and `.all()`, and that callers cannot submit SQL. This page read that README. It did not deploy the Worker, and it did not run the Go client against it.

`*Database` has compile-time assertions that it is a `dal.ReadSession` and a `dal.QueryExecutor`. `dal.ReadSession` includes `Get`, `Exists`, `GetMulti`, and the query methods. A separate check tried to assign `*dalgo2d1.Database` to `dal.DB` and the compiler rejected it, naming the missing method `Adapter`. There is no `RunReadonlyTransaction` and no `RunReadwriteTransaction` on the type. Create, update, and delete are absent. A service that needs those operations uses the HTTP API or a Worker binding, or a DALgo adapter that implements them, such as [dalgo2sqlite](/adapters/dalgo2sqlite/).

The [adapter matrix](/adapters/#adapter-cloudflare-d1) row leaves read, write, queries, transactions, and schema discovery as unverified for every runtime. An earlier inventory note on that row lists Go capabilities point-read, structured-query, and schema, and says a trusted Worker owns SQL and D1 access. The cited blobs are commit `b3d857b761674d2af2ef86a9d3945ef24444b707`. This page describes commit `0b45932` and does not change those cells.

## Reads and queries the adapter accepts

`Get` and `Exists` need a collection in the allowlist and a non-empty primary key. A single-column key is the record id. A composite key is a `[]record.FieldVal`, and the filters go out in `PrimaryKey` order. A parent key, a keyless collection, or a key that omits a primary-key column returns an error wrapping `dal.ErrNotSupported`, and `Get` does that before any HTTP call. A response with no row becomes `dal.NewErrNotFoundByKey`, which [`record.IsNotFound`](https://pkg.go.dev/github.com/dal-go/record#IsNotFound) recognizes. `GetMulti` calls `Get` once per record and ignores a not-found error, so a missing key does not fail the batch and the calls are not one snapshot.

`ExecuteQueryToRecordsReader` and `ExecuteQueryToRecordsetReader` take a `dal.Query`. The builder methods `Where`, `WhereField`, `OrderBy`, `Limit`, and `Offset` return `dal.IQueryBuilder`. The methods that return a `dal.StructuredQuery` are `SelectIntoRecord`, `SelectColumns`, `SelectKeysOnly`, and `SelectIntoRecordset`. The reader call needs that finished query. Supported filters are direct field comparisons combined with AND: `==`, `!=`, `<`, `<=`, `>`, `>=`, `in`, and `not-in`. A null check is `==` or `!=` with a nil value. `in` and `not-in` need 1 to 100 values, and the whole query may bind at most 100 filter values. Ordering is a direct field, ascending or descending. Projection is a direct field or an unaliased wildcard of the collection's columns. Offset and limit have to fit in JavaScript's safe integer range, which the source defines as `1<<53 - 1`.

The compiler returns `dal.ErrNotSupported` for OR groups, joins, `GROUP BY`, `HAVING`, cursors, parent-scoped collections, expressions in the projection, and a collection that is not on the allowlist. The join error text says the join must be evaluated by DALgo federation. The module test `TestDALgoFederatedJoinAndAggregateOverPagedHTTPLeaves` does that: `dal.ExecuteFederatedQuery` resolves each named database to a `dal.QueryExecutor`, and each `*Database` only fetches its own collection. `go test` of the module, which includes that test, passed on 10 December 2026. The consumer program on this page only checked that a join returns `dal.ErrNotSupported`.

A scan whose limit is 0, or larger than the page size, adds ascending order on the primary key (or on every column, for a keyless view) and requests pages. The README says offset paging is not a transactional snapshot, and that a mutable dataset can change between pages. Crossing `WithMaxRows` returns `ErrResultTooLarge` and no partial reader. A BLOB column listed in `BlobColumns` is encoded as `{"$type":"blob","base64":"..."}`. A `time.Time` filter is sent as an RFC 3339 string with nanoseconds. The README says date and time values in responses stay strings. Integers outside the safe range are rejected in both directions.

`Metadata` calls `GET /v1/metadata` and checks that every allowlisted collection is present with the same columns and primary key. A pinned schema or seed version that disagrees with the Worker is `ErrVersionMismatch`. An HTTP 409 whose JSON code is `version_mismatch` matches that same error. `HTTPError` reports the status and a stable code. The remote message is left out of `Error()`.

## A read example

The listing uses the constructors and methods above. `OpenD1` was called with `https://northwind-worker.example.workers.dev` and returned a database without sending a request. `LoadCustomer` and `ListCustomers` then ran against `net/http/httptest`, with `WithInsecureLoopbackForTesting`, and a handler that answered `POST /v1/query`. That stand-in is not a D1 database and not `@dalgo/d1`. The same two functions also ran on [dalgo2sqlite](/adapters/dalgo2sqlite/) v0.6.10, which is the next section. The consumer module resolved dalgo v0.105.1 because that SQLite module requires it. The adapter's own `go test` used the v0.105.0 required by dalgo2d1's `go.mod`. Both passed.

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

// OpenD1 opens a read-only client for a Worker that serves the dalgo2d1 protocol.
// The URL must be HTTPS. The caller does not close the result: *Database has no Close method.
func OpenD1(baseURL string) (*dalgo2d1.Database, error) {
	return dalgo2d1.New(baseURL, customerSchema(), dalgo2d1.WithDatabaseID("northwind-d1"))
}

// LoadCustomer reads one row. dal.ReadSession is the interface *dalgo2d1.Database implements.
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

// ListCustomers runs one structured query. SelectIntoRecord finishes the builder into a dal.Query.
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

`WithDatabaseID("northwind-d1")` is the id a database-qualified DALgo reference must match. The query in `ListCustomers` uses `NewRootCollectionRef("Customer", "")`, whose database name is empty, so the pin does not reject it. A reference that names a different database returns `dal.ErrNotSupported`.

## The same reads on SQLite

D1's query engine is SQLite, so a statement you place in `D1QueryRequest` is SQLite SQL, limited to what the [SQL statements](https://developers.cloudflare.com/d1/sql-api/sql-statements/) and [limits](https://developers.cloudflare.com/d1/platform/limits/) pages allow. `dalgo2d1` does not send that statement. Rehearsing the SQL belongs on a SQLite engine. Rehearsing `LoadCustomer` and `ListCustomers` belongs on any `dal.ReadSession` that can store the same key and columns.

[dalgo2sqlite](/adapters/dalgo2sqlite/) v0.6.10 implements `dal.DB`, and `dal.DB` includes `dal.ReadSession`, so both functions accept `*dalgo2sqlite.Database`. The test below created a `Customer` table in `:memory:`, inserted one row inside `RunReadwriteTransaction` (a plain `dal.DB` is not a write session), and called the two functions. `LoadCustomer` returned the name `Ada`. `ListCustomers` returned that one row. The insert is SQLite-only: `dalgo2d1` has no insert method, so this test does not show a D1 write.

```go
import (
	"context"
	"testing"

	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/dalgo/dbschema"
	"github.com/dal-go/dalgo/ddl"
	"github.com/dal-go/dalgo2sql"
	"github.com/dal-go/dalgo2sqlite"
	"github.com/dal-go/record"
)

func TestReadsOnSQLite(t *testing.T) {
	ctx := context.Background()
	db, err := dalgo2sqlite.NewDatabaseWithOptions(":memory:", dal.NewSchema(nil, nil), dalgo2sql.DbOptions{
		StructuredQueryDialect: "sqlite",
		Recordsets: map[string]*dalgo2sql.Recordset{
			"Customer": dalgo2sql.NewRecordset("Customer", dalgo2sql.Table, []dal.FieldRef{dal.Field("id")}),
		},
	})
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()
	if err := ddl.CreateCollection(ctx, db, dbschema.CollectionDef{
		Name: "Customer",
		Fields: []dbschema.FieldDef{
			{Name: "id", Type: dbschema.String, Nullable: false},
			{Name: "name", Type: dbschema.String, Nullable: false},
		},
		PrimaryKey: []dal.FieldName{"id"},
	}); err != nil {
		t.Fatal(err)
	}
	rec := record.NewRecordWithData(record.NewKeyWithID("Customer", "c1"), map[string]any{"name": "Ada"})
	if err := db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		return tx.Insert(ctx, rec)
	}); err != nil {
		t.Fatal(err)
	}
	got, err := LoadCustomer(ctx, db, "c1")
	if err != nil {
		t.Fatal(err)
	}
	if got["name"] != "Ada" {
		t.Fatalf("name=%v", got["name"])
	}
	rows, err := ListCustomers(ctx, db)
	if err != nil {
		t.Fatal(err)
	}
	if len(rows) != 1 || rows[0]["name"] != "Ada" {
		t.Fatalf("rows=%v", rows)
	}
}
```

The in-memory adapter in the core module, `dalgo2memory`, is the lighter stand-in described in [Testing Go code without a database](/articles/test-go-without-database-mocks/). This page did not open it. The SQLite file above is the stand-in that shares D1's SQL engine family and that accepted these two read functions. It is not a substitute for the Worker protocol: a query `dalgo2sqlite` can compile, such as a join, is one `dalgo2d1` refuses until something else evaluates it.

## FAQ

### What is Cloudflare D1?

Cloudflare D1 is Cloudflare's managed, serverless database with SQLite's SQL semantics, disaster recovery, and access from Workers and from an HTTP API. The [product page](https://developers.cloudflare.com/d1/) and the [limits page](https://developers.cloudflare.com/d1/platform/limits/) are the primary descriptions. A single database is at most 10 GB on Workers Paid and 500 MB on the Free plan, and Cloudflare says each database processes queries one at a time.

### How does a Go service call the D1 HTTP API?

`POST` the documented URL `https://api.cloudflare.com/client/v4/accounts/{account_id}/d1/database/{database_id}/query` with `Authorization: Bearer` and a JSON body whose `sql` field is the statement. Optional `params` is an array of strings. Several statements separated by semicolons run as a batch. `D1QueryRequest` on this page builds that request and was not sent. Cloudflare's [proxy Worker tutorial](https://developers.cloudflare.com/d1/tutorials/build-an-api-to-access-d1/) says this REST API is aimed at administrative use because the account API rate limit applies.

### Does dalgo2d1 implement dal.DB?

`*dalgo2d1.Database` implements `dal.ReadSession` and `dal.QueryExecutor`. Assigning it to `dal.DB` failed to compile; the compiler named the missing method `Adapter`. Pass the value to functions that take `dal.ReadSession`, as `LoadCustomer` and `ListCustomers` do. A `dal.DB` from [dalgo2sqlite](/adapters/dalgo2sqlite/) or another full adapter can be passed to those same functions because `dal.DB` includes `dal.ReadSession`.

### Can dalgo2d1 insert, update, or run a transaction?

The type has `Get`, `Exists`, `GetMulti`, `ExecuteQueryToRecordsReader`, `ExecuteQueryToRecordsetReader`, and `Metadata`. It has no insert, update, delete, or `RunReadwriteTransaction` method. D1 itself can write, and the Worker binding's [`batch()`](https://developers.cloudflare.com/d1/worker-api/d1-database/#batch) is the SQL transaction Cloudflare documents. Those calls are outside this module. [Database transactions in Go](/articles/go-database-transactions/) describes the closure pattern on adapters that implement it.

### Can the same read functions run on SQLite?

Yes, for the two functions on this page. `LoadCustomer` and `ListCustomers` take `dal.ReadSession`. They returned the inserted customer from `dalgo2sqlite` v0.6.10 on `:memory:` after the table existed, and they returned the same shape from an `httptest` stand-in of `POST /v1/query`. A join is not in that shared set: `dalgo2d1` returns `dal.ErrNotSupported` for it. SQL text aimed at the D1 HTTP API can be rehearsed on SQLite within D1's documented subset; `dalgo2d1` does not carry that text.

## Sources

Public module source and Cloudflare documentation, checked on 10 December 2026. `go test` in dalgo2d1 passed. The listings passed in a consumer module against `httptest` and against dalgo2sqlite `:memory:`. `D1QueryRequest` was built and not sent. No Cloudflare account was used. This page is not a benchmark.

- [dal-go/dalgo2d1](https://github.com/dal-go/dalgo2d1) commit `0b4593288c34c33b8b4595a9b2d47fdaa45576da`, including `New`, `Get`, `Exists`, `GetMulti`, `ExecuteQueryToRecordsReader`, `ExecuteQueryToRecordsetReader`, `Metadata`, and the `dal.ReadSession` assertion in `query.go`. License: [MIT](https://github.com/dal-go/dalgo2d1/blob/main/LICENSE). No Git tags were published on that date.
- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.105.0, the version dalgo2d1 requires, and v0.105.1, the version the SQLite consumer module resolved. [`dal.DB`](https://github.com/dal-go/dalgo/blob/v0.105.0/dal/db_database.go), [`dal.ReadSession`](https://github.com/dal-go/dalgo/blob/v0.105.0/dal/session.go). License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [dal-go/record](https://github.com/dal-go/record) `v0.1.6-0.20261201094123-a7001b3b931a` (`record.IsNotFound`, `record.NewKeyWithID`, `record.NewRecordWithData`).
- [dalgo2sqlite](https://github.com/dal-go/dalgo2sqlite) v0.6.10 and [dalgo2sql](https://github.com/dal-go/dalgo2sql) v0.32.9, used for the `:memory:` run. License: [MIT](https://github.com/dal-go/dalgo2sqlite/blob/main/LICENSE).
- [`@dalgo/d1` README](https://github.com/dal-go/dalgo-http-adapters/blob/31ad826e925348826e9a47ad962e897d7ece60d0/packages/d1/README.md) at commit `31ad826e925348826e9a47ad962e897d7ece60d0`, for `createD1ReadHandler` and `POST /v1/query`. Not executed from Go.
- [Cloudflare D1](https://developers.cloudflare.com/d1/), [limits](https://developers.cloudflare.com/d1/platform/limits/), [query a database](https://developers.cloudflare.com/d1/best-practices/query-d1/), [SQL statements](https://developers.cloudflare.com/d1/sql-api/sql-statements/), [Workers binding `batch()`](https://developers.cloudflare.com/d1/worker-api/d1-database/#batch), [HTTP query API](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/), [proxy Worker tutorial](https://developers.cloudflare.com/d1/tutorials/build-an-api-to-access-d1/), [release notes](https://developers.cloudflare.com/d1/platform/release-notes/) (2 May 2025, `D1:Edit` for HTTP writes), [storage options](https://developers.cloudflare.com/workers/platform/storage-options/), and [connecting to databases](https://developers.cloudflare.com/workers/databases/connecting-to-databases/).
- [Adapter matrix](/adapters/#adapter-cloudflare-d1) Cloudflare D1 row. Capability cells are unverified. The earlier inventory cites commit `b3d857b761674d2af2ef86a9d3945ef24444b707`.
