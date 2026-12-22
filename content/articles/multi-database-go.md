---
title: "Using multiple databases in one Go service with DALgo"
slug: multi-database-go
date: 2026-12-09
updated: 2026-12-22
description: "How a Go service uses multiple databases with DALgo: one dal.DB per adapter, repositories routed to each, and a transaction that stays on a single database."
summary: One Go service can open several databases at once. Each adapter gives you a dal.DB (Redis via Client.DB()), a repository is routed to the handle it needs, and a transaction stays on that one database.
order: 1
schema: techarticle
---

A [database abstraction layer](/articles/go-database-abstraction-layer/) is a library that sits between application code and a database, so the program can store and load records without calling one vendor's client. DAL is short for database abstraction layer. [DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) database abstraction layer for [Go](https://go.dev/) and TypeScript; the Go module production services import is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo). An adapter is the package that implements that interface for one store; the inventory of adapters is [/adapters/](/adapters/). A transaction is a group of reads and writes that one database applies together or not at all, which [Database transactions in Go](/articles/go-database-transactions/) describes for DALgo and for [`database/sql`](https://pkg.go.dev/database/sql). [SQL](https://en.wikipedia.org/wiki/SQL), short for Structured Query Language, is the query language of a relational database. An [ORM](https://en.wikipedia.org/wiki/Object%E2%80%93relational_mapping), short for object-relational mapper, is a library that turns language objects into rows of a relational database and back. [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), short for create, read, update, and delete, names the four record operations.

This page is for a Go service that keeps several databases open at once: PostgreSQL for relational rows, Firestore or another store beside it, SQLite or the in-memory adapter for a local run or a test. [Switching between PostgreSQL and Firestore in Go without rewriting business code](/articles/switch-postgres-to-firestore/) is the other shape, where one repository moves from one store to the other. [Hexagonal architecture in Go: storage as a port](/articles/hexagonal-architecture-go-storage/) is how a repository stays a port while `main` plugs the adapters in. [Testing Go code without a database](/articles/test-go-without-database-mocks/) compares the in-memory adapter with a hand-written fake, a generated mock, and a real database. The shortest program is the [quick start](/quickstart/). Short product answers are the [FAQ](/faq/). The wider set of notes is the [articles index](/articles/).

## When several databases make sense

A service picks up a second database when the data has two homes. Orders, invoices, and the constraints between them belong in a relational database such as PostgreSQL. A session, a presence flag, or a document that the team already keeps in Cloud Firestore belongs in that store. A lookup the service only reads may already live in MongoDB or Redis. Local development and tests add a practical pair: the same service struct opened on SQLite, or on the in-memory adapter, while production opens PostgreSQL.

Those are several databases in one process. Each one has its own connection lifetime, its own schema, and its own transaction. The Go overview of the single handle is [/go/](/go/), and the handle's types are [/interfaces/](/interfaces/). [When to use DALgo, and when not to](/articles/when-to-use-dalgo/) is the limit list for the layer itself: a service whose product is one engine's own query language can stay on that engine's driver.

## Two handles in plain Go

Go's standard library answers "multiple databases" with multiple handles. [`sql.Open`](https://pkg.go.dev/database/sql#Open) opens a database specified by its driver name and a driver-specific data source name, usually a database name plus connection information. The [`DB`](https://pkg.go.dev/database/sql#DB) it returns is a handle representing a pool of zero or more underlying connections, safe for concurrent use by multiple goroutines. The same documentation says the returned `DB` maintains its own pool of idle connections, and that `Open` should be called just once. That "once" is once per pool: the handle opens and closes connections as the program works. A second database is a second data source, so it is a second `Open` and a second `*sql.DB`, with its own pool. The [opening a database handle](https://go.dev/doc/database/open-handle) page describes that handle. The standard library ships no drivers; `Open`'s documentation points at the third-party list.

