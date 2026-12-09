---
title: "Database transactions in Go: the closure pattern, read-only vs read-write"
slug: go-database-transactions
date: 2026-12-02
description: "Golang database transactions: the Go transaction closure, a read-only transaction in Go, and how a Go database client commits or rolls back."
summary: DALgo runs a transaction as a closure on dal.DB. On the adapters this page reads, a nil error commits and any other error rolls back. Read-only and read-write are separate calls, and the same function runs on the in-memory adapter.
order: 1
schema: techarticle
---

A database transaction is a group of reads and writes that the database applies together or not at all. A commit is the step that makes a transaction's writes durable and visible to later work. A rollback is the step that discards those writes so the database is left as it was. A [database abstraction layer](/articles/go-database-abstraction-layer/) (DAL) is a library that sits between application code and a database, so the program can store and load records without calling one vendor's client. [ACID](https://en.wikipedia.org/wiki/ACID) is short for atomicity, consistency, isolation, and durability, the four properties associated with a database transaction. [SQL](https://en.wikipedia.org/wiki/SQL), short for Structured Query Language, is the query language of a relational database. [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), short for create, read, update, and delete, names the four record operations. [DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) DAL for [Go](https://go.dev/) and TypeScript; the Go module is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo).

This page is about golang database transactions: the Go transaction pattern of begin, do the work, then commit or roll back; the Go transaction closure that does the commit or rollback for you; and a read-only transaction in Go versus a read-write one. A golang database program often starts from [`database/sql`](https://pkg.go.dev/database/sql), the standard-library package a Go database client driver plugs into. [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) defines the layer this library is. [Repository pattern in Go with a swappable storage backend](/articles/go-repository-pattern/) puts `Get` and `Save` in front of [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB). [Hexagonal architecture in Go: storage as a port](/articles/hexagonal-architecture-go-storage/) is where that closure sits: the domain calls the port, and the adapter starts the transaction. [DALgo vs GORM: a gorm alternative](/articles/dalgo-vs-gorm/) is the comparison with [GORM](https://gorm.io/docs/), whose transaction guide uses the same kind of callback. [DALgo vs sqlc vs ent vs bun: choosing a Go data layer](/articles/dalgo-vs-sqlc/) compares the transaction shapes of sqlc, ent, and bun. [Testing Go code without a database: in-memory adapter vs a golang mock database](/articles/test-go-without-database-mocks/) runs one transaction function on the in-memory adapter and on a generated mock. [Firestore in Go: CRUD and transactions with DALgo](/articles/go-firestore-tutorial/) is the Firestore walkthrough, and [Switching between PostgreSQL and Firestore in Go](/articles/switch-postgres-to-firestore/) is the same records on both stores. The handle is [/interfaces/](/interfaces/), the Go overview is [/go/](/go/), and the support matrix is [/adapters/](/adapters/). Opening PostgreSQL through DALgo is [PostgreSQL in Go with DALgo: the dalgo2postgres adapter](/adapters/dalgo2postgres/). Nothing below is a benchmark.

## What ACID names

[Wikipedia's ACID article](https://en.wikipedia.org/wiki/ACID) defines the four properties. Each one, in one sentence, following that article:

- Atomicity means the transaction is one unit: it succeeds completely, or it fails completely and the database is left unchanged.
- Consistency means a transaction takes the database from one valid state to another, so the data it writes still satisfies the database's rules, including constraints.
- Isolation means concurrent transactions leave the database in the state it would have reached if they had run one after another.
- Durability means that once a transaction has committed, it stays committed even if the system crashes, which usually means the effects were recorded in non-volatile storage.

The isolation sentence is the strong form. A database's isolation level decides how much of it you actually get. PostgreSQL's [SET TRANSACTION](https://www.postgresql.org/docs/current/sql-set-transaction.html) page says `READ COMMITTED` is ordinarily the default, and that `SERIALIZABLE` is the level at which a pattern of reads and writes that could not have happened one transaction at a time ends with a `serialization_failure` rollback. The [PostgreSQL transaction tutorial](https://www.postgresql.org/docs/current/tutorial-transactions.html) states the practical half of atomicity and durability: a transaction bundles several steps into one all-or-nothing operation, and the updates are logged in permanent storage before the transaction is reported complete.

## Begin, commit, and rollback with database/sql

Go's [`database/sql`](https://pkg.go.dev/database/sql) package represents an in-progress transaction as a [`*sql.Tx`](https://pkg.go.dev/database/sql#Tx). The [go.dev transactions page](https://go.dev/doc/database/execute-transactions) says you obtain it from `DB.Begin` or `DB.BeginTx`, do the work with the `Tx` methods, then end it with `Commit` or `Rollback`. [`Begin`](https://pkg.go.dev/database/sql#DB.Begin) starts a transaction at the driver's default isolation level and uses `context.Background`. [`BeginTx`](https://pkg.go.dev/database/sql#DB.BeginTx) takes a context and an optional [`*sql.TxOptions`](https://pkg.go.dev/database/sql#TxOptions). The same page says the context is used until the transaction is committed or rolled back, that canceling the context rolls the transaction back, and that `Commit` returns an error if that context was canceled. A nil `TxOptions` means the defaults. A non-default isolation level the driver does not support returns an error.

`Tx` must end with [`Commit`](https://pkg.go.dev/database/sql#Tx.Commit) or [`Rollback`](https://pkg.go.dev/database/sql#Tx.Rollback). After either call, further operations on that transaction fail with [`ErrTxDone`](https://pkg.go.dev/database/sql#ErrTxDone). The go.dev page says a successful `Commit` applies the updates as one atomic change, and that a failed `Commit` means the results of `Query` and `Exec` on that `Tx` should be discarded. `Rollback` aborts the transaction. The same page says that even if `Rollback` fails, the transaction is no longer valid and has not been committed.

The usual Go shape defers the rollback. The [`Tx.Prepare` example](https://pkg.go.dev/database/sql#example-Tx.Prepare) on pkg.go.dev is `defer tx.Rollback()`, with the comment that the rollback is ignored if the transaction has already been committed. The [go.dev example](https://go.dev/doc/database/execute-transactions) describes the same idea: commit before the function returns, and the deferred rollback becomes a no-op; if the function returns on an error first, the deferred rollback runs. A deferred call also runs when the surrounding function panics, before the panic continues, which is the [Go language rule for `defer`](https://go.dev/ref/spec#Defer_statements). So the deferred `Rollback` also runs if the function panics before `Commit`. The snippet below is that pattern. This page did not execute it.

```go
func RenameWithSQL(ctx context.Context, db *sql.DB, id, name string) error {
	tx, err := db.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	if _, err = tx.ExecContext(ctx, "UPDATE users SET name = ? WHERE id = ?", name, id); err != nil {
		return err
	}
	return tx.Commit()
}
```

Two limits from the go.dev page belong next to that snippet. Do not send the SQL statements `BEGIN` and `COMMIT` yourself; use the methods above, because the SQL statements can leave the database in an unpredictable state in a concurrent program. And do not call the non-transaction methods on `*sql.DB` while the transaction is open: those calls run outside it.

`TxOptions` has two fields, both present since Go 1.8: `Isolation` and `ReadOnly`. `Isolation` zero means the driver or database default. The named levels are `LevelDefault`, `LevelReadUncommitted`, `LevelReadCommitted`, `LevelWriteCommitted`, `LevelRepeatableRead`, `LevelSnapshot`, `LevelSerializable`, and `LevelLinearizable`. The [package docs](https://pkg.go.dev/database/sql#IsolationLevel) point at [Wikipedia's isolation-level section](https://en.wikipedia.org/wiki/Isolation_%28database_systems%29#Isolation_levels) and say a driver that does not support a level may return an error. `ReadOnly` is how a caller asks for a read-only transaction. In [`ctxDriverBegin`](https://go.dev/src/database/sql/ctxutil.go), a driver that implements `driver.ConnBeginTx` receives that flag. A driver that does not, when `ReadOnly` is true, gets the error `sql: driver does not support read-only transactions`.

## The closure, or "run in transaction"

The closure pattern is a function you pass in. The helper commits when the function returns a nil error, and rolls back when it returns any other error or panics. `database/sql` does not provide that helper. Several libraries do, and a few lines of application code are the same idea.

[pgx](https://github.com/jackc/pgx) documents [`BeginFunc`](https://pkg.go.dev/github.com/jackc/pgx/v5#BeginFunc): it begins a transaction, and if the function returns no error it commits, and if the function returns an error it rolls back. The implementation in [`beginFuncExec`](https://github.com/jackc/pgx/blob/master/tx.go) also defers `Rollback`. A panic therefore rolls the transaction back before the panic continues, and `Commit` is not called. The documented comment states the nil-versus-error contract. The panic path is what that `defer` does.

[GORM's transaction guide](https://gorm.io/docs/transactions.html) shows `db.Transaction(func(tx *gorm.DB) error { ... })`. The sample comments say that returning any error rolls back, and returning nil commits the whole transaction. The function comment on [`DB.Transaction`](https://github.com/go-gorm/gorm/blob/master/finisher_api.go) says the same. The `defer` in that function rolls back when the callback panics, when the callback returns an error, or when `Commit` returns an error. The guide's manual example is the other shape: `Begin`, then a `defer` that recovers a panic and calls `Rollback`, then an explicit `Commit`.

DALgo's SQL adapter is the same contract on `*sql.Tx`. At [dalgo2sql v0.32.9](https://github.com/dal-go/dalgo2sql/blob/v0.32.9/database.go), `finishTransaction` commits when the worker returns no error and rolls back when it returns one. If the rollback itself fails, the error is [`dal.NewRollbackError`](https://github.com/dal-go/dalgo/blob/v0.104.3/dal/errors.go), which keeps both the original error and the rollback error. The comment on `finishTransaction` says a worker that panics, or that ends its goroutine with `runtime.Goexit`, is rolled back too and then left to continue, so the transaction is not left holding a connection. This page did not open a SQL database.

## Retries when two transactions contend

A conflict is not the same thing as an error the callback chose to return. The pages above do not describe `database/sql` retrying a transaction that lost a race. The caller starts a new one if it wants another try.

PostgreSQL's [SET TRANSACTION](https://www.postgresql.org/docs/current/sql-set-transaction.html) page says that under `SERIALIZABLE`, a pattern of reads and writes that could not have occurred one transaction at a time ends with one of them rolled back and a `serialization_failure` error. The application decides whether to run the transaction again.

Cloud Firestore retries for you, on a read-write transaction, when the conflict is a concurrent edit. The [Firebase transactions guide](https://firebase.google.com/docs/firestore/manage-data/transactions) says a transaction is any number of `get()` operations followed by writes such as `set()`, `update()`, or `delete()`, and that read operations must come before write operations. If another client changes a document the transaction read, Cloud Firestore runs the entire transaction again. A transaction function might run more than once for that reason, so it should not directly modify application state. All writes execute at the end of a successful transaction, and a failed transaction writes nothing. The guide says you do not roll it back yourself. The [Go client's `RunTransaction`](https://github.com/googleapis/google-cloud-go/blob/main/firestore/transaction.go) states the split: if the function returns nil, it commits, and if that commit fails because of a conflicting transaction it retries the function, up to a maximum configured with `MaxAttempts` (the default constant is `DefaultTransactionMaxAttempts`, 5). If the function returns a non-nil error, it rolls back and returns that error, and it does not retry the function. A read-only transaction takes the path that returns after rollback and does not enter that retry.

## Why read-only and read-write are different calls

A read-only transaction is a transaction that is not allowed to modify data. A read-write transaction is one that may. The split is a database feature, not only a naming habit, and the three systems below treat it differently.

In `database/sql`, `TxOptions.ReadOnly` is the request. A driver that implements `ConnBeginTx` is given the flag. A driver that does not implement it cannot honor the flag, and `BeginTx` returns `sql: driver does not support read-only transactions`, from the comment and the error in [`ctxutil.go`](https://go.dev/src/database/sql/ctxutil.go).

PostgreSQL's [SET TRANSACTION](https://www.postgresql.org/docs/current/sql-set-transaction.html) makes the access mode `READ WRITE` or `READ ONLY`. Read/write is the default. In a read-only transaction the server disallows `INSERT`, `UPDATE`, `DELETE`, `MERGE`, and `COPY FROM` against a table that is not temporary, plus the schema and privilege commands the page lists. The page calls this a high-level notion of read-only: it does not prevent every write to disk. The same statement sets the isolation level. `READ ONLY` combined with `SERIALIZABLE` and `DEFERRABLE` is the mode the page describes for a long-running report or backup: the transaction may block while it takes its snapshot, and then run without the normal serializable overhead and without being canceled by a serialization failure.

Firestore's application programming interface (API) has two modes. The [TransactionOptions reference](https://docs.cloud.google.com/firestore/docs/reference/rest/v1/TransactionOptions) is a union of `readOnly` and `readWrite`. `readOnly` means the transaction can only be used for read operations. `readWrite` means it can be used for both. The Go client's [`firestore.ReadOnly`](https://pkg.go.dev/cloud.google.com/go/firestore#ReadOnly) option makes the transaction read-only. The comment on that variable says read-only transactions cannot issue write operations, but are more efficient. A write inside one returns the client's error `firestore: write in read-only transaction`. As the `RunTransaction` source cited above shows, a read-only transaction is not retried when a commit would have been a conflict. A read-write transaction is.

The practical difference for application code is three rules. Use a read-only transaction for a group of reads that must see one consistent view and must not write. Use a read-write transaction when a later write depends on an earlier read, and do the reads first on Firestore. Keep side effects, such as sending mail or publishing a message, out of a callback that a backend may run more than once.

## How DALgo spells the same idea

DALgo does not hand the caller a `Commit` method. The caller passes a function. The types live in [`dal/transaction.go`](https://github.com/dal-go/dalgo/blob/v0.104.3/dal/transaction.go) at v0.104.3.

`dal.DB` includes `TransactionCoordinator`, which is both a `ReadTransactionCoordinator` and a `ReadwriteTransactionCoordinator`. The two methods are:

- `RunReadonlyTransaction(ctx, f ROTxWorker, options ...TransactionOption) error`
- `RunReadwriteTransaction(ctx, f RWTxWorker, options ...TransactionOption) error`

`ROTxWorker` is `func(ctx context.Context, tx ReadTransaction) error`. `RWTxWorker` is `func(ctx context.Context, tx ReadwriteTransaction) error`. `ReadTransaction` is a `Transaction` plus a `ReadSession`. `ReadwriteTransaction` adds `ID() string` and a `ReadwriteSession`, which is a `ReadSession` plus a `WriteSession`. A typed-collection write such as `SetByID` takes a `WriteSession`. A `ReadTransaction` is not one, so that write does not compile inside `RunReadonlyTransaction`. A plain `dal.DB` is a `ReadSession`, so a read such as `GetData` can take it directly, and the same write does not compile on it either. The read-write callback is where the write session comes from.

[`dal.NewDB`](https://github.com/dal-go/dalgo/blob/v0.104.3/dal/db_new.go) wraps the adapter. Its `RunReadwriteTransaction` calls the adapter with a worker that hands the callback a transaction whose writes run the framework pipeline, including record validation and before-save hooks, before the adapter sees them. `RunReadonlyTransaction` passes the read transaction through, with the framework's query planning wrapped around it.

Returning nil is the commit signal. Returning an error is the rollback signal. There is no `Commit` or `Rollback` on the DALgo transaction interface. What happens next is the adapter:

- [dalgo2sql v0.32.9](https://github.com/dal-go/dalgo2sql/blob/v0.32.9/database.go) calls `finishTransaction`, described above. `RunReadonlyTransaction` appends `TxWithReadonly` and sets `sql.TxOptions.ReadOnly`. If `BeginTx` returns `sql: driver does not support read-only transactions`, it remembers that and begins again with `ReadOnly` false. The callback still receives a read-only DALgo transaction, so a typed write still does not compile. `RunReadwriteTransaction` begins with an empty `sql.TxOptions`. If the options mark the transaction read-only, it returns an error and does not begin. The begin call does not copy `TxWithIsolationLevel` into `sql.TxOptions.Isolation`. [dalgo2postgres v0.11.13](https://github.com/dal-go/dalgo2postgres/blob/v0.11.13/database_dal.go) calls these two methods on its embedded `dal.DB`. Its constructors assign that field to `dal.NewDB` over the dalgo2sql backend, so the begin, commit, and rollback are the ones in this list. The [PostgreSQL adapter page](/adapters/dalgo2postgres/) is that module.
- [dalgo2firestore v0.11.5](https://github.com/dal-go/dalgo2firestore/blob/v0.11.5/transaction.go) calls the official client's `RunTransaction` for both methods. `RunReadonlyTransaction` appends `TxWithReadonly`. The option builder passes `firestore.ReadOnly` when the transaction is read-only, and `firestore.MaxAttempts` when `Attempts()` is greater than zero. Commit, rollback, and the retry of a conflicting read-write transaction are the client's, as cited above. `transaction.ID` returns an empty string.
- The in-memory adapter in the same v0.104.3 module is [`dalgo2memory`](https://github.com/dal-go/dalgo/blob/v0.104.3/adapters/dalgo2memory/database.go). `New` requires a profile. `RunReadonlyTransaction` runs the callback under a read lock and ignores the options. A context that is already inside a transaction returns `ErrNestedTransaction`. `RunReadwriteTransaction` on `FirestoreProfile` uses the optimistic path: writes stay buffered, a nil return commits them, and any other error discards them. A conflict is `ErrTransactionConflict`, and the callback is retried up to `TxWithAttempts` or, when that count is zero or negative, five times, the same default as the Firestore Go client. `SingleWriterProfile` holds one write lock for the whole callback, does not produce that conflict, and ignores `TxWithAttempts`. Both profiles reject a read that follows a write inside the transaction. `commit` runs only after the callback returns nil, so a panic never reaches it.

The option constructors in `transaction.go` are `TxWithIsolationLevel`, `TxWithMessage`, `TxWithAttempts`, `TxWithReadonly`, and `TxWithCrossGroup`. `TxWithIsolationLevel` panics if the level is `TxUnspecified` or if a level was already set. The levels are `TxUnspecified`, `TxChaos`, `TxReadUncommitted`, `TxReadCommitted`, `TxRepeatableRead`, `TxSerializable`, and `TxSnapshot`. `TxWithMessage` sets a string the interface comment says a backend may surface, and it names dalgo2ingitdb using it as a git commit message. `TxWithCrossGroup` sets `IsCrossGroup`. The field comment says a cross-group transaction makes sense for Google App Engine. The three adapters in the list above do not read the isolation level, the message, or the cross-group flag in the transaction functions this page cites. An option the adapter does not read does not change that adapter's transaction.

An adapter that cannot run the operation returns an error instead of pretending. The [MongoDB adapter page](/adapters/dalgo2mongodb/) records that `RunReadonlyTransaction` runs the callback as ordinary reads on the same handle, without snapshot isolation across calls, and that `RunReadwriteTransaction` returns `dal.ErrNotSupported`. The [Redis adapter page](/adapters/dalgo2redis/) records that both transaction callbacks return `dal.ErrNotSupported` and that writes are not supported. The [adapter matrix](/adapters/) is the inventory.

## Read a record, update it, commit

`RenameUser` reads one user and writes a new name inside one read-write transaction. The read uses the `tx` argument, which is a `ReadSession`. The write uses the same `tx`, which is a `WriteSession`. Returning nil is the commit. Returning the error from `GetData` or `SetByID` is the rollback. `TxWithMessage` is set so the transaction carries a description. The adapters cited above do not read that message in the functions this page quotes. The call is still the option the core README shows.

```go
package users

import (
	"context"

	"github.com/dal-go/dalgo/dal"
)

// User is the record stored in the "users" collection.
type User struct {
	Name  string
	Email string
}

func (User) CollectionName() string { return "users" }

// Users is a session-less handle. Reads take a dal.ReadSession.
// Writes take a dal.WriteSession, which a plain dal.DB is not.
var Users = dal.CollectionOf[string, User]()

// RenameUser reads one user and writes the new name inside one transaction.
func RenameUser(ctx context.Context, db dal.DB, id, name string) error {
	return db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		user, err := Users.GetData(ctx, tx, id)
		if err != nil {
			return err
		}
		user.Name = name
		return Users.SetByID(ctx, tx, id, user)
	}, dal.TxWithMessage("rename user"))
}
```

A read-only group of reads is the other method. The callback cannot call `SetByID`, because `ReadTransaction` has no write methods.

```go
func LoadUser(ctx context.Context, db dal.DB, id string) (User, error) {
	var user User
	err := db.RunReadonlyTransaction(ctx, func(ctx context.Context, tx dal.ReadTransaction) error {
		loaded, err := Users.GetData(ctx, tx, id)
		if err != nil {
			return err
		}
		user = loaded
		return nil
	})
	if err != nil {
		return User{}, err
	}
	return user, nil
}
```

On 2 December 2026 `RenameUser` was compiled and run against `github.com/dal-go/dalgo` v0.104.3, which requires `github.com/dal-go/record` `v0.1.6-0.20261201094123-a7001b3b931a`. The program opened `dalgo2memory.New` twice, once with `SingleWriterProfile` and once with `FirestoreProfile`. It stored a user inside `RunReadwriteTransaction`, called `RenameUser`, and `GetData` on the plain `dal.DB` returned the new name and the original email. A second transaction read the user, called `SetByID` with a different name, and returned an error: the name read afterwards was still the name `RenameUser` had committed. A callback that wrote a third name and then panicked left that same committed name in place, which is what skipping `commit` on the in-memory adapter does. `RunReadonlyTransaction` read the record. `RenameUser` on an id that had not been stored returned an error that `record.IsNotFound` recognized. Postgres and Firestore were not opened.

## The same function, another adapter, a test

`RenameUser` takes `dal.DB`. It does not import an adapter. The [repository article](/articles/go-repository-pattern/) shows `OpenMemoryForTests`, `OpenSQLite`, `OpenPostgres`, and `OpenFirestore`, and a `Save` that is the same `RunReadwriteTransaction` shape. The [testing article](/articles/test-go-without-database-mocks/) runs a function of this shape on `dalgo2memory` and on DALgo's generated `mock_dal` backend wrapped with `dal.NewDB`. A pass on memory shows that this module's in-memory adapter accepted the read and the write. It does not show that Postgres or Firestore accepted them. Those adapters implement the two methods, and they add the rules in the sections above: Firestore retries a conflicting read-write callback and rejects a read after a write, and dalgo2sql commits or rolls back one `database/sql` transaction and does not retry the callback.

A test that matches the run on this page is short. `SingleWriterProfile` is the stand-in whose comment compares it to a store that serializes writers, such as SQLite. `FirestoreProfile` is the stand-in whose comment says it follows Firestore's transaction rules, including contention and the rejection of a read after a write. Use the profile that matches the backend the test is standing in for. The [core module](https://github.com/dal-go/dalgo) is [MIT-licensed](https://github.com/dal-go/dalgo/blob/main/LICENSE).

```go
func TestRenameUser(t *testing.T) {
	ctx := context.Background()
	for _, profile := range []dalgo2memory.Profile{
		dalgo2memory.SingleWriterProfile(),
		dalgo2memory.FirestoreProfile(),
	} {
		db := dalgo2memory.New(profile)
		err := db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
			return Users.SetByID(ctx, tx, "u1", User{Name: "Ada", Email: "ada@example.com"})
		})
		if err != nil {
			t.Fatal(err)
		}
		if err := RenameUser(ctx, db, "u1", "Augusta"); err != nil {
			t.Fatal(err)
		}
		got, err := Users.GetData(ctx, db, "u1")
		if err != nil {
			t.Fatal(err)
		}
		if got.Name != "Augusta" || got.Email != "ada@example.com" {
			t.Fatalf("got %+v", got)
		}
	}
}
```

## FAQ

### What is a golang database transaction?

A golang database transaction is a group of reads and writes that commit together or roll back together. With `database/sql` the caller holds a `*sql.Tx` and calls `Commit` or `Rollback`. With DALgo the caller passes a function to `RunReadwriteTransaction` or `RunReadonlyTransaction`, and the adapter commits or rolls back from the error that function returns.

### What is the Go transaction closure?

The go transaction closure is a function passed to a helper that commits when the function returns nil and rolls back when it returns an error. pgx `BeginFunc`, GORM `db.Transaction`, and DALgo `RunReadwriteTransaction` are that helper. `database/sql` leaves `Commit` and `Rollback` to the caller. The deferred `Rollback` beside a later `Commit` is the manual form of the same idea, and it also runs if the function panics before `Commit`.

### When should a Go transaction be read-only?

Use a read-only transaction when the work only reads and must not write. PostgreSQL's `READ ONLY` mode rejects the data-modifying commands its `SET TRANSACTION` page lists. Firestore's read-only mode cannot issue writes, and the Go client does not retry it the way it retries a conflicting read-write transaction. In DALgo, `RunReadonlyTransaction` passes a `dal.ReadTransaction`, which has no write methods, so a typed write does not compile.

### Does the same DALgo function run on every database?

It runs on adapters that implement the method. `RenameUser` ran on `dalgo2memory` with `SingleWriterProfile` and `FirestoreProfile`. `dalgo2sql` and `dalgo2firestore` implement both transaction methods, with the commit, rollback, and retry rules above. An adapter that cannot run a transaction returns an error such as `dal.ErrNotSupported` instead. The [adapter matrix](/adapters/) is the list. Holding two databases in one service, each with its own transaction, is [Using multiple databases in one Go service with DALgo](/articles/multi-database-go/).

## Sources

Public docs and repository source, read on 2 December 2026. `RenameUser` was compiled and run that day against [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.104.3, commit [977406063](https://github.com/dal-go/dalgo/commit/9774060631dbd7ce7058f4126f7fb765aba0a491), on `dalgo2memory` with `SingleWriterProfile` and `FirestoreProfile`. The module requires [dal-go/record](https://github.com/dal-go/record) `v0.1.6-0.20261201094123-a7001b3b931a`. The run stored a user, renamed it, checked that an error return and a panic left the committed name in place, read it inside `RunReadonlyTransaction`, and checked `record.IsNotFound` for a missing id. The `database/sql`, pgx, and GORM snippets were not executed. Postgres and Firestore were not opened. This page is not a benchmark.

- [database/sql](https://pkg.go.dev/database/sql), including [`Begin`](https://pkg.go.dev/database/sql#DB.Begin), [`BeginTx`](https://pkg.go.dev/database/sql#DB.BeginTx), [`Tx`](https://pkg.go.dev/database/sql#Tx), [`Commit`](https://pkg.go.dev/database/sql#Tx.Commit), [`Rollback`](https://pkg.go.dev/database/sql#Tx.Rollback), [`TxOptions`](https://pkg.go.dev/database/sql#TxOptions), and [`ctxDriverBegin`](https://go.dev/src/database/sql/ctxutil.go). The workflow and the deferred rollback are from [Executing transactions](https://go.dev/doc/database/execute-transactions). `defer` on panic is from the [Go specification](https://go.dev/ref/spec#Defer_statements).
- [PostgreSQL tutorial: Transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html) and [SET TRANSACTION](https://www.postgresql.org/docs/current/sql-set-transaction.html).
- [Firestore transactions and batched writes](https://firebase.google.com/docs/firestore/manage-data/transactions), the [TransactionOptions](https://docs.cloud.google.com/firestore/docs/reference/rest/v1/TransactionOptions) reference, and the Go client's [`RunTransaction`](https://github.com/googleapis/google-cloud-go/blob/main/firestore/transaction.go) and [`ReadOnly`](https://pkg.go.dev/cloud.google.com/go/firestore#ReadOnly).
- [pgx `BeginFunc`](https://pkg.go.dev/github.com/jackc/pgx/v5#BeginFunc) and [`beginFuncExec`](https://github.com/jackc/pgx/blob/master/tx.go). [GORM transactions](https://gorm.io/docs/transactions.html) and [`DB.Transaction`](https://github.com/go-gorm/gorm/blob/master/finisher_api.go).
- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.104.3: [`dal/transaction.go`](https://github.com/dal-go/dalgo/blob/v0.104.3/dal/transaction.go), [`dal/db_new.go`](https://github.com/dal-go/dalgo/blob/v0.104.3/dal/db_new.go), [`dal/errors.go`](https://github.com/dal-go/dalgo/blob/v0.104.3/dal/errors.go), and [`adapters/dalgo2memory`](https://github.com/dal-go/dalgo/tree/v0.104.3/adapters/dalgo2memory). License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [dalgo2sql v0.32.9](https://github.com/dal-go/dalgo2sql/blob/v0.32.9/database.go) and [dalgo2firestore v0.11.5](https://github.com/dal-go/dalgo2firestore/blob/v0.11.5/transaction.go). [dalgo2postgres v0.11.13](https://github.com/dal-go/dalgo2postgres/blob/v0.11.13/database_dal.go) calls the two SQL transaction methods on the `dal.DB` its constructors assign; the [adapter page](/adapters/dalgo2postgres/) is that module. Read on 3 December 2026. Postgres was not opened for that read.
- [Wikipedia: ACID](https://en.wikipedia.org/wiki/ACID).
