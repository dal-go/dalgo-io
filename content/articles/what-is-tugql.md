---
title: "What is TugQL? A YAML query format for structured queries"
slug: what-is-tugql
date: 2026-12-25
description: "What is TugQL? A YAML query format for Go with lossless serialization of dal.StructuredQuery, canonical output, strict checks, and a text syntax."
summary: "A practical explainer of TugQL YAML in Go: why keep structured queries as YAML, how Serialize and Deserialize round-trip dal.StructuredQuery, how the TugQL text syntax fits in, and when SQL or an ORM is the better tool."
order: 6
schema: techarticle
---

YAML (YAML Ain't Markup Language) is a text format for structured data that people can read and edit. An Abstract Syntax Tree (AST) is the tree of nodes a program builds from a query, where each node is one part such as a source, a filter, or a sort order. A Database Abstraction Layer (DAL) is a library that sits between application code and a database, so the program reads records without calling one vendor's client; [DALgo](/go/) is an [open-source](https://github.com/dal-go/dalgo) DAL for Go, described in [Database abstraction layer in Go](/articles/go-database-abstraction-layer/). SQL (Structured Query Language) is the text language relational databases use for queries. JSON (JavaScript Object Notation) is another text format for structured data, and an Application Programming Interface (API) is the set of types and functions a program calls. TugQL is a YAML query format for DALgo: it writes a `dal.StructuredQuery`, DALgo's structured query AST, as a YAML document and reads it back. The package reference and the node-to-YAML mapping table are on the [TugQL page](/tugql/). This article is the practical side: why you would keep a query as YAML, how the round trip works in Go, and where it stops being the right tool.

The facts below were checked on 25 December 2026 against [`dal-go/dalgo`](https://github.com/dal-go/dalgo) `main` at commit [`c665389b01c8`](https://github.com/dal-go/dalgo/commit/c665389b01c892adbe2727b49d65f03d8142364b), which is also the commit tagged `v0.105.6`. The Go code was compiled and run against that checkout.

## The package

TugQL YAML lives in [`github.com/dal-go/dalgo/tugql`](https://github.com/dal-go/dalgo/tree/main/tugql), inside the DALgo Go module, which is under the [MIT license](https://github.com/dal-go/dalgo/blob/main/LICENSE). There is no separate `tugql/go.mod`, so you add it with the module:

```text
go get github.com/dal-go/dalgo
```

The package imports `github.com/dal-go/dalgo/dal` and `gopkg.in/yaml.v3`. Its `doc.go` says it "adds no YAML dependency to dal", and no file in `dal/` imports a YAML library.

The four YAML functions are:

```go
func Serialize(q dal.StructuredQuery) ([]byte, error)
func Deserialize(data []byte) (dal.StructuredQuery, error)
func SerializeTugQL(q dal.StructuredQuery) ([]byte, error)
func DeserializeTugQL(data []byte) (dal.StructuredQuery, error)
```

`SerializeTugQL` and `DeserializeTugQL` call `Serialize` and `Deserialize`. `tugql.Equal(a, b dal.StructuredQuery) bool` compares two queries structurally, which is how the round-trip tests check the result.

## Two representations: YAML and text

The package README describes two forms that meet at the same `dal.StructuredQuery`.

**TugQL YAML** is the serialization. `Serialize` turns a query into a canonical YAML document, and `Deserialize` turns the document back into a query. It is meant for storing, diffing, and passing queries, not for typing them from scratch.

**TugQL text** is an additive authoring syntax that reads like SQL with the clauses in a different order: `parameters (...)` comes first and `select ...` comes last. `ParseTugQL(source string)` returns a `TugQLDocument` and diagnostics. `ResolveTugQL(doc, context)` checks the document against schemas the caller authorizes in `TugQLResolveContext.AuthorizedSchemas` and lowers supported constructs into a `dal.StructuredQuery`, available as `TugQLResolved.Query`. `FormatTugQL(doc, options)` formats the source. The README states that the text form "does not replace or change" the YAML `Serialize`/`Deserialize` APIs.

So a query written as text can be resolved and then saved as YAML, and a YAML file can be loaded and executed without any text parsing.

## What TugQL YAML covers

The README's covered subset is a recursive `From` tree over root `CollectionRef` sources, `Where`, `GroupBy`, `Having`, `OrderBy`, `Limit`/`Offset`, and the `Columns` projection. Expressions include fields, constants, arrays, parameters, arithmetic, aggregate functions, and `COUNT(*)`. Conditions include comparisons, `and`/`or` groups, and the null tests `isNull` and `isNotNull`. The operators listed in the mapping table are `==`, `In`, `>`, `>=`, `<`, and `<=`; the package's operator table also accepts `NotIn`.

`Serialize` rejects what it cannot represent, with an error, instead of dropping it. The README names `CollectionGroupRef` or a parented `CollectionRef`, a cursor (`StartFrom`), and operators outside the supported set. In a run against `main`, serializing a query with `StartFrom` returned `query is not representable as TugQL: cursor (StartFrom) is not supported by TugQL`, and a collection-group source returned `query is not representable as TugQL: unsupported From source dal.CollectionGroupRef`. `StartAfter` cursors are rejected the same way in `serialize.go`.

`Deserialize` is strict too. It decodes with `KnownFields(true)`, so an unknown key is an error, and it rejects a file with more than one YAML document. On bad input it returns an error and no partial query.

## YAML examples

These two files are copied from [`tugql/examples/`](https://github.com/dal-go/dalgo/tree/main/tugql/examples). The first selects two columns, renames one, sorts, and pages with `limit` and `offset`:

```yaml
from:
  name: products
  alias: p
columns:
  - field: name
  - field: price
    as: amount
orderBy:
  - field: name
  - field: price
    desc: true
limit: 25
offset: 50
```

The second nests an `or` group inside an `and` group, with an `In` list:

```yaml
from:
  name: users
columns:
  - field: id
  - field: name
where:
  and:
    - op: '>='
      left:
        field: age
      right:
        value: 18
    - or:
        - op: In
          left:
            field: status
          right:
            values:
              - active
              - pending
        - op: ==
          left:
            field: country
          right:
            value: US
orderBy:
  - field: name
limit: 100
```

Both files load with `Deserialize`. Neither is in canonical key order, though. `Serialize` writes `columns` after `limit` and `offset`, so re-serializing either file gives a structurally equal query but different bytes. `aggregation.tugql.yaml` in the same folder was already canonical and came back byte-identical.

## Go example

```go
package main

import (
	"bytes"
	"fmt"
	"log"
	"os"

	"github.com/dal-go/dalgo/tugql"
)

func main() {
	data, err := os.ReadFile("examples/columns-paged.tugql.yaml")
	if err != nil {
		log.Fatal(err)
	}

	// YAML -> dal.StructuredQuery
	q, err := tugql.Deserialize(data)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("from:", q.From().Base().Name(), "limit:", q.Limit(), "offset:", q.Offset())

	// dal.StructuredQuery -> canonical YAML, then back again
	out, err := tugql.Serialize(q)
	if err != nil {
		log.Fatal(err)
	}
	again, err := tugql.Deserialize(out)
	if err != nil {
		log.Fatal(err)
	}
	twice, err := tugql.Serialize(again)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("structurally equal:", tugql.Equal(q, again))
	fmt.Println("input equals canonical:", bytes.Equal(data, out))
	fmt.Println("second serialization identical:", bytes.Equal(out, twice))

	// Strict decoding: an unknown key is an error.
	_, err = tugql.Deserialize([]byte("from:\n  name: users\n  colour: red\n"))
	fmt.Println("unknown key error:", err)
}
```

Output:

```text
from: products limit: 25 offset: 50
structurally equal: true
input equals canonical: false
second serialization identical: true
unknown key error: invalid TugQL YAML: yaml: unmarshal errors:
  field colour not found in from
```

The text form, using the README's own example, resolved `from Invoice as i` / `select i.Id` against an authorized `Invoice` schema with one `Id` field. `resolved.Query` serialized to a document with `from.name: Invoice`, `from.alias: i`, and one column `Id` with `source: i`. Selecting `i.Secret`, which the schema does not list, produced one diagnostic with code `unauthorized_field`. `FormatTugQL` returned the source unchanged with no diagnostics.

## Why keep queries as YAML

- **Saved queries in Git.** A canonical YAML file diffs line by line, and a reviewer can read the filter without running anything. After the first canonical serialization, later round trips are byte-identical, so re-saving a query does not create noise in the diff. This suits repositories that keep data and configuration as files, as described in [Git as a database in Go: inGitDB with DALgo](/articles/ingitdb-git-as-database/). [DataTug](/datatug/) is one project that points at portable queries in TugQL.
- **Validation before runtime.** The package publishes a JSON Schema (draft 2020-12) generated from the Go types, `schema/schema.json`, so an editor or a CI job can check a `.tugql.yaml` file without Go. The schema and examples are listed on [/tugql/](/tugql/#artifacts) and at [/tugql/examples/](/tugql/examples/).
- **One query shape across backends.** The file describes a `dal.StructuredQuery`, and a DALgo adapter decides how to run it. Each adapter supports a different subset, so check the [adapter matrix](/adapters/) for the store you target; an adapter that cannot run a construct returns an error.
- **Handoff between tools and a Go backend.** A UI, a CLI, or a coding agent can send a YAML document, and the backend rejects unknown keys instead of ignoring them. With the text form, `ResolveTugQL` also checks names against the schemas the caller authorizes.

## When not to use TugQL

- **Vendor-specific SQL.** Window functions, database-specific hints, and DDL or migrations are outside the structured query model. Write that SQL directly, or use a generator such as [sqlc](/articles/dalgo-vs-sqlc/).
- **Writes.** TugQL YAML serializes read queries. Inserts, updates, and deletes go through DALgo transactions, described in [Database transactions in Go](/articles/go-database-transactions/).
- **Cursor paging and collection groups.** `StartFrom`, `StartAfter`, `CollectionGroupRef`, and parented collections are rejected by `Serialize`. Code that depends on them should keep the query in Go or use the driver's own API.
- **Queries that already live in Go.** If a query is built once in code and never stored or exchanged, building the `dal.StructuredQuery` directly is simpler than writing YAML for it.

An ORM maps objects to tables and usually generates SQL. TugQL does neither: it stores a query that DALgo already models. The comparison of Go ORMs and query tools is in [Go ORM and data-access libraries compared (2026)](/articles/go-orm-comparison-2026/).

## FAQ

### Is TugQL a replacement for SQL?

No. TugQL YAML is a YAML serialization of DALgo's `dal.StructuredQuery` for a read-only subset of queries. The separate TugQL text syntax looks like SQL but puts `parameters` first and `select` last. SQL with vendor-specific features stays with the database driver.

### Does TugQL support write queries like INSERT or UPDATE?

No. TugQL YAML covers the read-only structured query model. Writes in DALgo happen inside transactions on the database handle.

### What is the difference between TugQL YAML and the TugQL text syntax?

TugQL YAML is the storage form: `Serialize` and `Deserialize` convert between YAML and `dal.StructuredQuery`. The text syntax is for authoring: `ParseTugQL` parses it, `ResolveTugQL` checks it against authorized schemas and lowers it to the same `dal.StructuredQuery`, and `FormatTugQL` formats it.

### Does adding TugQL pull a YAML dependency into dal?

No. The `tugql` package uses `gopkg.in/yaml.v3`, and the package documentation says it adds no YAML dependency to `dal`. It is part of the `github.com/dal-go/dalgo` module.

## Sources

Public repository source and site pages, checked on 25 December 2026.

- [dal-go/dalgo](https://github.com/dal-go/dalgo) `main` at [`c665389b01c8`](https://github.com/dal-go/dalgo/commit/c665389b01c892adbe2727b49d65f03d8142364b) (tag `v0.105.6`): [`tugql/README.md`](https://github.com/dal-go/dalgo/blob/main/tugql/README.md), `tugql/doc.go`, `tugql/serialize.go`, `tugql/deserialize.go`, `tugql/operators.go`, `tugql/tugql_api.go`, `tugql/tugql_resolve.go`, `tugql/tugql_format.go`, [`tugql/examples/`](https://github.com/dal-go/dalgo/tree/main/tugql/examples), and `tugql/schema/`. License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [TugQL YAML in Go](/tugql/) and [TugQL examples](/tugql/examples/).
- [DataTug and DALgo](/datatug/), [Git as a database in Go: inGitDB with DALgo](/articles/ingitdb-git-as-database/), and [Database abstraction layer in Go](/articles/go-database-abstraction-layer/).