A transaction is also per handle. [`BeginTx`](https://pkg.go.dev/database/sql#DB.BeginTx) is a method on `*sql.DB`: `func (db *DB) BeginTx(ctx context.Context, opts *TxOptions) (*Tx, error)`. It starts a transaction, and the context is used until that transaction is committed or rolled back. The [Executing transactions](https://go.dev/doc/database/execute-transactions) page is the workflow: begin, do the work on the `*sql.Tx`, then `Commit` or `Rollback`. Calling `BeginTx` on the orders handle starts the orders transaction. Calling it on the sessions handle starts a different one.

```go
orders, err := sql.Open(driverName, ordersDSN)
if err != nil {
	return err
}
sessions, err := sql.Open(driverName, sessionsDSN)
if err != nil {
	return err
}
orderTx, err := orders.BeginTx(ctx, nil)
if err != nil {
	return err
}
defer orderTx.Rollback()
```

`driverName` is the name the imported driver registers. This snippet follows those signatures and was not executed: the check for this page did not import a `database/sql` driver. A document store adds that product's own client beside the `*sql.DB`. The Firestore package overview says to create a client with a project ID, and [`firestore.NewClient`](https://pkg.go.dev/cloud.google.com/go/firestore#NewClient) "creates a new Firestore client that uses the given project." The service then holds a `*sql.DB` and a `*firestore.Client`. They are different types, so each function names the one it uses.

That is a sound shape. The cost is that every repository learns the type of its store. An orders function that takes `*sql.DB` cannot be called with the Firestore client, and a test that wants an in-memory stand-in writes a second implementation. DALgo keeps the two handles and gives them one type.

## One interface, one handle per database

[`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB) is the caller-facing handle. An adapter implements [`dal.Backend`](https://pkg.go.dev/github.com/dal-go/dalgo/dal), and its constructor passes that backend to `dal.NewDB`, which returns a `dal.DB`. The core README says most applications should accept `dal.DB`, `dal.ReadSession`, or `dal.ReadwriteSession` rather than a concrete adapter type. Reads are on `dal.DB` because it includes `dal.ReadSession`. Writes are on `dal.WriteSession`, which a plain `dal.DB` is not, so a typed write is reached from the transaction callback. Two databases are two values of that same interface. A repository stores the one it was given.

The adapters below are separate constructors. [`dalgo2sqlite`](https://github.com/dal-go/dalgo2sqlite) and [`dalgo2postgres`](https://github.com/dal-go/dalgo2postgres) are their own modules, documented on [the SQLite adapter page](/adapters/dalgo2sqlite/) and [the PostgreSQL adapter page](/adapters/dalgo2postgres/). [`dalgo2memory`](https://github.com/dal-go/dalgo/tree/v0.105.2/adapters/dalgo2memory) lives in the core module. [`dalgo2firestore`](https://github.com/dal-go/dalgo2firestore) is a separate module; [Firestore in Go: CRUD and transactions with DALgo](/articles/go-firestore-tutorial/) is the walkthrough. The Go module is [MIT-licensed](https://github.com/dal-go/dalgo/blob/main/LICENSE).

```go
package store

import (
	"context"

	"cloud.google.com/go/firestore"
	"github.com/dal-go/dalgo/adapters/dalgo2memory"
	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/dalgo/dbschema"
	"github.com/dal-go/dalgo/ddl"
	"github.com/dal-go/dalgo2firestore"
	"github.com/dal-go/dalgo2postgres"
	"github.com/dal-go/dalgo2sql"
	"github.com/dal-go/dalgo2sqlite"
	"github.com/dal-go/record"
)

// Order is the relational record. SQL adapters write the exported field
// names as column names. The id is the record key, not a field of Order.
type Order struct {
	SKU string
	Qty int
}

func (Order) CollectionName() string { return "orders" }

// Orders is a session-less handle. Reads take a dal.ReadSession.
// Writes take a dal.WriteSession, which a plain dal.DB is not.
var Orders = dal.CollectionOf[string, Order]()

// Session is the record in the second database.
type Session struct {
	UserID string
}

func (Session) CollectionName() string { return "sessions" }

var Sessions = dal.CollectionOf[string, Session]()

// OrderRepo is the port for the orders database.
type OrderRepo struct {
	db dal.DB
}

// NewOrderRepo binds the orders port to one dal.DB.
func NewOrderRepo(db dal.DB) OrderRepo { return OrderRepo{db: db} }

// Save writes one order inside a transaction on this repository's database.
func (r OrderRepo) Save(ctx context.Context, id string, order Order) error {
	return r.db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		return Orders.SetByID(ctx, tx, id, order)
	})
}

