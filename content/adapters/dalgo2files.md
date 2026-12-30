---
title: "Read JSON files as a database in Go: the dalgo2files adapter"
slug: dalgo2files
date: 2026-12-30
description: "Read JSON records by ID in Go with dalgo2files. It loads records from a folder of JSON files through dal.DB. Writes and queries are not implemented."
summary: dalgo2files reads records by ID from a folder of JSON files through dal.DB. It is read-only: writes and queries are not implemented.
order: 6
schema: techarticle
repo: https://github.com/dal-go/dalgo2files
matrix: json-files
---

[`dalgo2files`](https://github.com/dal-go/dalgo2files) reads records by ID from a folder of JSON files and gives you the same [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB) handle as other [DALgo](/) adapters. DALgo is a [database abstraction layer](/articles/go-database-abstraction-layer/) (DAL) for Go: your code loads records through that handle instead of a store-specific client. JSON is short for JavaScript Object Notation, the text format in those files. The adapter is read-only: writes and queries are not implemented, so choose [dalgo2sqlite](/adapters/dalgo2sqlite/) when you need to change records or run queries.

## Read a record

dalgo2files requires Go 1.27.0, the version in its `go.mod`. Create a folder, put one JSON file per record under the collection name, then call `Get`.

Folder layout:

```text
data/
  users/
    u1.json
```

`data/users/u1.json`:

```json
{"name":"Alice","age":30}
```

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

`NewDB` needs an existing directory. A missing record is not an error: `Get` returns nil and `loaded.Exists()` is false. The listing compiled and ran against [dalgo2files v0.1.5](https://github.com/dal-go/dalgo2files/tree/v0.1.5) on 30 December 2026. `LoadUser` takes `dal.DB`, so the same read can later use a [dalgo2sqlite](/adapters/dalgo2sqlite/) handle. The module is [MIT-licensed](https://github.com/dal-go/dalgo2files/blob/main/LICENSE). The provider ID is `dalgo2files`.

## File layout

`NewSchemaDefinition` takes one definition per collection. `StoreRecordsAs` is either `individual_files` or `single_file`. `RecordFormat` must be `json`.

- `individual_files` stores `{dir}/{collection}/{id}.json`. The file holds the record fields, as in the example above.
- `single_file` stores one array in `{dir}/{collection}/records.json`. Each entry looks like `{"id":"p1","data":{"title":"Hello"}}`.

Store every `single_file` id as a JSON string. The adapter decodes `id` as a string and ignores the decode error, so an entry such as `{"id": 1, "data": {...}}` is never matched. A lookup for key `1` or `"1"` then reports the record as missing. This was checked against v0.1.5 with a file that contained only that numeric id.

Declare every collection you will read. `Get` or `Exists` for a collection that is missing from the schema panics.

`GetMulti` loads each record with `Get` and returns the first error.

## When to use JSON files

Use this adapter for configuration, fixtures, seed data kept in Git, small lookup tables, and tests that only need to read a record by ID. The files stay readable JSON.

Use [dalgo2sqlite](/adapters/dalgo2sqlite/) when you need writes, queries, or indexed lookup. A `single_file` collection is scanned until the id matches, and an `individual_files` collection is read one file at a time.

The built-in [`dalgo2fs`](https://github.com/dal-go/dalgo/tree/main/adapters/dalgo2fs) adapter is a different store: it exposes filesystem metadata as records, not JSON collections.

The [adapter matrix](/adapters/#adapter-json-files) lists the JSON files row.

## Limitations

- Writes are not implemented. `RunReadwriteTransaction` returns `dal.ErrNotImplementedYet`.
- Queries are not implemented. `ExecuteQueryToRecordsReader` and `ExecuteQueryToRecordsetReader` return `dal.ErrNotImplementedYet`.
- Transactions are not implemented. `RunReadonlyTransaction` returns `dal.ErrNotSupported`.
- Schema discovery is not implemented. `Schema()` returns `nil`.

## Alternatives

| Approach | What you call | When it fits |
| --- | --- | --- |
| [`os.ReadFile`](https://pkg.go.dev/os#ReadFile) and [`encoding/json`](https://pkg.go.dev/encoding/json) | Read the file bytes, then `Unmarshal` JSON into a Go value | One program owns one file format and does not need `dal.DB` |
| dalgo2files | `NewDB`, then `Get` by ID | You want those JSON files behind the same `dal.DB` reads as other DALgo adapters |
| [dalgo2sqlite](/adapters/dalgo2sqlite/) | Open a SQLite file or in-memory database | You need writes, queries, transactions, or schema on a local SQL file |

[`os.ReadFile`](https://pkg.go.dev/os#ReadFile) reads a named file and returns its contents. [`encoding/json`](https://pkg.go.dev/encoding/json) encodes and decodes JSON. [SQLite](https://sqlite.org/whentouse.html) is aimed at local data storage for individual applications and, in SQLite's own words, competes with `fopen()`.

## FAQ

### Does dalgo2files support YAML or CSV?

No. `RecordFormat` accepts only `json`. Any other format is rejected when the schema is validated.

### Why did Get miss a record whose id is a number?

In a `single_file` collection the adapter matches only string ids. Store ids as JSON strings, for example `"id": "1"`.

### Does Get return an error when the record is missing?

No. `Get` returns a nil error. Check `record.Exists()` after the call.

## Sources

Checked on 30 December 2026 against [dal-go/dalgo2files](https://github.com/dal-go/dalgo2files) tag [v0.1.5](https://github.com/dal-go/dalgo2files/tree/v0.1.5), commit `c7180162580dbd9cb9d03edc488c6ea5eecb9a31`. License: [MIT](https://github.com/dal-go/dalgo2files/blob/main/LICENSE).
