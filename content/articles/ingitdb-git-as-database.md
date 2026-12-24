---
title: "Git as a database in Go: inGitDB with DALgo"
slug: ingitdb-git-as-database
date: 2026-12-24
description: "Git as a database in Go: how the dalgo2ingitdb adapter stores DALgo records as YAML files in a Git working tree, with commits, locks, and limits."
summary: "Using inGitDB through the dalgo2ingitdb adapter: the on-disk layout, transactions, optional Git commits, file locking, foreign keys, a compiled Go example, and where Git as a database fits."
order: 4
schema: techarticle
---

Git is a distributed version-control system: it records snapshots of files as commits, and branches and pull requests are built on that history. A Database Abstraction Layer (DAL) is a library that sits between application code and a database, so the program stores and loads records without calling one vendor's client; [DALgo](/go/) is an [open-source](https://github.com/dal-go/dalgo) DAL for Go, and [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) explains the idea. Create, Read, Update, and Delete (CRUD) are the four basic record operations. YAML (YAML Ain't Markup Language) and JSON (JavaScript Object Notation) are text formats for structured data. An Application Programming Interface (API) is the set of types and functions a program calls. "Git as a database" means keeping the records themselves as text files in a Git repository, so a data change gets a diff, a review, and a place in the commit history. [`dalgo2ingitdb`](https://github.com/ingitdb/dalgo2ingitdb) is the DALgo adapter that does this for [inGitDB](https://github.com/ingitdb/ingitdb) projects.

Everything below was checked on 24 December 2026 against `dalgo2ingitdb` `main` at commit [`f278fa855d31`](https://github.com/ingitdb/dalgo2ingitdb/commit/f278fa855d31049d7c8342a6fe3d49e0a4971655), which is also the commit tagged `v0.9.9`, and against the [inGitDB repository](https://github.com/ingitdb/ingitdb) `main` at commit [`c3f9a352f4fe`](https://github.com/ingitdb/ingitdb/commit/c3f9a352f4fe158ea3a0d07ead3c1c4b39c40ff7). The Go example was compiled and run against `dalgo2ingitdb` v0.9.9.

## What inGitDB is

The [inGitDB README](https://github.com/ingitdb/ingitdb) describes inGitDB as "an open-source versioned database that stores data in text files (JSON, YAML, columnar storage) with Git-based version control." The point is that data lives in the same repository as code, so branching, merging, and pull-request review work on records the way they work on source files. The README lists configuration, reference tables, and slowly changing data as the intended uses. The hub repository holds planning and documentation under [CC0 1.0](https://github.com/ingitdb/ingitdb/blob/main/LICENSE); the implementation repositories, including the adapter, use the MIT license. The project site is [ingitdb.com](https://ingitdb.com/).

The on-disk layout is written down in the adapter's [`FORMAT.md`](https://github.com/ingitdb/dalgo2ingitdb/blob/main/FORMAT.md). A project has `.ingitdb/root-collections.yaml`, which maps each top-level collection id to a path. Each collection has `.collection/definition.yaml` with its `record_file` settings (name pattern, format, and type) and its `columns`. A collection whose records are one file each keeps them under `$records/`, named by record id, for example `customers/$records/c1.yaml`. Subcollections sit under their parent record's directory, so a contacts record `c1` under the space `family` is stored at `spaces/$records/family/` `contacts/$records/c1.yaml`, and its DALgo key is `spaces/family/contacts/c1`. `FORMAT.md` lists the record formats `yaml`, `json`, `md`, `csv`, `jsonl`, and `ingr`.

## How dalgo2ingitdb works

`dalgo2ingitdb` is described in its README as "the DALgo adapter for an InGitDB project stored in a local Git working tree." It is [MIT-licensed](https://github.com/ingitdb/dalgo2ingitdb/blob/main/LICENSE). Its module depends on `github.com/ingitdb/ingitdb-go/ingitdb`, which supplies the definition reader, and on `github.com/gofrs/flock` for file locks.

**Opening a project.** The constructor is:

```go
func NewDatabase(projectPath string, reader ingitdb.CollectionsReader, options ...DatabaseOption) (dal.DB, error)
```

`projectPath` must be an existing directory, or the call returns an error. The constructor does not read any collection definitions. The `reader` loads the project definition at the start of each transaction; adapter tests pass `validator.NewCollectionsReader()` from `github.com/ingitdb/ingitdb-go/ingitdb/validator`. The directory does not have to be a Git repository: a plain directory works for reads and writes, and there is simply nowhere to commit.

**Transactions and CRUD.** The returned `dal.DB` has `RunReadonlyTransaction` and `RunReadwriteTransaction`. Inside a read-write transaction the handle supports `Get`, `Exists`, `GetMulti`, `Insert`, `Set`, `Update`, `Delete`, and their multi-record forms. `Insert` of an existing key fails with an error that matches `record.ErrRecordExists`. Deleting a missing record returns nil. `Update` fails if the record does not exist, and it rejects preconditions.

A read-write transaction snapshots each file before its first change. If the callback returns an error, or the optional Git commit fails, the touched files are restored to their state before the transaction. The whole transaction runs under one exclusive lock, so cooperating adapter writers on the same tree take turns.

**Optional Git commits.** A commit happens only when the transaction carries a message set with `dal.TxWithMessage(...)`, wrote at least one record file, and the project is inside a Git work tree. The adapter builds the commit with Git plumbing and a temporary index: it starts from `HEAD`, adds only the record files the transaction wrote, and moves `HEAD` with a compare-and-swap `update-ref`. Unrelated changes that were already staged are not included. The repository's real index is not updated, though. In the run below, `git status` afterwards showed the two committed record files as staged deletions, and `git reset` put the index back in line with `HEAD`.

**Queries.** A structured query reads every record of one collection and applies `WHERE`, `GROUP BY`, `HAVING`, `ORDER BY`, offset, limit, and column projection in memory. Querying a collection that is not defined returns no rows.

**File locking.** Reads take shared advisory locks and writes take exclusive ones, using `gofrs/flock`. The `Database` type comment is blunt about the limits: on Unix `flock` is advisory, so a plain `git`, an editor, or `rm` ignores it, and locks are per file, so a change across several files is not atomic as a unit. The adapter reports `dal.NoConcurrency`, and the comment says callers must not open concurrent writing connections against the same tree. The contract is single-writer.

**Foreign keys and computed columns.** A column can name a `foreign_key` collection. `Insert`, `Set`, and `Update` check that each referenced parent record exists, and `Delete` refuses to remove a record that another record still references. A computed column is one with a formula. Writes that supply a value for a computed column are rejected, and reads add the computed values to the returned record. One thing the adapter did not do in a test run: a record missing a column marked `required: true` was stored without an error. Schema checks of that kind belong to inGitDB's own validation tooling, such as the `ingitdb validate` command the project site describes.

**Owner access policies.** An owner can add `.ingitdb/access/manifest.yaml` with `enabled: true` and a list of policy files in the `tugql.org/access/v1` format. `NewDatabase` loads the manifest and its policies and returns a handle wrapped with DALgo's access policies. Computed columns are not returned while owner policies are enabled. `WithStoredOnlyReads()` gives the same stored-fields-only reads for applications that enforce policies above the adapter.

## A Go example

The project directory needs the registry and one collection definition before the program runs:

```text
project/.ingitdb/root-collections.yaml      -> customers: customers
project/customers/.collection/definition.yaml
```

```yaml
record_file:
    name: '{key}.yaml'
    format: yaml
    type: map[string]any
columns:
    name:
        type: string
        required: true
    active:
        type: bool
columns_order:
    - name
    - active
```

`SaveCustomer` and `ActiveCustomers` take a `dal.DB`. They do not import the adapter, so the same functions can be called with another DALgo adapter. Only `main` names inGitDB.

```go
package main

import (
	"context"
	"errors"
	"fmt"
	"log"

	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/record"
	"github.com/ingitdb/dalgo2ingitdb"
	"github.com/ingitdb/ingitdb-go/ingitdb/validator"
)

// Customer is one record in the "customers" collection.
type Customer struct {
	Name   string
	Active bool
}

func (Customer) CollectionName() string { return "customers" }

var Customers = dal.CollectionOf[string, Customer]()

// SaveCustomer is application code: it only knows dal.DB.
func SaveCustomer(ctx context.Context, db dal.DB, id string, c Customer) error {
	return db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		_, err := Customers.InsertWithID(ctx, tx, id, c)
		return err
	}, dal.TxWithMessage("Add customer "+id))
}

// ActiveCustomers reads through a read-only transaction.
func ActiveCustomers(ctx context.Context, db dal.DB) ([]string, error) {
	var names []string
	err := db.RunReadonlyTransaction(ctx, func(ctx context.Context, tx dal.ReadTransaction) error {
		query := dal.From(dal.NewRootCollectionRef("customers", "")).NewQuery().
			WhereField("Active", dal.Equal, true).
			OrderBy(dal.AscendingField("Name")).
			SelectIntoRecord(nil)
		reader, err := tx.ExecuteQueryToRecordsReader(ctx, query)
		if err != nil {
			return err
		}
		defer reader.Close()
		for {
			rec, err := reader.Next()
			if errors.Is(err, dal.ErrNoMoreRecords) {
				return nil
			}
			if err != nil {
				return err
			}
			data := rec.Data().(map[string]any)
			names = append(names, fmt.Sprint(data["Name"]))
		}
	})
	return names, err
}

func main() {
	ctx := context.Background()
	db, err := dalgo2ingitdb.NewDatabase("project", validator.NewCollectionsReader())
	if err != nil {
		log.Fatal(err)
	}
	for id, c := range map[string]Customer{
		"c1": {Name: "Ada", Active: true},
		"c2": {Name: "Grace", Active: false},
	} {
		if err := SaveCustomer(ctx, db, id, c); err != nil {
			log.Fatal(err)
		}
	}
	got, err := Customers.GetData(ctx, db, "c1")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("c1: %+v\n", got)
	names, err := ActiveCustomers(ctx, db)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("active:", names)

	// The second insert fails because c1 already exists, so c3 is rolled back.
	err = db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		if _, err := Customers.InsertWithID(ctx, tx, "c3", Customer{Name: "Alan", Active: true}); err != nil {
			return err
		}
		_, err := Customers.InsertWithID(ctx, tx, "c1", Customer{Name: "Dup", Active: true})
		return err
	})
	fmt.Println("rollback error is already-exists:", record.IsAlreadyExists(err))
	exists, err := db.Exists(ctx, record.NewKeyWithID("customers", "c3"))
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("c3 exists after rollback:", exists)
}
```

The program printed:

```text
c1: {Name:Ada Active:true}
active: [Ada]
rollback error is already-exists: true
c3 exists after rollback: false
```

It wrote `project/customers/$records/c1.yaml` containing `Name: Ada` and `Active: true`, and `git log --oneline` showed one commit per saved customer, `Add customer c1` and `Add customer c2`, on top of the initial commit. The field names in the file are the exported Go field names, `Name` and `Active`. Adding `yaml:"name"` tags to the struct did not change that in this run, and a query filtered on `active` returned nothing, which is why the query filters on `Active`. Run the same program against a copy of the directory that is not a Git repository and the records are written the same way, with no commits.

## When Git as a database fits, and when it does not

It fits when the data changes slowly and people want to review those changes:

- Configuration catalogs and feature settings that ship with the code that reads them.
- Reference datasets, such as country lists, tax rates, or product categories, where a wrong edit should be visible in a pull request.
- Documentation and metadata registries kept next to the project they describe.
- Small team tools where one person or one job writes at a time, and history matters more than write throughput.
- Data checked in CI, where a branch can be validated before it is merged.

It is a poor fit when many writers change records at the same time. Online Transaction Processing (OLTP) is the workload of many short concurrent reads and writes, such as orders or payments. The adapter's single-writer contract rules that out for one working tree. High write throughput, large binary files, and low-latency writes from several regions are also poor fits. PostgreSQL, SQLite, or Firestore are the stores for those workloads, and DALgo has adapters for them on the [adapter matrix](/adapters/).

## Compared with plain files and with Dolt

**Plain JSON or YAML files.** Reading and writing files yourself is simple, and Git versions them just as well. What you then write by hand is the rest: a schema per collection, key-to-path mapping including subcollections, locking, rollback when one of several writes fails, and referential checks. `dalgo2ingitdb` puts those behind the `dal.DB` interface, using the collection definitions in the project. If all you need is to read a few JSON files, the read-only [`dalgo2files`](https://github.com/dal-go/dalgo2files) adapter is smaller.

**Dolt.** The [Dolt documentation](https://docs.dolthub.com/) describes Dolt as "a SQL database you can fork, clone, branch, merge, push and pull just like a Git repository", and says "Git versions files, Dolt versions tables." You connect to it like a MySQL database and run SQL. The difference from inGitDB is the storage and the interface: Dolt is a SQL server with its own storage and command-line tool, while inGitDB keeps records as text files inside an ordinary Git repository, and `dalgo2ingitdb` reaches them through DALgo's record and structured-query API rather than SQL. Choose by which model your application already uses. This page does not compare their speed.

## FAQ

### Does dalgo2ingitdb need a Git repository?

No. `NewDatabase` only requires `projectPath` to be an existing directory. In a directory that is not a Git work tree, reads and writes work, and a transaction message does not create a commit. Commits are made only inside a Git work tree, and only when the transaction has a message and wrote at least one record file.

### How does dalgo2ingitdb handle concurrent writes?

It serializes read-write transactions from cooperating adapter users with one exclusive lock per project, and it reports `dal.NoConcurrency`. Its file locks are advisory on Unix, so other programs such as `git` or an editor do not respect them. The adapter's contract is single-writer: do not run concurrent writing connections against the same tree.

### Can the same Go code use PostgreSQL or Firestore instead of inGitDB?

Yes, for the operations each adapter implements. Application functions that accept `dal.DB`, like `SaveCustomer` in the example, do not import `dalgo2ingitdb`. Which adapter is opened is decided where the program starts. Operations an adapter does not support return an error, so check the [adapter matrix](/adapters/) for the target store.

### When should you use Git as a database in Go?

When records change slowly and benefit from diffs, pull-request review, branches, and history: configuration, reference data, and metadata registries maintained by a small number of writers. Use a database server instead for high-concurrency OLTP workloads, heavy write traffic, or large binary data.

## Sources

Public repository source and documentation, checked on 24 December 2026.

- [ingitdb/dalgo2ingitdb](https://github.com/ingitdb/dalgo2ingitdb) `main` at [`f278fa855d31`](https://github.com/ingitdb/dalgo2ingitdb/commit/f278fa855d31049d7c8342a6fe3d49e0a4971655) (tag `v0.9.9`): `README.md`, `FORMAT.md`, `go.mod`, `database.go`, `tx_readonly.go`, `tx_readwrite.go`, `query.go`, `git_commit.go`, `filelock.go`, `foreign_keys.go`, `write_validation.go`, `computed_columns.go`, and `access_manifest.go`. License: [MIT](https://github.com/ingitdb/dalgo2ingitdb/blob/main/LICENSE).
- [ingitdb/ingitdb](https://github.com/ingitdb/ingitdb) `main` at [`c3f9a352f4fe`](https://github.com/ingitdb/ingitdb/commit/c3f9a352f4fe158ea3a0d07ead3c1c4b39c40ff7), README. License: [CC0 1.0](https://github.com/ingitdb/ingitdb/blob/main/LICENSE).
- [inGitDB project site](https://ingitdb.com/).
- [dal-go/dalgo](https://github.com/dal-go/dalgo) `main` at [`ae226952435b`](https://github.com/dal-go/dalgo/commit/ae226952435bd053ba7f6227072526d75660479e): `dal.DB`, transaction options, query builder. License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [Dolt documentation: What is Dolt?](https://docs.dolthub.com/).
- [Adapter matrix](/adapters/), [Why use DALgo](/articles/why-use-dalgo/), and [When to use DALgo, and when not to](/articles/when-to-use-dalgo/).