// Get reads one order. A dal.DB satisfies dal.ReadSession.
func (r OrderRepo) Get(ctx context.Context, id string) (Order, error) {
	return Orders.GetData(ctx, r.db, id)
}

// SessionRepo is the port for the sessions database.
type SessionRepo struct {
	db dal.DB
}

// NewSessionRepo binds the sessions port to one dal.DB.
func NewSessionRepo(db dal.DB) SessionRepo { return SessionRepo{db: db} }

// Save writes one session inside a transaction on this repository's database.
func (r SessionRepo) Save(ctx context.Context, id string, session Session) error {
	return r.db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		return Sessions.SetByID(ctx, tx, id, session)
	})
}

// Get reads one session.
func (r SessionRepo) Get(ctx context.Context, id string) (Session, error) {
	return Sessions.GetData(ctx, r.db, id)
}

// Service holds one repository per database.
type Service struct {
	Orders   OrderRepo
	Sessions SessionRepo
}

// NewService routes each repository to its own database.
func NewService(orders, sessions dal.DB) Service {
	return Service{
		Orders:   NewOrderRepo(orders),
		Sessions: NewSessionRepo(sessions),
	}
}

// Missing reports a not-found read. The sentinel lives in github.com/dal-go/record.
func Missing(err error) bool {
	return record.IsNotFound(err)
}

// OpenOrdersSQLite opens the orders database as a SQLite file.
// The caller closes the returned database.
func OpenOrdersSQLite(path string) (*dalgo2sqlite.Database, error) {
	return dalgo2sqlite.NewDatabaseWithOptions(path, dal.NewSchema(nil, nil), dalgo2sql.DbOptions{
		StructuredQueryDialect: "sqlite",
		Recordsets: map[string]*dalgo2sql.Recordset{
			"orders": dalgo2sql.NewRecordset("orders", dalgo2sql.Table, []dal.FieldRef{dal.Field("id")}),
		},
	})
}

// EnsureOrdersTable creates the SQL table the orders repository writes.
func EnsureOrdersTable(ctx context.Context, db dal.DB) error {
	return ddl.CreateCollection(ctx, db, dbschema.CollectionDef{
		Name: "orders",
		Fields: []dbschema.FieldDef{
			{Name: "id", Type: dbschema.String},
			{Name: "SKU", Type: dbschema.String},
			{Name: "Qty", Type: dbschema.Int},
		},
		PrimaryKey: []dal.FieldName{"id"},
	})
}

// OpenOrdersPostgres opens PostgreSQL. The constructor pings the server,
// forces the postgres structured-query dialect, and the caller closes the database.
func OpenOrdersPostgres(dsn string) (*dalgo2postgres.Database, error) {
	return dalgo2postgres.NewDatabaseWithOptions(dsn, dal.NewSchema(nil, nil), dalgo2sql.DbOptions{
		Recordsets: map[string]*dalgo2sql.Recordset{
			"orders": dalgo2sql.NewRecordset("orders", dalgo2sql.Table, []dal.FieldRef{dal.Field("id")}),
		},
	})
}

// OpenSessionsMemory opens the in-memory adapter with Firestore's transaction profile.
func OpenSessionsMemory() dal.DB {
	return dalgo2memory.New(dalgo2memory.FirestoreProfile())
}

