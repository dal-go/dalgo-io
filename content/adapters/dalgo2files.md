---
title: "JSON files as a database in Go: the dalgo2files adapter"
slug: dalgo2files
date: 2026-12-30
description: "Golang JSON file database: the read-only dalgo2files adapter uses JSON files as a database in Go through dal.DB. Writes and queries are not implemented."
summary: dalgo2files is the read-only JSON file adapter for DALgo in Go. It opens a directory of JSON files and supports Get, Exists, and GetMulti; writes, queries, and read-only transactions are not implemented.
order: 6
schema: techarticle
repo: https://github.com/dal-go/dalgo2files
matrix: json-files
---

[DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) database abstraction layer for [Go](https://go.dev/) and TypeScript; the Go module is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo). A DAL, short for [database abstraction layer](/articles/go-database-abstraction-layer/), is a library that sits between application code and a database so the program can store and load records without calling one vendor's client; [Wikipedia](https://en.wikipedia.org/wiki/Database_abstraction_layer) uses the same name. An adapter is the package that implements that interface for one kind of store. [JSON](https://www.rfc-editor.org/rfc/rfc8259.html), short for JavaScript Object Notation, is a text format for objects, arrays, strings, numbers, booleans, and null. [`dalgo2files`](https://github.com/dal-go/dalgo2files) is the [MIT-licensed](https://github.com/dal-go/dalgo2files/blob/main/LICENSE) JSON file adapter for DALgo: it opens a directory of JSON files and returns a [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB). Read-only here means the adapter can load records with `Get`, `Exists`, and `GetMulti`, and writes are not implemented. The [adapter matrix](/adapters/) lists the JSON files row.

This page is the reference for the Go module [`github.com/dal-go/dalgo2files`](https://github.com/dal-go/dalgo2files), a golang JSON file database adapter. The provider ID is `dalgo2files`. [SQLite in Go with DALgo: pure-Go dalgo2sqlite adapter](/adapters/dalgo2sqlite/) is the in-process SQL store that does implement writes and queries. [Testing Go code without a database: in-memory adapter vs a golang mock database](/articles/test-go-without-database-mocks/) records that this module's write path cannot stand in for a write test. The [quickstart](/quickstart/) and the [FAQ](/faq/) are the shorter product pages.

## What dalgo2files is

The module README calls dalgo2files a DALgo provider that persists data on a file system. Current `main` reads JSON. `NewDB(dirPath, schemaDefinition)` checks that `dirPath` is an existing directory, validates the schema, and returns a `dal.DB`. The directory is the database. Each collection is a subdirectory named after the collection.

The facts on this page were checked against current `main` of [dal-go/dalgo2files](https://github.com/dal-go/dalgo2files), commit `c7180162580dbd9cb9d03edc488c6ea5eecb9a31`, which is also tag [v0.1.5](https://github.com/dal-go/dalgo2files/tree/v0.1.5). That tree depends on [dalgo v0.64.2](https://github.com/dal-go/dalgo/tree/v0.64.2) and [record v0.1.1](https://github.com/dal-go/record/tree/v0.1.1). The `go` line is 1.27.0. `Adapter()` reports the name `dalgo2files` and the version string `"0.0.1"`. `go test ./...` passed on that commit on 30 December 2026. The short read program below compiled and ran against tag v0.1.5 and against the same `main` commit that day, on a temporary directory of JSON files.

`ID()` returns the directory path. `Schema()` returns `nil`. The database value embeds `dal.NoConcurrency`. The source comment says file-backed store concurrency is unproven and that the conservative default is correct until stress-tested.

## Schema and file layout

`NewSchemaDefinition(map[string]*CollectionDef)` builds the schema. Each collection needs `StoreRecordsAs` and `RecordFormat`. Validation rejects an empty value and an unknown value.

`StoreRecordsAs` is one of two layouts:

- `single_file` (`StoreCollectionRecordsInSingleFile`) stores one JSON array in `{dir}/{collection}/records.json`. Each entry is an object with `id` and `data`, as in `{"id":"p1","data":{"title":"Hello"}}`.
- `individual_files` (`StoreCollectionRecordsIndividualFiles`) stores one JSON file per record at `{dir}/{collection}/{id}.json`. That file holds the record data itself, as in `{"name":"Alice","age":30}`.

`RecordFormat` currently accepts only `json` (`RecordFormatJSON`). The README names JSON, YAML, CSV, and similar formats as the module's aim. Current `CollectionDef.Validate` accepts only `json`. This page does not treat YAML or CSV as supported formats.

A `Get` or `Exists` for a collection that is missing from the schema panics with a nil pointer dereference. Declare every collection the program will read.

## Read path

`Get`, `Exists`, and `GetMulti` are implemented.

For `individual_files`, `Get` reads `{id}.json` with `os.ReadFile` and unmarshals the bytes into the record data. A missing file is a not-found result: `Get` returns a nil error and `record.Exists()` is false. `Exists` uses `os.Stat` on that path.

For `single_file`, `Get` and `Exists` open `records.json` and stream-decode the array. They compare each entry `id`, unmarshaled as a string, with `fmt.Sprintf("%v", key.ID)`. `Get` unmarshals the matching `data` value. A missing file, an empty file, or a missing id is a not-found result. A JSON value that is not an array is an error. An entry whose `id` matches and whose `data` field is missing is an error on `Get`; `Exists` still reports true for that id.

`GetMulti` calls `Get` once per record and returns the first error. A missing record in that loop does not become an error, because `Get` itself returns a nil error for not-found.

The listing below uses the public `dal.DB` returned by `NewDB`. After `Get`, the program checks `record.Exists()`.

## Limitations

These operations are not implemented, or are not supported:

- Writes: `RunReadwriteTransaction` returns `dal.ErrNotImplementedYet` and does not run the callback. The `NewDB` comment says this driver has no working write path.
- Queries: `ExecuteQueryToRecordsReader` and `ExecuteQueryToRecordsetReader` return `dal.ErrNotImplementedYet`.
- Read-only transactions: `RunReadonlyTransaction` returns `dal.ErrNotSupported`. The source comment says file-based read operations do not support real transactions.
- Schema discovery: `Schema()` returns `nil`.

There is no insert, update, or delete on this adapter. A program that must change records needs a different store.

## When a JSON file store makes sense

A directory of JSON files fits data that is already files: configuration and fixture data, seed data kept in Git, small read-mostly lookup data, and tests that need a real `dal.DB` for `Get`. The records stay readable as JSON, and the adapter maps a collection name and an id onto those files.

It does not fit concurrent writes, because writes are not implemented. It does not fit queries, because both query methods return `dal.ErrNotImplementedYet`. It does not fit large data that needs indexed lookup or filtered scans: `single_file` stream-decodes the collection array until it finds the id, and `individual_files` reads one file by id. [When to use DALgo, and when not to](/articles/when-to-use-dalgo/) is the wider limit list.

The built-in [`dalgo2fs`](https://github.com/dal-go/dalgo/tree/main/adapters/dalgo2fs) adapter is a different filesystem store: it exposes filesystem metadata as records. It is not this JSON collection layout.

## A short read example

The listing opens a directory through `NewDB`, declares a `users` collection stored as individual JSON files, and loads one record with `Get`. It compiled and ran against dalgo2files tag v0.1.5 and against commit `c7180162580dbd9cb9d03edc488c6ea5eecb9a31` on 30 December 2026, with `users/u1.json` containing `{"name":"Alice","age":30}`.

```go
package store

import (
	"context"

	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/dalgo2files"
	"github.com/dal-go/record"
)

type User struct {
	Name string `json:"name"`
	Age  int    `json:"age"`
}

func OpenJSONFiles(dir string) (dal.DB, error) {
	schema := dalgo2files.NewSchemaDefinition(map[string]*dalgo2files.CollectionDef{
		"users": {
			StoreRecordsAs: dalgo2files.StoreCollectionRecordsIndividualFiles,
			RecordFormat:   dalgo2files.RecordFormatJSON,
		},
	})
	return dalgo2files.NewDB(dir, schema)
}

func LoadUser(ctx context.Context, db dal.DB, id string) (User, bool, error) {
	var user User
	loaded := record.NewRecordWithData(record.NewKeyWithID("users", id), &user)
	if err := db.Get(ctx, loaded); err != nil {
		return User{}, false, err
	}
	return user, loaded.Exists(), nil
}
```

`LoadUser` takes `dal.DB`. The same function can later take a handle from [dalgo2sqlite](/adapters/dalgo2sqlite/) or from [`dalgo2firestore`](https://github.com/dal-go/dalgo2firestore) without changing that read, provided those adapters can load the same collection and id. Writes still belong on an adapter that implements them. [Testing Go code without a database](/articles/test-go-without-database-mocks/) is the page for in-memory tests; this file adapter cannot complete a write test.

## Alternatives

A program can read JSON itself. [`os.ReadFile`](https://pkg.go.dev/os#ReadFile) reads a named file and returns its contents. [`encoding/json`](https://pkg.go.dev/encoding/json) implements encoding and decoding of JSON as defined in RFC 7159; `Unmarshal` maps JSON onto Go values. That pair is enough when one process owns one file format and does not need `dal.DB`. dalgo2files is the DALgo adapter when the same `Get` call should also run on another store.

[SQLite](https://sqlite.org/docs.html) is a file-based SQL database engine. Its [appropriate uses](https://sqlite.org/whentouse.html) page says SQLite competes with `fopen()` and is aimed at local data storage for individual applications. [dalgo2sqlite](/adapters/dalgo2sqlite/) opens a SQLite file or an in-memory database and implements records, queries, transactions, and schema through `dal.DB`. Choose that adapter when the program needs writes or queries.

[inGitDB](https://ingitdb.com) is a Git-backed database. DALgo's adapter for it is [`dalgo2ingitdb`](https://github.com/ingitdb/dalgo2ingitdb). [Git as a database in Go: inGitDB with DALgo](/articles/ingitdb-git-as-database/) is that walkthrough, and it notes that dalgo2files is the smaller read-only option when the program only needs to read JSON files.

## Capability summary

The [adapter matrix](/adapters/#adapter-json-files) is the inventory. The JSON files row is present. Its capability cells are Unverified: the matrix note says unknown cells stay unverified. The earlier source inventory on that row says: "Configured JSON Get/Exists. Query methods return ErrNotImplementedYet; writes/transactions absent." This page does not add capabilities to that row. Current `main` also implements `GetMulti` as a loop of `Get`. TypeScript has no dedicated JSON files implementation in that inventory.

## FAQ

### What is dalgo2files?

dalgo2files is the read-only JSON file adapter for DALgo in Go. `NewDB` opens a directory of JSON files and returns a `dal.DB` that supports `Get`, `Exists`, and `GetMulti`. The module is [`github.com/dal-go/dalgo2files`](https://github.com/dal-go/dalgo2files). The provider ID is `dalgo2files`.

### Can I use JSON files as a database in Go with this adapter?

Yes, for reads. Declare each collection in `NewSchemaDefinition`, choose `single_file` or `individual_files`, set `RecordFormat` to `json`, and call `Get` with a record key. Writes and queries are not implemented.

### Can dalgo2files insert, update, or delete records?

No. Writes are not implemented. `RunReadwriteTransaction` returns `dal.ErrNotImplementedYet`. `ExecuteQueryToRecordsReader` and `ExecuteQueryToRecordsetReader` also return `dal.ErrNotImplementedYet`. `RunReadonlyTransaction` returns `dal.ErrNotSupported`.

### When should I use SQLite instead of JSON files?

Use JSON files when the data is already a small directory of JSON records and the program only needs to read by id. Use [dalgo2sqlite](/adapters/dalgo2sqlite/) when the program needs writes, queries, transactions, or schema on a SQLite file. The same `dal.DB` read can sit in front of either handle.

## Sources

Public module documentation and source, checked on 30 December 2026.

- [dal-go/dalgo2files](https://github.com/dal-go/dalgo2files) current `main` commit `c7180162580dbd9cb9d03edc488c6ea5eecb9a31`, and tag [v0.1.5](https://github.com/dal-go/dalgo2files/tree/v0.1.5) at the same commit. Public APIs cited: `NewDB`, `NewSchemaDefinition`, `CollectionDef`, `StoreRecordsAs`, `RecordFormatJSON`, `Get`, `Exists`, `GetMulti`, `ExecuteQueryToRecordsReader`, `ExecuteQueryToRecordsetReader`, `RunReadonlyTransaction`, `RunReadwriteTransaction`, `Schema`, `ID`, and `Adapter`. License: [MIT](https://github.com/dal-go/dalgo2files/blob/main/LICENSE).
- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.64.2 and [dal-go/record](https://github.com/dal-go/record) v0.1.1, the versions current `main` requires. DALgo license: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [`encoding/json`](https://pkg.go.dev/encoding/json) and [`os.ReadFile`](https://pkg.go.dev/os#ReadFile).
- [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259.html), JSON.
- [SQLite documentation](https://sqlite.org/docs.html) and [Appropriate Uses For SQLite](https://sqlite.org/whentouse.html).
- [inGitDB](https://ingitdb.com) and [`dalgo2ingitdb`](https://github.com/ingitdb/dalgo2ingitdb).
- [Adapter matrix](/adapters/) JSON files row.
