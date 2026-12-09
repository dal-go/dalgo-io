---
title: "Hexagonal architecture in Go: storage as a port"
slug: hexagonal-architecture-go-storage
date: 2026-12-04
description: "Hexagonal architecture in Go: a storage port, DALgo adapters behind it, and why domain code does not import a database driver."
summary: Storage is a port in a Go service. The port can be a repository interface or dal.DB, and DALgo adapters are the implementations wired in main and swapped in tests.
order: 1
schema: techarticle
---

[Hexagonal architecture](https://alistair.cockburn.us/hexagonal-architecture/), which Alistair Cockburn also calls ports and adapters, is a way of building an application so that users, programs, tests, and batch scripts can drive it, and so that it can be developed apart from its runtime devices and databases. A port is one purposeful conversation at the application boundary, expressed as an application programming interface (API) that any matching device can plug into. An adapter is the technology-specific code that turns that API into the signals one device uses, and turns the device's signals back into the API. A [database abstraction layer](/articles/go-database-abstraction-layer/) (DAL) is a library that sits between application code and a database so the program can store and load records without calling one vendor's client; [Wikipedia](https://en.wikipedia.org/wiki/Database_abstraction_layer) uses the same name. [DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) DAL for [Go](https://go.dev/) and TypeScript; the Go module is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo). [SQL](https://en.wikipedia.org/wiki/SQL), short for Structured Query Language, is the query language of a relational database. [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), short for create, read, update, and delete, names the four record operations. An [ORM](https://en.wikipedia.org/wiki/Object%E2%80%93relational_mapping), short for object-relational mapping, is a library that turns program objects into rows of a relational database and back.

This page uses storage as the worked example of that pattern in a Go service. [Repository pattern in Go with a swappable storage backend](/articles/go-repository-pattern/) is the small `Get` and `Save` interface in front of [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB). [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) defines the layer and lines it up with `database/sql`, sqlx, GORM, ent, and sqlc. [Testing Go code without a database: in-memory adapter vs a golang mock database](/articles/test-go-without-database-mocks/) compares a hand-written fake, a generated mock, the in-memory adapter, and a real-database integration test. [Database transactions in Go: the closure pattern, read-only vs read-write](/articles/go-database-transactions/) is how `RunReadwriteTransaction` commits and rolls back. [Switching between PostgreSQL and Firestore in Go without rewriting business code](/articles/switch-postgres-to-firestore/) is the same records on two stores. The support inventory is [/adapters/](/adapters/), PostgreSQL is [the dalgo2postgres adapter](/adapters/dalgo2postgres/), SQLite is [the dalgo2sqlite adapter](/adapters/dalgo2sqlite/), the shortest program is the [quick start](/quickstart/), and short product answers are the [FAQ](/faq/). The handle is [/interfaces/](/interfaces/), typed collections are [/collections/](/collections/), and the Go overview is [/go/](/go/).

## What Cockburn means by a port and an adapter

Cockburn's original description is the 2005 article [Hexagonal architecture](https://alistair.cockburn.us/hexagonal-architecture/), headed as a technical report dated 4 September 2005. The intent he states is to allow an application to equally be driven by users, programs, automated test or batch scripts, and to be developed and tested in isolation from its eventual run-time devices and databases.

He defines the two parts by the conversation, not by a diagram. A port evokes a port on an operating system or an electronics gadget: any device that adheres to the protocol can be plugged in. The protocol is the purpose of the conversation, and it takes the form of an API. For each external device there is an adapter that converts the API into the signals that device needs, and the other way around. The application has a semantically sound interaction with the adapters on all sides of it, without knowing the nature of the things on the other side.

On the storage side he is explicit. If the database moves from a SQL database to a flat file or any other kind of database, the conversation across the API should not change. Adapters for that same port include a SQL adapter, a flat file adapter, and an adapter to what he calls a mock database: one that sits in memory and does not depend on the real database being present. His sample code is a `RateRepository` interface, a factory, an in-memory implementation, and an application constructor that receives the repository. The user-interface code and the test code pass the repository in. The application calls `getRate`. It does not open a database.

The hexagon is the drawing, not a quota. Cockburn writes that the hexagon is not a hexagon because the number six is important. It leaves room to insert ports and adapters, instead of forcing the picture into a one-dimensional stack of layers. He says many applications have only two ports, the user-side dialog and the database-side dialog, and that his own selection tends toward two, three, or four.

He also names the asymmetry he had set aside. Primary actors drive the application. Secondary actors are ones the application drives, to get an answer or to send a notification. He writes that the two flavors could also be called driving adapters and driven adapters. A database is a secondary actor. The natural test stand-in he names for it is an in-memory substitute. The word he uses in 2005 is "mock". [Testing Go code without a database](/articles/test-go-without-database-mocks/) uses [Martin Fowler's later distinction](https://martinfowler.com/bliki/TestDouble.html): a mock is pre-programmed with the calls it expects, and a fake is a working shortcut, with an in-memory database as Fowler's own example of a fake. DALgo's in-memory adapter is that working store. It is the stand-in Cockburn describes, under Fowler's name for it.

Cockburn points at the dependency rule that keeps the inside clean. He quotes Robert C. Martin's formulation: high-level modules should not depend on low-level modules; both should depend on abstractions; abstractions should not depend on details; details should depend on abstractions. In the sample, that is the constructor argument. The application depends on `RateRepository`. The SQL driver, if there is one, implements that interface and is passed in from outside.

## Why the domain does not import a database driver

In Go the leak is an import. A domain package that imports `github.com/jackc/pgx/v5`, `modernc.org/sqlite`, or `cloud.google.com/go/firestore` knows which database it talks to. Replacing the database, or running the package in a test with no server, means editing that package. Cockburn's rule is the opposite shape: the conversation stays on the port, and the driver lives in an adapter plugged in from outside.

The place that plugs adapters in is the composition root. In a Go program that is usually `main`. `main` imports one adapter, opens it, and passes the port into everything else. HTTP handlers, jobs, and the test of the domain accept the port. They do not import the driver. A driving adapter, such as an HTTP handler, calls the application. A driven adapter, such as Postgres or Firestore, is what the application calls.

DALgo is one way to draw the storage port, because the core README describes the library as a database abstraction layer whose storage backend remains an implementation choice. The same README says adapters can return [`dal.ErrNotSupported`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#ErrNotSupported) for a capability their backend cannot provide. The port is the shared conversation. It is not a promise that every sentence in that conversation runs on every adapter. The [adapter matrix](/adapters/) is the inventory of what each adapter implements.

## Two ways to define the storage port

Both of the following type-check against the modules listed at the end of this page. They put the driver import in different places, and they draw the port at different widths.

### A repository the domain owns

The [repository pattern](https://martinfowler.com/eaaCatalog/repository.html), as Fowler describes it, mediates between the domain and data-mapping layers with a collection-like interface. In Go that is an ordinary interface: `Get` and `Save`, with types the rest of the program already has. The domain package declares `NoteStore`. Callers depend on `NoteStore`. One other package, or `main`, constructs the implementation with a `dal.DB` and passes the interface inward.

That split matches Cockburn's `RateRepository`. The domain does not import `dal`, and it does not import a driver. A test can implement `NoteStore` with a hand-written fake and never open DALgo. The port stays as small as the use case, so the domain cannot call a join or an aggregate the production adapter does not have.

The cost is the extra type and the mapping. Every new operation is a method you add to the interface and implement for each adapter you ship. Two `Save` calls are two transactions unless one method does both writes itself. The [repository article](/articles/go-repository-pattern/) is the longer listing of this shape, including a SQLite file that the test on that page actually opened.

### dal.DB, dal.ReadSession, and dal.ReadwriteSession

The other drawing is to depend on DALgo's own interfaces and skip the repository. The [core README at v0.105.0](https://github.com/dal-go/dalgo/blob/v0.105.0/README.md) says most applications should accept `dal.DB`, `dal.ReadSession`, or `dal.ReadwriteSession` in their services instead of a concrete adapter type.

Those three are different widths, from `dal/db_database.go` and `dal/session.go` in that module:

- [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB) is the caller-facing handle. It embeds `dal.Backend`: identity, adapter, schema, transactions, and `dal.ReadSession`. `dal.NewDB` wraps an adapter's backend so validation and before-save hooks run before the adapter is entered. The interface is sealed by an unexported method. An adapter returns one by calling `dal.NewDB`. A decorator can embed a `dal.DB` and promote that method, which is the pattern the comment on `dal.DB` describes.
- [`dal.ReadSession`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#ReadSession) is the read operations: get, get-multi, and query. A `dal.DB` implements it, so a function that only reads can take `dal.ReadSession` and be called with the database handle.
- [`dal.ReadwriteSession`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#ReadwriteSession) is `ReadSession` plus `WriteSession`. Writes are set, insert, update, and delete. [`dal.ReadwriteTransaction`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#ReadwriteTransaction) embeds it, which is why the transaction callback can write.

`dal.DB` does not implement `dal.WriteSession`. A variable of type `dal.DB` cannot be passed to `SetByID`, and it has no `Set` method. The same is true of the concrete SQL handles: `*dalgo2postgres.Database` and `*dalgo2sqlite.Database` implement `dal.DB` and do not implement `dal.WriteSession`. The portable write on this page is `RunReadwriteTransaction`. The callback receives a `dal.ReadwriteTransaction`, and that value is a `dal.ReadwriteSession`.

`dal.NewDB` documents one further case. When the backend itself implements `WriteSession`, the wrapper `NewDB` returns also implements `WriteSession`, and those out-of-transaction writes go through the same validation pipeline. The value returned by `dalgo2memory.New` is that kind of wrapper. The test below type-asserts it to `dal.WriteSession` and expects success. The static type of the return is still `dal.DB`, so the assertion is required before those methods are visible. `NoteStore` does not assert. Code that accepts `dal.DB` reaches writes through the transaction.

The README's opening sample calls `db.Set` and `dal.NewKeyWithID`. Against v0.105.0 that sample does not compile. `dal.DB` has no `Set` method, and the constructors are [`record.NewKeyWithID`](https://github.com/dal-go/record) and `record.NewRecordWithData` in module `github.com/dal-go/record`. The typed-collection path below is the one that compiled. A missing record is `record.IsNotFound`, from the same module. The README text that mentions `dal.IsNotFound` and `dal.ErrRecordNotFound` does not match this version of the module.

The trade-off against a repository you own is honest. The domain imports `github.com/dal-go/dalgo/dal` and does not import a driver, which already satisfies Cockburn's rule about the database. Replacing DALgo with `database/sql` or with an ORM means editing the domain, unless a `NoteStore` stands in front. The interface is also wide. A call the in-memory adapter runs can return `dal.ErrNotSupported` on another adapter. A small repository cannot express that call. Use `dal.DB` when the swap you need is among DALgo adapters, including the in-memory one. Use a repository you own when the domain must stay free of DALgo as well, or when the port should be narrower than the whole DAL.

## Driven adapters and the composition root

A driven adapter is a package that implements the storage port for one technology. In DALgo that package implements `dal.Backend`, and its constructor passes the backend to `dal.NewDB`, which returns `dal.DB`. The core README lists two adapters inside the core module: [`dalgo2memory`](https://github.com/dal-go/dalgo/tree/v0.105.0/adapters/dalgo2memory), the in-memory database for tests, examples, and local development, and `dalgo2fs`, a filesystem adapter. PostgreSQL, SQLite, and Firestore are separate modules. The [adapter matrix](/adapters/) is the public inventory of status and limits. The README names further adapter modules. This page uses the four the listing opens.

Wiring belongs in `main`, which is the composition root:

- `dalgo2memory.New` takes a profile. `SingleWriterProfile` selects a single-writer transaction bundle, which the comment compares to SQLite. `FirestoreProfile` selects Firestore's transaction bundle. A nil profile panics. `NewDB` is deprecated: it calls `New(FirestoreProfile())` so existing callers keep a default, and the comment says a platform-independent library should not imply one vendor's transaction semantics unless the call site names them.
- [`dalgo2sqlite.NewDatabaseWithOptions`](https://github.com/dal-go/dalgo2sqlite) opens a SQLite file through `modernc.org/sqlite` and returns `*dalgo2sqlite.Database`. The recordset names the primary-key column. The caller closes the database. The [SQLite adapter page](/adapters/dalgo2sqlite/) is the reference, including how a table is created.
- [`dalgo2postgres.NewDatabaseWithOptions`](https://github.com/dal-go/dalgo2postgres) opens a Postgres data-source name through `github.com/jackc/pgx/v5/stdlib` and returns `*dalgo2postgres.Database`. The recordset names the same primary-key column the SQLite opener uses, so the typed `Save` has a column for the key id. The constructor comment says it forces the structured-query dialect to `postgres`. The caller closes the database. The [PostgreSQL adapter page](/adapters/dalgo2postgres/) is the reference.
- [`dalgo2firestore.NewDatabase`](https://github.com/dal-go/dalgo2firestore) wraps a `*firestore.Client` and returns `dal.DB`. An empty id or a nil client panics. The caller closes the client.

`main` picks one of those, calls `notes.NewNoteStore`, and passes the `NoteStore` to the rest of the process. The notes package in the next section imports `dal` and `record`. It does not import an adapter. The [quick start](/quickstart/) is the shorter version of opening the in-memory adapter alone.

## A notes port, a transaction, and main

The first file is the port and one DALgo implementation of it. `LoadNote` takes a `dal.ReadSession`, so it can be called with a `dal.DB` or with a transaction. `SaveNote` takes a `dal.ReadwriteSession`. `NoteStore.Save` obtains that session by starting `RunReadwriteTransaction`. Callers of `NoteStore` never see the transaction type.

```go
package notes

import (
	"context"

	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/record"
)

// Note is the record stored in the "notes" collection.
// SQL adapters write the exported field names as column names.
// The id is the record key, not a field of Note.
type Note struct {
	Title string
	Body  string
}

func (Note) CollectionName() string { return "notes" }

// Notes is a session-less handle. Reads take a dal.ReadSession.
// Writes take a dal.WriteSession, which a plain dal.DB is not.
var Notes = dal.CollectionOf[string, Note]()

// NoteStore is a port this package owns. Callers do not import a driver.
type NoteStore interface {
	Get(ctx context.Context, id string) (Note, error)
	Save(ctx context.Context, id string, note Note) error
}

type noteStore struct {
	db dal.DB
}

// NewNoteStore binds the port to any dal.DB. main passes the adapter.
func NewNoteStore(db dal.DB) NoteStore {
	return noteStore{db: db}
}

func (s noteStore) Get(ctx context.Context, id string) (Note, error) {
	return LoadNote(ctx, s.db, id)
}

func (s noteStore) Save(ctx context.Context, id string, note Note) error {
	return s.db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		return SaveNote(ctx, tx, id, note)
	})
}

// LoadNote reads one note. A dal.DB satisfies dal.ReadSession.
func LoadNote(ctx context.Context, db dal.ReadSession, id string) (Note, error) {
	return Notes.GetData(ctx, db, id)
}

// SaveNote writes one note on a read-write session, not on a plain dal.DB.
func SaveNote(ctx context.Context, db dal.ReadwriteSession, id string, note Note) error {
	return Notes.SetByID(ctx, db, id, note)
}

// Missing reports a not-found read.
func Missing(err error) bool {
	return record.IsNotFound(err)
}
```

The composition root imports the adapters. `main` below opens memory so the package builds with no server. The other three constructors are the production plugs. They were compiled. They were not called.

```go
package main

import (
	"context"

	"cloud.google.com/go/firestore"
	"example.com/hexsplit/notes"
	"github.com/dal-go/dalgo/adapters/dalgo2memory"
	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/dalgo2firestore"
	"github.com/dal-go/dalgo2postgres"
	"github.com/dal-go/dalgo2sql"
	"github.com/dal-go/dalgo2sqlite"
)

func main() {
	db := openMemory()
	_ = notes.NewNoteStore(db)
}

func openMemory() dal.DB {
	return dalgo2memory.New(dalgo2memory.SingleWriterProfile())
}

func openSQLite(path string) (*dalgo2sqlite.Database, error) {
	return dalgo2sqlite.NewDatabaseWithOptions(path, dal.NewSchema(nil, nil), dalgo2sql.DbOptions{
		Recordsets: map[string]*dalgo2sql.Recordset{
			"notes": dalgo2sql.NewRecordset("notes", dalgo2sql.Table, []dal.FieldRef{dal.Field("id")}),
		},
	})
}

func openPostgres(dsn string) (*dalgo2postgres.Database, error) {
	return dalgo2postgres.NewDatabaseWithOptions(dsn, dal.NewSchema(nil, nil), dalgo2sql.DbOptions{
		Recordsets: map[string]*dalgo2sql.Recordset{
			"notes": dalgo2sql.NewRecordset("notes", dalgo2sql.Table, []dal.FieldRef{dal.Field("id")}),
		},
	})
}

func openFirestore(ctx context.Context, projectID string) (dal.DB, *firestore.Client, error) {
	client, err := firestore.NewClient(ctx, projectID)
	if err != nil {
		return nil, nil, err
	}
	return dalgo2firestore.NewDatabase(projectID, client), client, nil
}
```

On 4 December 2026, `go test` of the notes package and `go build` of this main package succeeded with `github.com/dal-go/dalgo` v0.105.0, `dalgo2sqlite` v0.6.8, `dalgo2sql` v0.32.10, `dalgo2postgres` v0.11.13, `dalgo2firestore` v0.11.6, and `github.com/dal-go/record` v0.1.6-0.20261201094123-a7001b3b931a, the record version v0.105.0 requires. Postgres was not given a server. Firestore was not given a project. SQLite was not given a file, and this page did not create a table. The [repository article](/articles/go-repository-pattern/) is the listing that creates a `users` table and round-trips it on SQLite. The Go module is [MIT-licensed](https://github.com/dal-go/dalgo/blob/main/LICENSE) and still below v1. Pin the modules this check used, or newer ones you have run yourself.

## Testing the core with the in-memory adapter

Cockburn's development order starts with a test driver and an in-memory database, then adds a user interface still on that stand-in, and only later points the same application at a real database. The Go form of the first step is a `Test` function that constructs `dalgo2memory` and passes it to `NewNoteStore`. The notes package under test does not import the adapter. The test file does, which is the composition root for the test.

```go
package notes

import (
	"context"
	"testing"

	"github.com/dal-go/dalgo/adapters/dalgo2memory"
	"github.com/dal-go/dalgo/dal"
)

func TestMemoryRoundTrip(t *testing.T) {
	ctx := context.Background()
	db := dalgo2memory.New(dalgo2memory.SingleWriterProfile())
	var _ dal.ReadSession = db
	if _, ok := any(db).(dal.WriteSession); !ok {
		t.Fatal("memory database does not implement dal.WriteSession")
	}
	store := NewNoteStore(db)
	if _, err := store.Get(ctx, "n1"); !Missing(err) {
		t.Fatalf("Get missing note: %v", err)
	}
	want := Note{Title: "Ports", Body: "Adapters"}
	if err := store.Save(ctx, "n1", want); err != nil {
		t.Fatal(err)
	}
	got, err := store.Get(ctx, "n1")
	if err != nil {
		t.Fatal(err)
	}
	if got != want {
		t.Fatalf("got %+v, want %+v", got, want)
	}
}
```

That test passed in the check above. It shows a missing id, one save, and one read, on `SingleWriterProfile`. It does not show `FirestoreProfile`, a SQL file, or a query. [Testing Go code without a database](/articles/test-go-without-database-mocks/) is the page that compares this adapter with a hand-written fake of a small port, with DALgo's generated mock, and with an integration test against a real database. A passing in-memory test shows that `NoteStore` behaves on that profile. An operation the profile cannot run, or a SQL table this test never created, is still unshown.

## Transactions across the port

`NoteStore.Save` crosses the port as an ordinary method. Inside the implementation, `RunReadwriteTransaction` starts the transaction, calls `SaveNote` with the `dal.ReadwriteTransaction`, and finishes the transaction when the callback returns. The caller does not import `database/sql` and does not hold a `*sql.Tx`. [Database transactions in Go](/articles/go-database-transactions/) is the page for what a nil error and any other error do on the adapters that page read, and for how a read-only transaction differs from a read-write one. This page did not re-run that check.

The boundary has a practical consequence. Each `Save` starts its own transaction. Two notes that must commit together need one callback, either as a single port method that writes both, or as domain code that accepts `dal.DB`, calls `RunReadwriteTransaction` once, and uses `SaveNote` on the `dal.ReadwriteSession`. The second form is why the session interfaces exist separately from `NoteStore`. Side effects that must happen once, such as sending mail, stay outside a callback an adapter may run more than once. The transactions page records where Firestore and the in-memory Firestore profile retry.

A transaction stays on the adapter that started it. Opening Postgres in one `main` and Firestore in another is a swap of adapters, which [Switching between PostgreSQL and Firestore](/articles/switch-postgres-to-firestore/) walks through, including schema, joins, and transaction differences. It is not one transaction across both. A process that keeps both databases open, and starts a separate transaction on each, is [Using multiple databases in one Go service with DALgo](/articles/multi-database-go/).

## Where a SQL library still fits

The port does not have to be DALgo. A `NoteStore` can be implemented with [`database/sql`](https://pkg.go.dev/database/sql), with [sqlx](https://github.com/jmoiron/sqlx) (the repository describes it as general purpose extensions to Go's `database/sql`), with [GORM](https://gorm.io/docs/) (the guides call it a full-featured ORM and open it through `gorm.Open` and a driver), with [ent](https://entgo.io/docs/getting-started) (an entity framework that generates a client; the getting-started page opens SQLite, PostgreSQL, or MySQL), or with [sqlc](https://docs.sqlc.dev/) (it generates Go from SQL you write). Those are the right implementations when every deployment is one SQL database. DALgo earns the place inside the port when the same `dal.DB` must be constructed from `dalgo2memory`, `dalgo2sqlite`, and `dalgo2firestore`. [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) compares those tools with DALgo's handle. [Go ORM and data-access libraries compared (2026)](/articles/go-orm-comparison-2026/) is the wider survey.

## FAQ

### What is hexagonal architecture in Go?

Hexagonal architecture in Go is Cockburn's ports-and-adapters pattern applied to a Go service. The domain calls a port, which is a Go interface. `main` passes an adapter that implements the port. For storage, the port is either a small repository such as `NoteStore` or DALgo's `dal.DB`, `dal.ReadSession`, and `dal.ReadwriteSession`. Cockburn's [2005 article](https://alistair.cockburn.us/hexagonal-architecture/) is the description this page follows.

### Should the domain import the database driver?

The domain imports the port. The driver import stays in `main`, next to the adapter constructor. A domain package that imports `pgx`, the SQLite driver, or the Firestore client is tied to that driver. Depending on `dal.DB` still imports DALgo, and it does not import those drivers. A repository interface the domain owns imports neither.

### Is dal.DB a port or an adapter?

`dal.DB` is a port: the conversation application code holds. `dalgo2postgres`, `dalgo2sqlite`, `dalgo2firestore`, and `dalgo2memory` are driven adapters behind that port. Their constructors return a `dal.DB`. A repository such as `NoteStore` is a narrower port, and the struct that holds a `dal.DB` is the adapter for that narrower port.

### How do you test a hexagonal Go service without a database?

Construct `dalgo2memory` with the profile that matches the production transaction rules, pass that `dal.DB` to the port, and call the domain. The test on this page does that with `SingleWriterProfile`. Cockburn calls the in-memory substitute a mock. The [testing article](/articles/test-go-without-database-mocks/) uses Fowler's terms and also shows a hand-written fake and a generated mock. The in-memory test does not open Postgres or Firestore.

## Sources

Public module docs, the compilable listing, and Cockburn's article, checked on 4 December 2026.

- [Alistair Cockburn, Hexagonal architecture](https://alistair.cockburn.us/hexagonal-architecture/), the original 2005 article (HaT Technical Report 2005.02, dated 2005-09-04).
- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.105.0. License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE). README at that tag: [blob/v0.105.0/README.md](https://github.com/dal-go/dalgo/blob/v0.105.0/README.md).
- [dal-go/record](https://github.com/dal-go/record) v0.1.6-0.20261201094123-a7001b3b931a, the version dalgo v0.105.0 requires. `IsNotFound` is in that module's `errors.go`.
- [dalgo2sqlite](https://github.com/dal-go/dalgo2sqlite) v0.6.8, [dalgo2sql](https://github.com/dal-go/dalgo2sql) v0.32.10, [dalgo2postgres](https://github.com/dal-go/dalgo2postgres) v0.11.13, [dalgo2firestore](https://github.com/dal-go/dalgo2firestore) v0.11.6.
- [Martin Fowler, Repository](https://martinfowler.com/eaaCatalog/repository.html) and [Test Double](https://martinfowler.com/bliki/TestDouble.html).
- [`database/sql`](https://pkg.go.dev/database/sql), [sqlx](https://github.com/jmoiron/sqlx), [GORM](https://gorm.io/docs/), [ent](https://entgo.io/docs/getting-started), [sqlc](https://docs.sqlc.dev/).