// OpenSessionsFirestore wraps a Firestore client. An empty id or a nil client panics.
// The caller closes the client. dal.DB has no Close method.
func OpenSessionsFirestore(ctx context.Context, projectID string) (dal.DB, *firestore.Client, error) {
	client, err := firestore.NewClient(ctx, projectID)
	if err != nil {
		return nil, nil, err
	}
	return dalgo2firestore.NewDatabase(projectID, client), client, nil
}
```

`NewService` is the routing step. `main`, or the test, opens two databases and passes each `dal.DB` to the repository that owns it. `OrderRepo` and `SessionRepo` import `dal` and `record`. They do not import a driver. That split is the storage port in [hexagonal architecture](/articles/hexagonal-architecture-go-storage/).

`OpenOrdersSQLite` and `OpenOrdersPostgres` both return a concrete `*Database` that implements `dal.DB`, and both tell [`dalgo2sql`](https://github.com/dal-go/dalgo2sql) that the key column of `orders` is `id`. The SQLite constructor on v0.6.10 leaves `StructuredQueryDialect` as the caller set it; `"sqlite"` selects the dialect whose structured reads bind values. The Postgres constructor on v0.11.15 replaces that field with `"postgres"` whatever the caller passed, and it pings the server before returning. `EnsureOrdersTable` calls [`ddl.CreateCollection`](https://pkg.go.dev/github.com/dal-go/dalgo/ddl), which asks the handle for `ddl.SchemaModifier`. The SQLite driver implements that method. The in-memory session store does not need the table: the test never called `EnsureOrdersTable` on it.

`OpenSessionsMemory` calls `dalgo2memory.New` with `FirestoreProfile`. The profile comment says a nil profile panics, and that `New` is the constructor that names the backend the stand-in copies. `FirestoreProfile` selects Firestore's transaction bundle, including a rejection of a read that follows a write inside the transaction. `SingleWriterProfile` is the other published profile, for a store that serializes writers, which is the shape SQLite has. The sessions stand-in on this page uses `FirestoreProfile` because the production opener next to it is Firestore. `OpenSessionsFirestore` calls `firestore.NewClient` and `dalgo2firestore.NewDatabase`. An empty id or a nil client panics. The caller closes the Firestore client.

`*dalgo2sqlite.Database`, `*dalgo2postgres.Database`, and the value from `dalgo2memory.New` all satisfy `dal.DB`. The test assigns each of those to a `dal.DB` variable, which is what the compiler checked. `OpenOrdersPostgres` and `OpenSessionsFirestore` were part of that package. Postgres was not given a server, and Firestore was not given a project, so those two functions were compiled and not called.

## A transaction belongs to one database

`RunReadwriteTransaction` is a method on one `dal.DB`. In [`dal/transaction.go`](https://github.com/dal-go/dalgo/blob/v0.105.2/dal/transaction.go) at v0.105.2 it sits on `ReadwriteTransactionCoordinator`, which `dal.DB` includes through `TransactionCoordinator`. The callback receives one `dal.ReadwriteTransaction`. That value can read and write the database that started it. The other database is a different value, and calling `RunReadwriteTransaction` on it starts a second transaction.

The test below opens a temporary SQLite file and the in-memory adapter, writes an order and a session, then starts a SQLite transaction that also writes a session on the other handle and returns an error. The order inserted inside the SQLite transaction was gone afterwards. The session written on the in-memory database was still there. `errors.Is` found the error the callback returned. The original order, saved before that transaction, was still there too.

```go
package store

import (
	"context"
	"errors"
	"path/filepath"
	"testing"

	"github.com/dal-go/dalgo/dal"
)

