---
title: Testing Go code without a database: in-memory adapter vs a golang mock database
slug: test-go-without-database-mocks
date: 2026-11-30
updated: 2026-12-30
description: Go test without a database: a golang mock database, a hand-written fake, DALgo's in-memory adapter, and a real-database integration test.
summary: RenameUser takes dal.DB and a transaction. The same function is tested with DALgo's generated mock and with the in-memory adapter, beside a hand-written fake and a real-database integration test.
order: 1
schema: techarticle
---

A mock is a test double pre-programmed with the calls it should receive: it fails when an expected call is missing or an unexpected call arrives, which is the meaning [Martin Fowler records](https://martinfowler.com/bliki/TestDouble.html) from Gerard Meszaros. A fake is a working replacement that takes a shortcut you would not run in production, and Fowler's own example of a fake is an in-memory database. An in-memory adapter is a database adapter that stores records in the process's memory; in [DALgo](/) that adapter is [`dalgo2memory`](https://github.com/dal-go/dalgo/tree/main/adapters/dalgo2memory), and it returns the same [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB) handle the other adapters return. An integration test runs the code under test against a real dependency, such as a database process started for the test, which is the job [Testcontainers for Go](https://golang.testcontainers.org/) describes for container-based dependencies. DAL is short for [database abstraction layer](https://en.wikipedia.org/wiki/Database_abstraction_layer): a library between application code and a database. [DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) DAL for the [Go](https://go.dev/) programming language and for TypeScript; the Go module is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo). [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete) means create, read, update, and delete. [SQL](https://en.wikipedia.org/wiki/SQL), short for Structured Query Language, is the query language of a relational database. [CI](https://en.wikipedia.org/wiki/Continuous_integration), short for continuous integration, is an automated run of the tests when a change is proposed. The Go [`testing`](https://pkg.go.dev/testing) package is what `go test` runs: a function named `TestXxx` in a file whose name ends in `_test.go`.

The phrases golang mock database, mock database golang, golang unit test database, go test without a database, and in-memory database go testing name one decision: which stand-in that `Test` function constructs. [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) defines [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB) and shows the same functions on memory and on a SQLite file. [Repository pattern in Go with a swappable storage backend](/articles/go-repository-pattern/) puts a smaller interface in front of that handle. [Hexagonal architecture in Go: storage as a port](/articles/hexagonal-architecture-go-storage/) is why the stand-in sits outside the core: the storage port is what the in-memory adapter plugs into. [DALgo vs GORM: a gorm alternative](/articles/dalgo-vs-gorm/) is the comparison with GORM, whose guides describe an object-relational mapper (ORM) and a `*gorm.DB`. [Database transactions in Go: the closure pattern, read-only vs read-write](/articles/go-database-transactions/) is the page for the closure `RenameUser` uses, and for a read-only transaction. The Go overview is [/go/](/go/), the handle is [/interfaces/](/interfaces/), typed collections are [/collections/](/collections/), and the support matrix is [/adapters/](/adapters/). Nothing below is a benchmark. There is no timing and no claim about which option is faster.

## What a Go test can stand in for the database

Business code that talks to storage has to be given something in the test. Four shapes show up, and they do not prove the same thing.

A hand-written fake or stub sits behind an interface the program owns, such as the [`UserRepository`](/articles/go-repository-pattern/) in the repository article. The test never imports an adapter. A stub returns a canned value. A fake keeps a small working store, usually a map. Fowler's page separates those two: a stub answers what the test programmed, and a fake has a working implementation with a shortcut.

A generated mock is the same idea with the expectations written in a library. [go.uber.org/mock](https://github.com/uber-go/mock) is the mocking framework DALgo's own `go.mod` requires, at v0.6.0 in the module version this page tested. Its README calls it a mocking framework for Go that integrates with the `testing` package, and says the project started as Google's `golang/mock` repository and is now maintained by Uber. DALgo ships the generated files under [`mocks/mock_dal`](https://github.com/dal-go/dalgo/tree/main/mocks/mock_dal).

An in-memory or file-based DALgo adapter is a real `dal.DB`. The function under test does not change. The [core README](https://github.com/dal-go/dalgo) says the same typed-collection function runs on Firestore, SQL, the filesystem, or the in-memory adapter, and that `dalgo2memory` is for tests, examples, and local development. The file-based adapters that exist today do not all implement the write this page's function needs. That limit is spelled out below, from their source.

A real-database integration test opens an engine. [Testcontainers for Go](https://golang.testcontainers.org/) is one way to start that engine from `go test`. DALgo's core repository does not mention Testcontainers. The adapter still has to exist, and the test still has to create whatever schema that adapter needs.

| Stand-in | What the test actually runs | What you set up | What a pass does not show |
| --- | --- | --- | --- |
| Hand-written fake or stub | Your interface, such as `Renamer` below | A map, or one canned return | `dal.DB`, transactions, or any adapter |
| Generated mock | The calls you recorded on `dal.Backend`, wrapped with `dal.NewDB` | `go.uber.org/mock` and `mock_dal` | That an adapter accepts or stores the write |
| In-memory adapter | The same function on `dalgo2memory` | `New` with a profile | Another adapter's SQL dialect, network, or unsupported calls |
| File-based adapters in the repos today | Not the function on this page | `dalgo2fs` or `dalgo2files` | A stored user: their write paths return an error |
| Real database | The same function on an adapter pointed at that engine | The engine, and any table it requires | A different engine, or a call that adapter rejects |

## A hand-written fake or stub

Use this when the code under test should not mention DALgo. The repository article's `UserRepository` is that port: `Get` and `Save`, implemented with a `dal.DB` in production and replaceable in tests. A fake of `dal.Backend` is the wrong size. That interface includes identity, schema, reads, queries, transactions, and concurrency. A two-method port is enough for a handler.

`Renamer` is the small interface. `mapRenamer` is the fake: a map, updated on `Rename`. `stubRenamer` is the stub: it returns the value it was built with and stores nothing. `greet` is the code under test. It accepts `Renamer` and never sees a database. The [`testing`](https://pkg.go.dev/testing) docs say `T.Fatal` is `Log` followed by `FailNow`, and `T.Helper` marks the caller so a failure is reported at the test, not inside the helper. This listing has no helper; the checks use `t.Fatal` and `t.Fatalf`.

```go
package users

import (
	"context"
	"errors"
	"testing"
)

// Renamer is the small port a handler can accept instead of dal.DB.
type Renamer interface {
	Rename(ctx context.Context, id, name string) (User, error)
}

// mapRenamer is a hand-written fake: a working map, not a database.
type mapRenamer struct {
	rows map[string]User
}

func (m mapRenamer) Rename(_ context.Context, id, name string) (User, error) {
	user, ok := m.rows[id]
	if !ok {
		return User{}, errors.New("not found")
	}
	user.Name = name
	m.rows[id] = user
	return user, nil
}

// stubRenamer returns one canned result. It does not store anything.
type stubRenamer struct {
	user User
	err  error
}

func (s stubRenamer) Rename(context.Context, string, string) (User, error) {
	return s.user, s.err
}

func greet(ctx context.Context, names Renamer, id string) (string, error) {
	user, err := names.Rename(ctx, id, "Ada Lovelace")
	if err != nil {
		return "", err
	}
	return "hello " + user.Name, nil
}

func TestHandWrittenFakeAndStub(t *testing.T) {
	ctx := context.Background()
	fake := mapRenamer{rows: map[string]User{"u1": {Name: "Ada", Email: "ada@example.com"}}}
	got, err := greet(ctx, fake, "u1")
	if err != nil {
		t.Fatal(err)
	}
	if got != "hello Ada Lovelace" {
		t.Fatalf("fake: %q", got)
	}
	if fake.rows["u1"].Name != "Ada Lovelace" {
		t.Fatalf("map was not updated: %+v", fake.rows["u1"])
	}

	stub := stubRenamer{user: User{Name: "Ada Lovelace"}}
	got, err = greet(ctx, stub, "u1")
	if err != nil {
		t.Fatal(err)
	}
	if got != "hello Ada Lovelace" {
		t.Fatalf("stub: %q", got)
	}
}
```

`User` in that file is the struct in the next section; both files were one package when `go test` ran. The fake remembers the new name because it writes the map. The stub never had a map to write. Neither one calls `RunReadwriteTransaction`, so neither one can fail the way a Firestore-shaped transaction fails. That is the trade: no adapter setup, and no evidence about the adapter.

## A golang mock database

DALgo generates its mocks with `mockgen` from [go.uber.org/mock](https://pkg.go.dev/go.uber.org/mock). The README documents three modes. Package mode, which the generated files use, takes an import path and a comma-separated list of symbols. The header of [`mocks/mock_dal/db.go`](https://github.com/dal-go/dalgo/blob/v0.104.1/mocks/mock_dal/db.go) at v0.104.1 records the command that produced it: `mockgen github.com/dal-go/dalgo/dal Backend`. The package name is `mock_dal`. The constructor is `NewMockBackend`. `NewMockReadwriteTransaction` is in the same package, generated from `ReadwriteTransaction`.

The directory README still titles the helper `mocks4dal` and shows an older `mockgen` line that writes `mocks4dal/mocks.go`. That command does not match the files in v0.104.1. Import `github.com/dal-go/dalgo/mocks/mock_dal`.

`dal.DB` is not the interface those files mock. In v0.104.1, `dal.DB` embeds `dal.Backend` and adds an unexported method, `dalgoDB`, so only `dal.NewDB` can produce a value that satisfies `dal.DB`. A `*mock_dal.MockBackend` is a `dal.Backend`. It is not a `dal.DB` until `dal.NewDB` wraps it. The wrapper is what runs validation and before-save hooks before a write reaches the backend. The [module page](https://pkg.go.dev/go.uber.org/mock) lists the license as Apache-2.0; the license file is in the [Uber repository](https://github.com/uber-go/mock/blob/main/LICENSE).

gomock's own README sample builds a controller with `gomock.NewController(t)`, calls `EXPECT`, and sets a return. The comment on that sample says the expectation asserts the call, and that anything else fails. The godoc for [`NewController`](https://pkg.go.dev/go.uber.org/mock/gomock#NewController) says that passing `*testing.T` registers a cleanup function that calls `Controller.Finish` when the test and its subtests complete. Finish is the check that every expected call happened. The same README shows `DoAndReturn` for a stub: the function runs when the call arrives and its result is what the method returns. The test below is both. `EXPECT` records the calls, so a missing call fails at Finish, and `DoAndReturn` performs the `Get` and `Set` the function needs.

One detail is easy to miss. `dal.NewDB`'s `RunReadwriteTransaction` does not run the worker by itself. It calls `Backend.RunReadwriteTransaction` with a wrapped worker. A mock that `Return`s nil without calling that worker never enters `RenameUser`'s callback, so the `Get` and `Set` expectations would fail. `DoAndReturn` calls the worker. The worker DALgo passes in then calls the test's function with a transaction whose writes go through the pipeline and then to the mock transaction.

## An in-memory adapter

[`dalgo2memory.New`](https://github.com/dal-go/dalgo/blob/v0.104.1/adapters/dalgo2memory/database.go) takes a profile and optional options and returns a `dal.DB`. A nil profile panics. The package comment says the profile is required because the stand-in copies one backend's transaction rules, and no vendor's rules are a neutral default. `NewDB` still exists. Its comment says it is deprecated, calls `New(FirestoreProfile())`, and will be removed once known callers have migrated. The constructor this page uses is `New`.

`FirestoreProfile` emulates Cloud Firestore transaction behavior, as that comment describes it: serializable isolation, contention between concurrent read-write transactions, atomic commits, a rejection of a read that follows a write inside the transaction, and bounded retry of conflicts. It also stores times at microsecond precision. `SingleWriterProfile` emulates a backend that serializes writers behind a database-level write lock, which the comment compares to SQLite: a read-write transaction holds that lock for the whole callback, so those transactions do not contend. Both profiles in that file set the flag that rejects a read after a write inside the transaction. The test on this page reads and then writes. It does not attempt a read after a write, so it does not demonstrate that rejection.

The core module also has [`dalgo2fs`](https://github.com/dal-go/dalgo/tree/v0.104.1/adapters/dalgo2fs), a filesystem-backed `dal.DB` opened with `NewDB(dirPath)`. At v0.104.1 its database `Get` stats a file and fills a `*fileRecord`; any other record is marked `dal.ErrNotSupported`. Its transaction `Get` returns `dal.ErrNotImplementedYet`, and its transaction `Set` returns `dal.ErrNotSupported`. That is not a stand-in for `RenameUser`.

[`dalgo2files`](https://github.com/dal-go/dalgo2files) is a separate module, [MIT-licensed](https://github.com/dal-go/dalgo2files/blob/main/LICENSE), whose README describes filesystem storage in human-readable formats such as JSON. On 30 November 2026 the `NewDB` comment on `main` said the driver has no working write path yet. `RunReadwriteTransaction` returns `dal.ErrNotImplementedYet`. `RunReadonlyTransaction` returns `dal.ErrNotSupported`. `Get` and `Exists` are implemented for JSON records according to a schema definition. Query methods return `dal.ErrNotImplementedYet`. This page did not execute a read against that adapter. The transaction in `RenameUser` cannot run there: `RunReadwriteTransaction` returns `dal.ErrNotImplementedYet` before the callback. The module reference is [Read JSON files as a database in Go: the dalgo2files adapter](/adapters/dalgo2files/).

A SQLite file is a different tool. [`dalgo2sqlite`](https://github.com/dal-go/dalgo2sqlite) is a SQL adapter, and the [SQLite in Go reference](/adapters/dalgo2sqlite/) documents it. [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) ran the same record functions on `dalgo2memory` and on a temporary SQLite file. This page did not re-run that SQLite test. A pass on memory is not a pass on SQLite: an adapter that cannot run a call returns `dal.ErrNotSupported`, which is the contract the core README states.

## A real-database integration test

Go's [`testing`](https://pkg.go.dev/testing) package has one shape for a test: `func TestXxx(*testing.T)` in a `_test.go` file, run by `go test`. It does not define a separate integration-test type. The difference is the dependency. An integration test of `RenameUser` opens a real adapter, points it at a real engine, and calls the same function.

[Testcontainers for Go](https://golang.testcontainers.org/) describes itself as a Go package that creates and cleans up container-based dependencies for automated integration and smoke tests. The [quickstart](https://golang.testcontainers.org/quickstart/) says it plays well with `go test`, that the ideal use case is integration or end-to-end tests, and that it manages the dependency life cycle via Docker. The same page says to read the system requirements first. The sample it shows calls `testcontainers.Run` with an image name and options, including `testcontainers.WithExposedPorts` and `testcontainers.WithWaitStrategy`, then `testcontainers.CleanupContainer(t, container)`. `CleanupContainer` is documented there as safe to call before the error check, because it handles a nil container. The quickstart's container is Redis, not a SQL database, and this page did not execute it. The code is published at [testcontainers/testcontainers-go](https://github.com/testcontainers/testcontainers-go).

DALgo does not ship a Testcontainers helper. A Postgres integration test would still open [`dalgo2postgres`](https://github.com/dal-go/dalgo2postgres) ([adapter page](/adapters/dalgo2postgres/)) the way the [abstraction-layer article](/articles/go-database-abstraction-layer/) and the [repository article](/articles/go-repository-pattern/) describe, pass that `dal.DB` to `RenameUser`, and create the table that adapter needs. Those pages compiled `NewDatabase` and did not point it at a live server. This page did not compile it again and did not start a container. The [adapter matrix](/adapters/) is the list of which operations each backend implements. CI can run the `go test` that starts the container, and it can also run the memory test that does not. Those are different checks.

## One function, two passing tests

`RenameUser` is the function both tests call. It takes a `dal.DB` and nothing else about storage. The read uses `GetData`, which accepts a `dal.ReadSession`. The transaction value satisfies that. The write uses `SetByID`, which accepts a `dal.WriteSession`. A plain `dal.DB` is not a write session, so the write is inside `RunReadwriteTransaction`. A missing record comes back as an error that [`record.IsNotFound`](https://pkg.go.dev/github.com/dal-go/record#IsNotFound) recognizes. That function is in [`github.com/dal-go/record`](https://github.com/dal-go/record), which v0.104.1 requires at v0.1.5. `IsNotFound` reports whether the error wraps `record.ErrRecordNotFound`. The memory adapter's missing-record error does: its code builds `dal.NewErrNotFoundByKey`, and that error unwraps to `record.ErrRecordNotFound`.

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
func RenameUser(ctx context.Context, db dal.DB, id, name string) (User, error) {
	var updated User
	err := db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		user, err := Users.GetData(ctx, tx, id)
		if err != nil {
			return err
		}
		user.Name = name
		if err := Users.SetByID(ctx, tx, id, user); err != nil {
			return err
		}
		updated = user
		return nil
	})
	if err != nil {
		return User{}, err
	}
	return updated, nil
}
```

The memory test calls `RenameUser` on an empty database and expects `record.IsNotFound`. It then stores a user inside a transaction, renames that user, and reads the stored value back with `GetData`. It does this twice: once with `SingleWriterProfile` and once with `FirestoreProfile`. The mock test wraps `NewMockBackend` in `dal.NewDB`, programs `Get` to fill the record, and checks the name and email `Set` receives. `t.Helper` on `assertRename` is the [`testing`](https://pkg.go.dev/testing#T.Helper) method that attributes a failure to the caller.

```go
package users

import (
	"context"
	"testing"

	"github.com/dal-go/dalgo/adapters/dalgo2memory"
	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/dalgo/mocks/mock_dal"
	"github.com/dal-go/record"
	"go.uber.org/mock/gomock"
)

func TestRenameUserOnMemory(t *testing.T) {
	for _, profile := range []dalgo2memory.Profile{
		dalgo2memory.SingleWriterProfile(),
		dalgo2memory.FirestoreProfile(),
	} {
		db := dalgo2memory.New(profile)
		assertRename(t, db)
	}
}

func assertRename(t *testing.T, db dal.DB) {
	t.Helper()
	ctx := context.Background()
	if _, err := RenameUser(ctx, db, "u1", "Ada Lovelace"); !record.IsNotFound(err) {
		t.Fatalf("missing user: %v", err)
	}
	err := db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		return Users.SetByID(ctx, tx, "u1", User{Name: "Ada", Email: "ada@example.com"})
	})
	if err != nil {
		t.Fatal(err)
	}
	got, err := RenameUser(ctx, db, "u1", "Ada Lovelace")
	if err != nil {
		t.Fatal(err)
	}
	want := User{Name: "Ada Lovelace", Email: "ada@example.com"}
	if got != want {
		t.Fatalf("RenameUser = %+v, want %+v", got, want)
	}
	stored, err := Users.GetData(ctx, db, "u1")
	if err != nil {
		t.Fatal(err)
	}
	if stored != want {
		t.Fatalf("stored %+v, want %+v", stored, want)
	}
}

func TestRenameUserWithMock(t *testing.T) {
	ctrl := gomock.NewController(t)
	backend := mock_dal.NewMockBackend(ctrl)
	backend.EXPECT().
		RunReadwriteTransaction(gomock.Any(), gomock.Any()).
		DoAndReturn(func(ctx context.Context, f dal.RWTxWorker, options ...dal.TransactionOption) error {
			tx := mock_dal.NewMockReadwriteTransaction(ctrl)
			tx.EXPECT().Get(gomock.Any(), gomock.Any()).DoAndReturn(func(_ context.Context, rec record.Record) error {
				user := rec.Data().(*User)
				*user = User{Name: "Ada", Email: "ada@example.com"}
				return nil
			})
			tx.EXPECT().Set(gomock.Any(), gomock.Any()).DoAndReturn(func(_ context.Context, rec record.Record) error {
				user := rec.Data().(*User)
				if user.Name != "Ada Lovelace" || user.Email != "ada@example.com" {
					t.Fatalf("Set user = %+v", user)
				}
				return nil
			})
			return f(ctx, tx)
		})

	db := dal.NewDB(backend)
	got, err := RenameUser(context.Background(), db, "u1", "Ada Lovelace")
	if err != nil {
		t.Fatal(err)
	}
	want := User{Name: "Ada Lovelace", Email: "ada@example.com"}
	if got != want {
		t.Fatalf("RenameUser = %+v, want %+v", got, want)
	}
}
```

`go test` on 30 November 2026 passed for that package. The module under test was `github.com/dal-go/dalgo` v0.104.1, which requires `github.com/dal-go/record` v0.1.5 and `go.uber.org/mock` v0.6.0. That module's `go.mod` says `go 1.26.0` and `toolchain go1.27.4`. The run used `go version go1.27.4`. The memory test passed on both profiles, including the read-back of the stored user. The mock test passed, which means Finish saw the expected `RunReadwriteTransaction`, `Get`, and `Set`. The hand-written fake and stub passed in the same package. No Postgres server, Firestore project, or container was started. The Go module is [MIT-licensed](https://github.com/dal-go/dalgo/blob/main/LICENSE) and still on a v0 path. Pin the version you have run.

The mock is the right test when the question is "did this function read and then write inside one transaction?" The memory adapter is the right test when the question is "does this sequence store a record and follow the profile's transaction rules?" The real engine is the right test when the question is "does this adapter, against this server, accept the call?" [When to use DALgo, and when not to](/articles/when-to-use-dalgo/) is the wider limit list. A query the memory adapter runs can still return `dal.ErrNotSupported` on another backend.

## FAQ

### How do I mock a database in Go with DALgo?

Import `github.com/dal-go/dalgo/mocks/mock_dal`, build `mock_dal.NewMockBackend` with `gomock.NewController(t)`, and pass that backend to `dal.NewDB`. Expectations go on the backend and, for a transaction, on `NewMockReadwriteTransaction`. The worked example above does that for `RenameUser`. A `*MockBackend` does not satisfy `dal.DB` on its own.

### Can a golang unit test database call avoid a real database?

Yes. A `Test` function can pass a hand-written fake, a generated mock wrapped by `dal.NewDB`, or `dalgo2memory.New` with a profile. The memory test on this page ran `RenameUser` without a database process. It does not show that Postgres or Firestore will accept the same call.

### When is the in-memory adapter the better stand-in?

Use it when the function should run against `dal.DB` for real: records are stored, a later `GetData` sees the write, and the profile's transaction rules apply. The test on this page read back the renamed user on both `SingleWriterProfile` and `FirestoreProfile`. A mock that returns nil from `Set` cannot show that read-back.

### When does the test still need a real database?

When the behavior under test belongs to that engine or to that adapter's SQL. Testcontainers for Go is a documented way to start a container from `go test`. This page did not run a container. The file adapters `dalgo2fs` and `dalgo2files` are not that substitute: their current write paths return `dal.ErrNotSupported` or `dal.ErrNotImplementedYet`, so `RenameUser` cannot complete on them.

## Sources

Public module source and the `go test` run on 30 November 2026. The Go listings on this page are the files that passed. The Testcontainers sample in its quickstart was not executed here.

- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.104.1: `dal.NewDB`, `dal.DB`, `mocks/mock_dal`, and `dalgo2memory.New`, `FirestoreProfile`, and `SingleWriterProfile`. License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE). The module's `go.mod` requires `go.uber.org/mock` v0.6.0 and `github.com/dal-go/record` v0.1.5.
- [dal-go/record](https://github.com/dal-go/record) v0.1.5 (`record.IsNotFound`, `record.ErrRecordNotFound`).
- [dalgo2fs](https://github.com/dal-go/dalgo/tree/v0.104.1/adapters/dalgo2fs) at the same tag. [dalgo2files](https://github.com/dal-go/dalgo2files) `main`, read 30 November 2026, including the `NewDB` comment and `RunReadwriteTransaction`. License: [MIT](https://github.com/dal-go/dalgo2files/blob/main/LICENSE). See [Read JSON files as a database in Go: the dalgo2files adapter](/adapters/dalgo2files/).
- [go.uber.org/mock](https://github.com/uber-go/mock) README and [NewController](https://pkg.go.dev/go.uber.org/mock/gomock#NewController). License file: [Apache-2.0](https://github.com/uber-go/mock/blob/main/LICENSE).
- [Testcontainers for Go](https://golang.testcontainers.org/) and the [quickstart](https://golang.testcontainers.org/quickstart/). Code: [testcontainers/testcontainers-go](https://github.com/testcontainers/testcontainers-go).
- [`testing`](https://pkg.go.dev/testing), including `TestXxx`, [`T.Fatal`](https://pkg.go.dev/testing#T.Fatal), and [`T.Helper`](https://pkg.go.dev/testing#T.Helper).
- [Martin Fowler, Test Double](https://martinfowler.com/bliki/TestDouble.html).
- [Database abstraction layer in Go](/articles/go-database-abstraction-layer/), [Repository pattern in Go](/articles/go-repository-pattern/), [DALgo vs GORM](/articles/dalgo-vs-gorm/), and [Free AGENTS.md & AI agent skill for DALgo](/articles/free-agent-skill/) (copy-pasteable coding-agent rules that enforce `dalgo2memory` testing).
