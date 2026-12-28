---
title: "Redis in Go with DALgo: the dalgo2redis adapter (read-only)"
slug: dalgo2redis
date: 2026-12-08
updated: 2026-12-28
description: "Golang Redis with DALgo: the read-only dalgo2redis adapter opens a Redis URL in Go and runs allowlisted key-value reads. Writes are not supported."
summary: dalgo2redis is the read-only Redis adapter for DALgo in Go. It opens a redis:// or rediss:// URL and runs an allowlist of native read commands, including one scoped SCAN page; writes are not supported.
order: 4
schema: techarticle
repo: https://github.com/dal-go/dalgo2redis
matrix: redis
---

[DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) database abstraction layer for [Go](https://go.dev/) and TypeScript; the Go module is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo). A DAL, short for [database abstraction layer](/articles/go-database-abstraction-layer/), is a library that sits between application code and a database so the program can store and load records without calling one vendor's client; [Wikipedia](https://en.wikipedia.org/wiki/Database_abstraction_layer) uses the same name. An adapter, or driver in this module's own wording, is the package that implements that interface for one kind of store. [Redis](https://redis.io/docs/latest/develop/get-started/) is an in-memory data structure store that its quick start says can be used as a database, cache, streaming engine, or message broker; this adapter reads it as a key-value database with native commands. [RESP](https://redis.io/docs/latest/develop/reference/protocol-spec/), short for Redis Serialization Protocol, is the byte protocol those commands use. [SQL](https://en.wikipedia.org/wiki/SQL), short for Structured Query Language, is the language relational databases use for queries; this adapter does not translate SQL. [`dalgo2redis`](https://github.com/dal-go/dalgo2redis) is the [Apache-2.0 licensed](https://github.com/dal-go/dalgo2redis/blob/main/LICENSE) Redis adapter for DALgo. An [ACL](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/), short for access control list, is Redis's feature for limiting the commands and keys a connection may use. [TLS](https://redis.io/docs/latest/develop/clients/connection-urls/), short for Transport Layer Security, is what the `rediss://` scheme selects. [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), short for create, read, update, and delete, names the four usual record operations; this module implements reads and does not support writes.

This page is the golang redis reference for that database abstraction layer: a read-only Go client for Redis key-value reads through [`github.com/dal-go/dalgo2redis`](https://github.com/dal-go/dalgo2redis). The [adapter matrix](/adapters/) lists what the Redis row implements. [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) defines the layer. [SQLite in Go with DALgo: pure-Go dalgo2sqlite adapter](/adapters/dalgo2sqlite/), [PostgreSQL in Go with DALgo: the dalgo2postgres adapter](/adapters/dalgo2postgres/), and [MongoDB in Go with DALgo: the dalgo2mongodb adapter](/adapters/dalgo2mongodb/) are the other adapter pages. The [quickstart](/quickstart/) and the [FAQ](/faq/) are the shorter product pages.

## What dalgo2redis is

The module README calls this a reader of Redis that uses native, explicitly allowed read commands. It does not translate SQL, and it does not enumerate every key. The package comment says it provides read-only native Redis commands and DALgo key reads. Open a TCP client with `dalgo2redis.Open(ctx, url)` or `dalgo2redis.OpenWithOptions(ctx, url, dalgo2redis.Options{ScanPrefix: ...})`. Read with `client.Query` or `client.QueryNative`. `client.DB()` returns a [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB) for string records whose ID is the Redis key. Close the client when the work is finished.

The adapter is read-only. Writes are not supported. `RunReadwriteTransaction`, `RunReadonlyTransaction`, `ExecuteQueryToRecordsReader`, and `ExecuteQueryToRecordsetReader` return `dal.ErrNotSupported`. The backend does not implement `dal.WriteSession`, so `dal.NewDB` does not expose `Insert`, `Set`, or `Delete` on the returned handle. `Schema()` returns `nil`. The README states that structured queries, transactions, schema discovery, and writes return `dal.ErrNotSupported`. Redis itself can write, run `MULTI`/`EXEC`, and answer `KEYS`; this module refuses those before it sends them.

Use it when the data already lives in Redis and the Go program should read it through this allowlist, or through `Get`, `Exists`, and `GetMulti` on `dal.DB`. Use a different adapter when the program must insert, update, or delete, or when the store is SQL. The [MongoDB adapter](/adapters/dalgo2mongodb/) is the other read-only page: it reads documents, and it also refuses writes.

The facts on this page were checked against current `main` of [dal-go/dalgo2redis](https://github.com/dal-go/dalgo2redis), commit `f9d7917279470bd6ef0fdf7ecdc1160da37f2204` (6 December 2026), and against tag [v0.1.1](https://github.com/dal-go/dalgo2redis/tree/v0.1.1) (commit `1744410dd590136e82fd87973dcad2b8df5cefb9`, 27 November 2026). The compare of that tag to `main` changes `go.mod`, `go.sum`, and `renovate.json` only. The constructors, the command allowlist, SCAN, and the REST client described below are the same in both trees. Current `main` depends on [dalgo v0.105.1](https://github.com/dal-go/dalgo/tree/v0.105.1), [record](https://github.com/dal-go/record) `v0.1.6-0.20261201094123-a7001b3b931a`, and [github.com/redis/go-redis/v9 v9.24.1](https://github.com/redis/go-redis/tree/v9.24.1). Tag v0.1.1 depends on dalgo v0.102.6, record v0.1.5, and go-redis v9.24.0. `Adapter()` still reports the version string `"0.1.0"` on both. The short read program below compiled against current `main` on 8 December 2026. `Open` pings the server, so that program was not executed against a live Redis instance.

## Connecting

```text
go get github.com/dal-go/dalgo2redis
```

`Open` and `OpenWithOptions` parse the URL with go-redis `ParseURL`, ping the server, and close that verification connection before returning. A URL go-redis rejects becomes the fixed error `invalid Redis connection URL`. A ping failure becomes `Redis connection failed; check endpoint, credentials and ACL`. Neither error includes the URL or the server's text. The README says the same: the adapter never exposes connection URLs or server error text.

[Redis connection URLs](https://redis.io/docs/latest/develop/clients/connection-urls/) use `redis://` for plain TCP and `rediss://` for TLS. The path is the numeric database, as in `redis://user:password@host:6379/0`. The username is the ACL user. That page says a URL often contains a password, so treat it as a secret and keep it out of logs. The README says to put credentials in environment variables and to use a dedicated Redis ACL user restricted to the intended key patterns and read commands. The [Redis ACL](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/) documentation describes that limit: after authentication, a user can be restricted in the commands it may call and the keys it may touch, including a read-only command set and key patterns. The adapter's allowlist is not a substitute for that ACL. A default Redis user that can run every command is wider than this client.

For `rediss://`, go-redis v9.24.1 `ParseURL` sets a `tls.Config` with `MinVersion` TLS 1.2 and the URL host as `ServerName`. It sets `InsecureSkipVerify` only when the URL query contains `skip_verify`. The adapter does not replace that TLS config. Leave `skip_verify` unset when the certificate should be checked. The client also sets RESP protocol 2, disables client identity, disables retries (`MaxRetries` is `-1`), and sets dial, read, and write timeouts of five seconds. Each later read uses its own go-redis client, connects again, and owns at most one connection. The README says that reconnect costs more than reusing a pool, and that concurrent reads are admitted up to the pool or active-connection limit that was configured.

`OpenWithOptions` is the same open path plus `Options.ScanPrefix`. An empty prefix disables `SCAN`. The README says that value must come from a trusted operator or a server-owned resource, not from a browser request.

## A short read example

The listing opens Redis, reads one string with `GET`, reads hash fields with `HMGET`, and loads the same key through `dal.DB`. The collection name is not a prefix: `Get` sends the record ID as the Redis key. It compiled against dalgo2redis commit `f9d7917279470bd6ef0fdf7ecdc1160da37f2204` on 8 December 2026. It was not executed, because `Open` pings Redis.

```go
package store

import (
	"context"
	"errors"

	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/dalgo2redis"
	"github.com/dal-go/record"
)

func ReadCustomer(ctx context.Context, rawURL string) (any, error) {
	client, err := dalgo2redis.Open(ctx, rawURL)
	if err != nil {
		return nil, err
	}
	defer client.Close()

	value, err := client.Query(ctx, "GET", "customer:42")
	if err != nil {
		return nil, err
	}
	if _, err = client.Query(ctx, "HMGET", "customer:42", "name", "email"); err != nil {
		return nil, err
	}

	// The collection name is not prepended. The record ID is the Redis key.
	loaded := record.NewRecordWithData(record.NewKeyWithID("customers", "customer:42"), map[string]any{})
	if err = client.DB().Get(ctx, loaded); err != nil {
		return nil, err
	}
	err = client.DB().RunReadwriteTransaction(ctx, func(context.Context, dal.ReadwriteTransaction) error {
		return nil
	})
	if !errors.Is(err, dal.ErrNotSupported) {
		return nil, err
	}
	return value, nil
}
```

`Get` maps a present string into the record data as `key` and `value`. A missing key is `dal.NewErrNotFoundByKey`. On dalgo v0.105.1, which current `main` requires, that error unwraps to `record.ErrRecordNotFound`. `Exists` sends `EXISTS` for that one key and returns true only when the integer result is `1`. `GetMulti` calls `Get` once per record and returns the first error, so it is not one `MGET` and it is not a snapshot. There is no write path: `RunReadwriteTransaction` returns `dal.ErrNotSupported` and does not run the callback.

## Allowed commands

`Query` and `QueryNative` admit one command. The name is matched without regard to case. Anything outside the table is refused before network I/O, including `KEYS`, writes, scripts, administrative commands, `MULTI`/`EXEC`, and blocking reads. `ValidateCommand` is that check with `SCAN` disabled. `ValidateCommandWithOptions` is the same check with the client's prefix.

| Command | Arguments the adapter accepts | What `Query` returns |
| --- | --- | --- |
| [GET](https://redis.io/docs/latest/commands/get/) | exactly one key | a Go string, or nil when the value is absent |
| [HGET](https://redis.io/docs/latest/commands/hget/) | one key and one field | a Go string, or nil when the field is absent |
| [ZSCORE](https://redis.io/docs/latest/commands/zscore/) | one key and one member | a Go string, or nil when the member is absent |
| [TYPE](https://redis.io/docs/latest/commands/type/) | exactly one key | a Go string |
| [TTL](https://redis.io/docs/latest/commands/ttl/), [PTTL](https://redis.io/docs/latest/commands/pttl/), [STRLEN](https://redis.io/docs/latest/commands/strlen/), [HLEN](https://redis.io/docs/latest/commands/hlen/), [LLEN](https://redis.io/docs/latest/commands/llen/), [SCARD](https://redis.io/docs/latest/commands/scard/), [ZCARD](https://redis.io/docs/latest/commands/zcard/) | exactly one key | an `int64` |
| [HEXISTS](https://redis.io/docs/latest/commands/hexists/) | one key and one field | an `int64` |
| [EXISTS](https://redis.io/docs/latest/commands/exists/) | 1 to 128 keys | an `int64` |
| [MGET](https://redis.io/docs/latest/commands/mget/) | 1 to 128 keys | an array; a missing key stays a nil entry in that position |
| [HMGET](https://redis.io/docs/latest/commands/hmget/) | one key and at least one field | an array; a missing field stays a nil entry in that position |
| [SCAN](https://redis.io/docs/latest/commands/scan/) | a cursor, and optional MATCH, COUNT, and TYPE | only when `ScanPrefix` is set; the next section |

Redis documents [GET](https://redis.io/docs/latest/commands/get/) as returning the string value of a key, nil when the key does not exist, and an error when the value is not a string. The README says Redis errors, including `WRONGTYPE` and an ACL denial, remain errors. The client replaces the server text with `Redis read failed; check command, key type and ACL`, unless the failure is the response budget or a context deadline. Bulk values on `Query` are Go strings. Integer replies are `int64`. `QueryNative` uses the same allowlist and returns a closed `NativeValue`: bulk bytes (including a SCAN cursor and key bytes) as base64, integers as decimal strings, `TYPE` as a string, and a missing value as JSON null. The README says ordinary JSON of the legacy Go strings cannot preserve arbitrary non-UTF-8 bytes.

Every call accepts 1 to 128 arguments after the command name, and the sum of those strings, including the command name, must be at most 64 KiB. The call's deadline is ten seconds, covering admission, connect, authentication, execution, and native conversion. A passed deadline is `context.DeadlineExceeded`.

## Scoped SCAN

`SCAN` is off until `ScanPrefix` is set. The prefix is literal, including glob and backslash bytes: the client builds a `MATCH` of that prefix plus `*`, with `\`, `*`, `?`, `[`, and `]` escaped. A caller-supplied `MATCH` must be that exact pattern. The cursor must be a decimal `uint64`. `COUNT` must be from 1 to 1,000; an omitted `COUNT` becomes `100`. An optional `TYPE` is forwarded as a literal type selector. One call returns one page. The README says duplicate keys and empty non-terminal pages are preserved, and that this is not a snapshot.

[SCAN](https://redis.io/docs/latest/commands/scan/) is a cursor iterator. Redis says to start at cursor `0` and to continue with the cursor the server returns until that cursor is `0`. The reply is two elements: an unsigned 64-bit cursor, then an array of elements. Redis says a given element may be returned more than once, that a call may return zero elements, and that `COUNT` is a hint for how much work to do rather than a limit on the reply. The adapter does not truncate a page that exceeds 256 array elements or 1 MiB; that page fails. A malformed cursor, the wrong page shape, or any returned key outside the literal prefix fails the whole page. The README says whole-scan iteration limits belong to the caller.

Redis ACL key patterns do not filter `SCAN` output by themselves. `ScanPrefix` scopes this enumeration only. It does not restrict `GET` or `MGET` keys, and it does not replace the ACL. An empty prefix, a prefix longer than 65,520 bytes, or a `SCAN` whose `MATCH` disagrees with the configured pattern is refused before I/O.

```go
client, err := dalgo2redis.OpenWithOptions(ctx, rawURL, dalgo2redis.Options{
	ScanPrefix: "customer:",
})
if err != nil {
	return err
}
defer client.Close()
page, err := client.QueryNative(ctx, "SCAN", "0", "COUNT", "100")
```

## Limits and safety

These bounds are in the client, not optional advice:

- One command per call, from the allowlist above. `KEYS` and every write stay refused.
- At most 128 arguments and 64 KiB of command text.
- A ten-second deadline on the read, and five-second dial, read, and write timeouts on the driver options.
- RESP2 replies are read with a 1 MiB cap before length headers are given to the Redis driver. Nesting stops at 16 levels. An array stops at 256 elements. An oversized reply fails, closes that connection, and a later read can connect again.
- `Query` strings and `int64` values are not a lossless encoding of arbitrary bytes. `QueryNative` is the tagged JSON form the README shows.
- Multi-key reads are not a snapshot across calls. `GetMulti` is a loop of `GET`.
- `Close` cancels active reads and waits for them. A read that was only queued does not open after close. Cancelling one read closes that read's driver, not every other read.
- Errors from `Open` and from a refused or failed read do not include the URL, credentials, or server error text.

The README says to run `go test ./...` for the unit tests, and to set `REDIS_TEST_URL` to a disposable Redis database for integration tests. Those fixtures use unique keys and delete only those keys. The README says CI runs the tests against Redis 7.4. This page did not run that suite and did not point the example at a server.

## Upstash REST reads

`NewRESTClient(endpoint, dalgo2redis.RESTOptions)` is a second transport in the same module. It does not open TCP, and it does not send a request until `Query` or `QueryNative`. The endpoint must be an HTTPS origin without user info, path, query, or fragment. HTTP is accepted only with `InsecureLoopbackForTesting` and an IP loopback host. The request is a JSON array posted to the endpoint root with `Authorization: Bearer` and `Upstash-Response-Format: resp2`. The client does not send `Upstash-Encoding`, does not put the token in the query string, and does not follow redirects. The [Upstash REST API](https://upstash.com/docs/redis/features/restapi) is the service contract the README cites.

The same command allowlist, flat-key `DB`, native values, and SCAN checks apply. JSON arguments and `ScanPrefix` must be valid UTF-8. The encoded command must fit 64 KiB. The reply must be one RESP2 frame inside the same 1 MiB, 256-element, and depth-16 limits. TLS verification stays on, with a minimum of TLS 1.2; a transport that sets `InsecureSkipVerify` is rejected. The default deadline is ten seconds. At most four requests run at once. `Close` cancels those requests and closes idle connections. It does not close a TCP client's pool.

The README says only read commands are implemented. Upstash can write and can run `MULTI`/`EXEC`; this client adds neither. It also says Upstash's default read-only token can deny `SCAN` and `KEYS`, so enumeration needs a separate scoped token, and the client will not fall back to `KEYS` or an admin token. The module's REST tests use local HTTP fixtures. The README says those tests do not establish hosted Upstash authentication, quota behavior, CORS, or an installed CLI.

## How it fits the other adapters

`client.DB()` is a `dal.DB` for one flat namespace: the numeric database in the URL. Record IDs are exact Redis keys. Collection names do not add a prefix. `Get`, `Exists`, and `GetMulti` are the record reads. Structured queries, both transaction callbacks, and schema discovery stop at `dal.ErrNotSupported` or at `Schema()` returning `nil`.

Choose [dalgo2sqlite](/adapters/dalgo2sqlite/) when the database should be an in-process SQLite file or memory database, including writes, schema, and DDL. Choose [dalgo2postgres](/adapters/dalgo2postgres/) when the service needs a PostgreSQL server and SQL writes. Choose [dalgo2mongodb](/adapters/dalgo2mongodb/) when the data is MongoDB documents and the program only needs to read them. Choose [dalgo2firestore](https://github.com/dal-go/dalgo2firestore) when the product is Cloud Firestore; [Firestore in Go: CRUD and transactions with DALgo](/articles/go-firestore-tutorial/) is that walkthrough. [Switching between PostgreSQL and Firestore in Go](/articles/switch-postgres-to-firestore/) shows the same record calls on two stores that do support writes. This Redis client will not.

DALgo does not hide every engine difference. The allowlist, the missing snapshot, and the refused writes are part of this adapter, not a generic Redis client. A program that needs the rest of the command set should call [go-redis](https://github.com/redis/go-redis) itself. [When to use DALgo, and when not to](/articles/when-to-use-dalgo/) is the wider limit list.

## Capability summary

The [adapter matrix](/adapters/#adapter-redis) is the inventory. For the Go runtime it marks Read supported ("Flat string-namespace point reads and bounded native read command allowlist"), Queries partial, and Write, Transactions, and Schema discovery not implemented. The query cell says the bounded native read allowlist includes `ZSCORE` and literal-prefix `SCAN`, that `COUNT` is a hint, that pages can be empty or repeat keys, and that there is no SQL, structured query, or whole-scan snapshot guarantee. Those cells are marked source-reviewed, with execution unverified. The Go limits text on that row includes: "No SQL/TugQL/structured queries, writes, schema or transactions." It also says the cited source "is a public unmerged branch revision" and that a tagged release is a separate fact. That inventory cites commit `5a0bddba46205de08afb1493914e027d2c789b83`. This page does not add capabilities to the row. Separately, the repository has tags [v0.1.0](https://github.com/dal-go/dalgo2redis/tree/v0.1.0) and [v0.1.1](https://github.com/dal-go/dalgo2redis/tree/v0.1.1), and current `main` is the commit named above. The same matrix has a TypeScript row for `@dalgo/dalgo2redis-resp`. That package is not this Go module.

## FAQ

### What is dalgo2redis?

dalgo2redis is the read-only Redis adapter for DALgo in Go. It opens a `redis://` or `rediss://` URL and runs an allowlist of native read commands. It does not translate SQL and it does not support writes. The module is [`github.com/dal-go/dalgo2redis`](https://github.com/dal-go/dalgo2redis).

### Can dalgo2redis insert, update, or delete keys?

No. The adapter is read-only. Writes are not supported. `RunReadwriteTransaction` returns `dal.ErrNotSupported`. Commands outside the read allowlist, including `SET`, `DEL`, and `KEYS`, are refused before the client sends them.

### How do I open Redis from Go with this adapter?

Call `dalgo2redis.Open(ctx, url)` or `dalgo2redis.OpenWithOptions` when a trusted `ScanPrefix` should enable one-page `SCAN`. Use `redis://` for the numeric database and `rediss://` for TLS. Keep the URL in an environment variable, and use a dedicated Redis ACL user limited to the read commands and key patterns you intend. `Open` pings the server. Close the client when finished.

### Does this client list every Redis key?

No. `SCAN` runs only when `ScanPrefix` is set, and each call returns one page under that literal prefix. An empty prefix disables `SCAN`. `KEYS` is refused. Redis documents `SCAN` as a cursor with a `COUNT` hint, not as a snapshot, and the adapter fails a page that breaks its size, shape, or prefix checks.

### When should I use this adapter instead of SQLite, PostgreSQL, or MongoDB?

Use dalgo2redis when the data is already in Redis and the Go code needs allowlisted reads, or `Get` / `Exists` / `GetMulti` of string values, through DALgo. Use [dalgo2sqlite](/adapters/dalgo2sqlite/) for an in-process SQL database with writes. Use [dalgo2postgres](/adapters/dalgo2postgres/) for a PostgreSQL server. Use [dalgo2mongodb](/adapters/dalgo2mongodb/) to read MongoDB documents. Write operations belong on the adapters that implement them, not on this one.

## Sources

Public module documentation and source, checked on 8 December 2026.

- [dal-go/dalgo2redis](https://github.com/dal-go/dalgo2redis) current `main` commit `f9d7917279470bd6ef0fdf7ecdc1160da37f2204`, and tag [v0.1.1](https://github.com/dal-go/dalgo2redis/tree/v0.1.1) (commit `1744410dd590136e82fd87973dcad2b8df5cefb9`). The [compare](https://github.com/dal-go/dalgo2redis/compare/v0.1.1...main) changes `go.mod`, `go.sum`, and `renovate.json` only. Public APIs cited: `Open`, `OpenWithOptions`, `Query`, `QueryNative`, `ValidateCommand`, `DB`, `Get`, `Exists`, `GetMulti`, `RunReadonlyTransaction`, `RunReadwriteTransaction`, `ExecuteQueryToRecordsReader`, `ExecuteQueryToRecordsetReader`, `Schema`, `Close`, and `NewRESTClient`. License: [Apache License 2.0](https://github.com/dal-go/dalgo2redis/blob/main/LICENSE).
- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.105.1 on current `main` (v0.102.6 on tag v0.1.1). `NewDB` wraps a `Backend` and adds a write pipeline only when that backend implements `WriteSession`; this adapter's backend does not. DALgo license: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [github.com/redis/go-redis/v9](https://github.com/redis/go-redis/tree/v9.24.1) v9.24.1, including [`ParseURL`](https://github.com/redis/go-redis/blob/v9.24.1/options.go) for `redis://`, `rediss://`, the database path, and TLS. Tag v0.1.1 imports v9.24.0.
- [Redis documentation](https://redis.io/docs/latest/): [quick start](https://redis.io/docs/latest/develop/get-started/), [connection URLs](https://redis.io/docs/latest/develop/clients/connection-urls/), [ACL](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/), [RESP](https://redis.io/docs/latest/develop/reference/protocol-spec/), [GET](https://redis.io/docs/latest/commands/get/), and [SCAN](https://redis.io/docs/latest/commands/scan/).
- [Upstash REST API](https://upstash.com/docs/redis/features/restapi), cited by the module README for the HTTP command contract.
- [Adapter matrix](/adapters/) Redis row, including the Go limits that cite commit `5a0bddba46205de08afb1493914e027d2c789b83`.