func TestTwoDatabasesCommitSeparately(t *testing.T) {
	ctx := context.Background()
	ordersDB, err := OpenOrdersSQLite(filepath.Join(t.TempDir(), "orders.db"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = ordersDB.Close() })
	if err := EnsureOrdersTable(ctx, ordersDB); err != nil {
		t.Fatal(err)
	}
	sessionsDB := OpenSessionsMemory()
	svc := NewService(ordersDB, sessionsDB)

	if _, err := svc.Orders.Get(ctx, "o1"); !Missing(err) {
		t.Fatalf("missing order: %v", err)
	}
	want := Order{SKU: "sku-1", Qty: 2}
	if err := svc.Orders.Save(ctx, "o1", want); err != nil {
		t.Fatal(err)
	}
	got, err := svc.Orders.Get(ctx, "o1")
	if err != nil {
		t.Fatal(err)
	}
	if got != want {
		t.Fatalf("order %+v, want %+v", got, want)
	}
	wantSession := Session{UserID: "u1"}
	if err := svc.Sessions.Save(ctx, "s1", wantSession); err != nil {
		t.Fatal(err)
	}
	gotSession, err := svc.Sessions.Get(ctx, "s1")
	if err != nil {
		t.Fatal(err)
	}
	if gotSession != wantSession {
		t.Fatalf("session %+v, want %+v", gotSession, wantSession)
	}

	reject := errors.New("reject the order")
	err = ordersDB.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		if err := Orders.SetByID(ctx, tx, "o2", Order{SKU: "sku-2", Qty: 1}); err != nil {
			return err
		}
		if err := sessionsDB.RunReadwriteTransaction(ctx, func(ctx context.Context, stx dal.ReadwriteTransaction) error {
			return Sessions.SetByID(ctx, stx, "s2", Session{UserID: "u2"})
		}); err != nil {
			return err
		}
		return reject
	})
	if !errors.Is(err, reject) {
		t.Fatalf("outer transaction: %v", err)
	}
	if _, err := svc.Orders.Get(ctx, "o2"); !Missing(err) {
		t.Fatalf("rolled-back order still visible: %v", err)
	}
	got, err = svc.Orders.Get(ctx, "o1")
	if err != nil || got != want {
		t.Fatalf("original order after rollback: %+v %v", got, err)
	}
	gotSession, err = svc.Sessions.Get(ctx, "s2")
	if err != nil || gotSession != (Session{UserID: "u2"}) {
		t.Fatalf("session written on the other database: %+v %v", gotSession, err)
	}
}
```

On 9 December 2026, `go test` of this package passed with `github.com/dal-go/dalgo` v0.105.2, `dalgo2sqlite` v0.6.10, `dalgo2sql` v0.32.12, `dalgo2postgres` v0.11.15, `dalgo2firestore` v0.11.8, `cloud.google.com/go/firestore` v1.29.2, and `github.com/dal-go/record` v0.1.6-0.20261201094123-a7001b3b931a, the record version v0.105.2 requires. The Go toolchain was 1.27.0, which that module selects. SQLite was a file in the test's temporary directory. The in-memory adapter was `FirestoreProfile`. Postgres and Firestore were compiled in the same package and not opened.

`dal.TxWithCrossGroup` does not change that result. The comment on `TransactionOptions.IsCrossGroup` in the same file says a cross-group transaction "makes sense for Google App Engine", and `TxWithCrossGroup` sets that flag on the options of one transaction. The function takes no second `dal.DB`.

A failed second write is the application's problem to finish. If `SessionRepo.Save` returns an error after `OrderRepo.Save` has committed, the order stays. The inverse is what the test showed: rolling back the order leaves a session that already committed. DALgo's transaction types do not record a compensating delete, and this page did not add one.

When the second participant is a message broker rather than a second database, one published approach is the [transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html) described by Chris Richardson. The problem he states is how to update the database and send a message atomically, without a two-phase commit that spans the database and the broker. The solution he describes is to store the message in the database as part of the transaction that updates the business entities, then have a separate process send the stored messages to the broker. He also writes that the relay might publish a message more than once, so a consumer has to be prepared for that, for example by tracking message ids it has already processed. That outbox row lives in the same database as the business write. DALgo has no outbox type and no relay. An application that wants the pattern inserts its own outbox record inside the same `RunReadwriteTransaction` as the order, on the orders handle. The sessions database is still a separate transaction.

The [transactions page](/articles/go-database-transactions/) records which adapters may run a callback more than once. A write to the other database placed inside such a callback runs again when the callback runs again. Mail, and any other side effect that must happen once, stays outside the callback, which is the same boundary that page and the [hexagonal article](/articles/hexagonal-architecture-go-storage/) already draw for a single database.

## Read-only adapters

Three of the adapters a service might hold beside PostgreSQL do not accept the write this example uses.

[MongoDB in Go with DALgo](/adapters/dalgo2mongodb/) is [`dalgo2mongodb`](https://github.com/dal-go/dalgo2mongodb) v0.1.0. `NewDB` takes a context and a URI and returns `(dal.DB, error)`. The package comment calls it bounded, read-only MongoDB structured queries, and the constructor comment says write operations are not exposed. `RunReadwriteTransaction` returns `fmt.Errorf("%w: mongodb adapter is read-only", dal.ErrNotSupported)`. `RunReadonlyTransaction` calls the callback with a read transaction; the body does not start a MongoDB session. The concrete handle has `Close`, which disconnects the client. The declared return type is `dal.DB`, and `dal.DB` has no `Close` method.

[Redis in Go with DALgo](/adapters/dalgo2redis/) is [`dalgo2redis`](https://github.com/dal-go/dalgo2redis) v0.1.1. `Open` takes a context and a URL and returns `(*Client, error)`. `Client.DB` returns the `dal.DB`. The comment on `DB` says structured queries and all writes are unsupported. `RunReadwriteTransaction` and `RunReadonlyTransaction` both return `dal.ErrNotSupported`. Reads go through `Get`, `Exists`, `GetMulti`, and the client's allowlist of native read commands, which the adapter page lists. The caller closes the `*Client`.

[Cloudflare D1 from Go with DALgo](/articles/cloudflare-d1-go/) is a third read-only handle. [`dalgo2d1`](https://github.com/dal-go/dalgo2d1) returns `*dalgo2d1.Database` from `New`. That type implements `dal.ReadSession`. A compile check on 10 December 2026 showed it does not implement `dal.DB` (the missing method the compiler named was `Adapter`). The [dalgo2d1 adapter page](/adapters/dalgo2d1/) is the module reference. This page's build did not import that module.

```go
mongoDB, err := dalgo2mongodb.NewDB(ctx, mongoURI)
if err != nil {
	return err
}
redisClient, err := dalgo2redis.Open(ctx, redisURL)
if err != nil {
	return err
}
redisDB := redisClient.DB()
_ = mongoDB
_ = redisDB
```

On 9 December 2026 a package containing those two calls was `go build` against `dalgo` v0.105.2, `dalgo2mongodb` v0.1.0, and `dalgo2redis` v0.1.1. The build succeeded. Neither constructor was called, so this check did not connect to MongoDB or Redis, and it did not execute a refused write. The MongoDB module's own `go.mod` requires `dalgo` v0.95.3, and the Redis module's requires v0.102.6. The build used v0.105.2 because the test module asked for it, and these two packages still type-checked. Pin the versions you have run.

| Adapter | Opener | What this page checked |
| --- | --- | --- |
| [SQLite](/adapters/dalgo2sqlite/) | `dalgo2sqlite.NewDatabaseWithOptions` | A temp file, `EnsureOrdersTable`, and an order round trip |
| [PostgreSQL](/adapters/dalgo2postgres/) | `dalgo2postgres.NewDatabaseWithOptions` | Compiled. Not connected. The constructor pings |
| Firestore | `dalgo2firestore.NewDatabase` | Compiled. Not connected. See the [Firestore article](/articles/go-firestore-tutorial/) |
| In-memory | `dalgo2memory.New` | `FirestoreProfile`, and a session round trip |
| [MongoDB in Go](/adapters/dalgo2mongodb/) | `dalgo2mongodb.NewDB` | Constructors type-checked. Source refuses read-write transactions |
| [Redis](/adapters/dalgo2redis/) | `dalgo2redis.Open`, then `Client.DB` | Constructors type-checked. Source refuses both transaction methods |
| [Cloudflare D1](/adapters/dalgo2d1/) | `dalgo2d1.New` | Read-only `dal.ReadSession`. Checked in the [D1 article](/articles/cloudflare-d1-go/). This page did not import the module. |

## Testing with the in-memory adapter

The test above is the local form of the service. It imports `dalgo2sqlite` and `dalgo2memory`. The repositories do not. `OrderRepo` ran on the SQLite file, and `SessionRepo` ran on `dalgo2memory`. Both constructors take `dal.DB`, and the test called `NewService` with those two handles. The orders path creates a table and writes a typed struct through `dalgo2sql`, which is why the test kept SQLite for orders. [Testing Go code without a database](/articles/test-go-without-database-mocks/) is the comparison of this adapter with a fake, a generated mock, and an integration test. The [quick start](/quickstart/) opens the in-memory adapter on its own.

`FirestoreProfile` is the profile to pass when the production sessions database is Firestore, because the stand-in then copies that backend's transaction rules. A sessions store that serializes writers is the case for `SingleWriterProfile`. The profile is an argument so the call site names which rules the test is exercising.

## FAQ

### Can one Go service use multiple databases?

Yes. Open one adapter per database, keep the `dal.DB` each adapter gives you (Redis via `Client.DB()`), and pass that handle to the repository that owns the data. The service on this page has `OrderRepo` and `SessionRepo`. The test opened SQLite for orders and `dalgo2memory` for sessions, and both round trips succeeded. In plain Go the same split is two `sql.Open` calls, or a `*sql.DB` beside a client such as `firestore.NewClient`.

### Does a DALgo transaction cover two databases?

No. `RunReadwriteTransaction` is a method on one `dal.DB`, and the callback receives that database's `dal.ReadwriteTransaction`. The test wrote a session on the second handle from inside a SQLite transaction, then returned an error. The SQLite order from that transaction was gone, and the session was still readable. `dal.TxWithCrossGroup` sets a cross-group flag that the source comment associates with Google App Engine. It does not take a second database.

### Do the MongoDB and Redis adapters write?

The MongoDB adapter's `RunReadwriteTransaction` returns an error wrapping `dal.ErrNotSupported` with the text that the adapter is read-only, and its constructor comment says write operations are not exposed. The Redis adapter's `RunReadwriteTransaction` and `RunReadonlyTransaction` both return `dal.ErrNotSupported`. Its `DB` comment says writes are unsupported. Reads that those adapters implement are a separate path, documented on the [MongoDB in Go](/adapters/dalgo2mongodb/) and [Redis](/adapters/dalgo2redis/) pages. This page type-checked the constructors and did not connect to either server.

### Does the Cloudflare D1 Go adapter write?

[`dalgo2d1.New`](https://github.com/dal-go/dalgo2d1) returns a `*Database` that implements `dal.ReadSession`. It does not implement `dal.DB`, so it is not a handle you can pass to `RunReadwriteTransaction`. [Cloudflare D1 from Go with DALgo](/articles/cloudflare-d1-go/) is the walkthrough. This page did not compile that module.

### How do you test a Go service that has two databases?

Construct the two handles in the test and pass them to `NewService`, the same constructor `main` uses. This page's test used a temporary SQLite file and `dalgo2memory.New` with `FirestoreProfile`. The repositories under test import `dal`, not the adapters. The [testing article](/articles/test-go-without-database-mocks/) covers a fake, a generated mock, and a real database for a single port. An in-memory session does not show a Firestore project, and a SQLite file does not show a Postgres server.

## Sources

Public module source and the compilable listing, checked on 9 December 2026. `go test` of the store package passed that day at the versions named above. The `database/sql` snippet was not executed. Postgres, Firestore, MongoDB, and Redis were not connected.

- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.105.2, including [`dal.DB`](https://github.com/dal-go/dalgo/blob/v0.105.2/dal/db_database.go), [`dal/transaction.go`](https://github.com/dal-go/dalgo/blob/v0.105.2/dal/transaction.go), and [`dalgo2memory.New`](https://github.com/dal-go/dalgo/blob/v0.105.2/adapters/dalgo2memory/database.go). License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [dal-go/record](https://github.com/dal-go/record) v0.1.6-0.20261201094123-a7001b3b931a (`record.IsNotFound`).
- [dalgo2sqlite](https://github.com/dal-go/dalgo2sqlite) v0.6.10, [dalgo2sql](https://github.com/dal-go/dalgo2sql) v0.32.12, [dalgo2postgres](https://github.com/dal-go/dalgo2postgres) v0.11.15, [dalgo2firestore](https://github.com/dal-go/dalgo2firestore) v0.11.8.
- [dalgo2mongodb](https://github.com/dal-go/dalgo2mongodb) v0.1.0 (`NewDB`, `RunReadwriteTransaction`) and [dalgo2redis](https://github.com/dal-go/dalgo2redis) v0.1.1 (`Open`, `Client.DB`). Constructors type-checked against dalgo v0.105.2. Not connected.
- [`database/sql`](https://pkg.go.dev/database/sql): [`Open`](https://pkg.go.dev/database/sql#Open), [`DB`](https://pkg.go.dev/database/sql#DB), [`BeginTx`](https://pkg.go.dev/database/sql#DB.BeginTx). [Opening a database handle](https://go.dev/doc/database/open-handle) and [Executing transactions](https://go.dev/doc/database/execute-transactions).
- [`firestore.NewClient`](https://pkg.go.dev/cloud.google.com/go/firestore#NewClient), "creates a new Firestore client that uses the given project."
- [Chris Richardson, Pattern: Transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html).
- [Wikipedia: SQL](https://en.wikipedia.org/wiki/SQL), [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), [object-relational mapping](https://en.wikipedia.org/wiki/Object%E2%80%93relational_mapping).
