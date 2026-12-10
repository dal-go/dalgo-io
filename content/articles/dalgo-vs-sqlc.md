---
title: "DALgo vs sqlc vs ent vs bun: choosing a Go data layer"
slug: dalgo-vs-sqlc
date: 2026-12-01
description: "sqlc vs gorm vs ent, dalgo vs sqlc, sqlc vs ent, and ent vs bun: a golang database library and go data access layer comparison. No benchmarks."
summary: sqlc generates type-safe Go from SQL, ent generates an entity client from a Go schema, and bun is a SQL-first ORM with a query builder. DALgo is a database abstraction layer with adapters for SQL and for other stores. This page compares what you write, code generation, databases, transactions, tests, and TypeScript.
order: 1
schema: techarticle
---

[SQL](https://en.wikipedia.org/wiki/SQL), short for Structured Query Language, is the language relational databases use for queries. An [ORM](https://en.wikipedia.org/wiki/Object%E2%80%93relational_mapping), short for object-relational mapping, is a library that turns program objects into rows of a relational database and back. A query builder is a library that assembles a SQL statement from method calls in the host language. A code generator is a program that reads a schema or a set of queries and writes source code the application then compiles. A [database abstraction layer](/articles/go-database-abstraction-layer/), shortened to DAL, is a library that sits between application code and a database so the program can store and load records without calling one vendor's client; [Wikipedia](https://en.wikipedia.org/wiki/Database_abstraction_layer) uses the same name. [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), short for create, read, update, and delete, names the four record operations these tools expose. [DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) database abstraction layer for [Go](https://go.dev/) and TypeScript; the Go module is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo), and the TypeScript package is [`@dalgo/core`](https://github.com/dal-go/dalgo-js).

Readers comparing dalgo vs sqlc, sqlc vs ent, ent vs bun, or sqlc vs gorm vs ent are choosing a golang database library, or a go data access layer, for a Go service. Those phrases name different jobs, and this page keeps them apart. [DALgo vs GORM: a gorm alternative](/articles/dalgo-vs-gorm/) is the head-to-head with [GORM](https://gorm.io/docs/), a full object-relational mapper. [Database abstraction layer in Go: what it is and when you need one](/articles/go-database-abstraction-layer/) defines the layer and lines DALgo up with `database/sql`, sqlx, GORM, ent, and sqlc. [Repository pattern in Go with a swappable storage backend](/articles/go-repository-pattern/) puts a smaller interface in front of [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB). [Testing Go code without a database: in-memory adapter vs a golang mock database](/articles/test-go-without-database-mocks/) compares a fake, DALgo's generated mock, the in-memory adapter, and a real-database integration test. [Switching between PostgreSQL and Firestore in Go without rewriting business code](/articles/switch-postgres-to-firestore/) is that swap on two adapters that both write. [Database abstraction layer for TypeScript: @dalgo/core](/articles/typescript-database-abstraction/) is the TypeScript package beside Prisma, Drizzle, TypeORM, and Kysely. A broader 2026 survey, including sqlx and Squirrel, is in [Go ORM and data-access libraries compared (2026)](/articles/go-orm-comparison-2026/). [Why use DALgo](/articles/why-use-dalgo/) is the project case, and [When to use DALgo, and when not to](/articles/when-to-use-dalgo/) is the limit list. The Go overview is [/go/](/go/), the handle is [/interfaces/](/interfaces/), typed collections are [/collections/](/collections/), queries are [/queries/](/queries/), and the support matrix is [/adapters/](/adapters/). Nothing below is a benchmark. There is no timing and no download count.

## What each project says it is

### sqlc

[sqlc](https://sqlc.dev/) "generates fully type-safe idiomatic code from SQL." The same page lists three steps: you write SQL queries, you run sqlc to generate code that presents type-safe interfaces to those queries, and you write application code that calls the generated methods. sqlc is a command-line tool. The [PostgreSQL tutorial](https://docs.sqlc.dev/en/latest/tutorials/getting-started-postgresql.html) keeps `schema.sql`, `query.sql`, and `sqlc.yaml` in the repository, runs `sqlc generate`, and emits a Go package. In that tutorial the yaml sets `engine: "postgresql"` and `sql_package: "pgx/v5"`, and the program opens the database with `pgx.Connect`.

**What you write.** SQL. The tutorial's `schema.sql` is a `CREATE TABLE`, and each query in `query.sql` starts with a comment such as `-- name: GetAuthor :one`. The name becomes the Go method. You do not describe the row as a struct tag or as a graph edge. The generated package is what the application calls.

**Code generation.** `sqlc generate` writes the Go. The tutorial's output is a package with `db.go`, `models.go`, and `query.sql.go`. Changing the SQL and running the command again replaces that package. The [language-support table](https://docs.sqlc.dev/en/latest/reference/language-support.html) also lists plugins that emit other languages.

**Databases.** For the built-in Go generator, that table lists MySQL and PostgreSQL as Stable, and SQLite, ClickHouse, DuckDB, Spanner, and SQL Server as Beta. A separate Go plugin row, `sqlc-gen-go`, lists MySQL and PostgreSQL as Stable, SQLite as Beta, and the other engines on that table as N/A. The same page says the built-in Go generator targets `database/sql` for ClickHouse, DuckDB, Spanner, and SQL Server. The table does not name Cloud Firestore, MongoDB, or DynamoDB.

**Transactions.** The [transactions guide](https://docs.sqlc.dev/en/latest/howto/transactions.html) shows `Queries.WithTx(tx)`. You begin the transaction on the driver, call the generated methods on the bound `Queries` value, then commit or roll back. The guide's `database/sql` sample uses `db.Begin`, `defer tx.Rollback()`, and `tx.Commit()`. The `pgx` sample uses `db.Begin(ctx)` and `tx.Commit(ctx)`.

**Tests and swapping storage.** The tutorial runs the generated package against the PostgreSQL connection it opened. The pages cited here describe that driver connection. They do not describe a non-SQL stand-in. A different engine is a different `sqlc.yaml` engine and another `sqlc generate`, then a driver for that engine.

**TypeScript.** The language-support table lists a TypeScript plugin, `sqlc-gen-typescript`, as Beta for MySQL and PostgreSQL and N/A for SQLite, ClickHouse, DuckDB, Spanner, and SQL Server. That plugin generates TypeScript from SQL. It is a separate path from `@dalgo/core`.

sqlc is [open-source](https://github.com/sqlc-dev/sqlc). The repository publishes the [MIT License](https://github.com/sqlc-dev/sqlc/blob/main/LICENSE).

### ent

[ent](https://entgo.io/docs/getting-started) describes itself as an entity framework for Go. The getting-started page states its principles: model the schema as a graph, define that schema as programmatic Go code, get static typing from code generation, write queries and graph traversals against the generated client, and extend the framework with Go templates.

**What you write.** A Go schema. `go run -mod=mod entgo.io/ent/cmd/ent new User` creates `ent/schema/user.go`. You add fields, such as `field.Int("age")` and `field.String("name")`, and edges, such as `edge.To("cars", Car.Type)`. The stored row is the generated entity, not a SQL string you maintain and not a hand-written struct tag.

**Code generation.** `go generate ./ent` writes the client, the entity types, and the query builders. Application code then calls builders such as `client.User.Create()`, which the getting-started page chains through `SetAge`, `SetName`, and `Save`, and `client.User.Query()`.

**Databases.** The getting-started page shows `ent.Open` for SQLite, PostgreSQL, and MySQL (MariaDB), then `client.Schema.Create` for automatic migrations. The same page documents versioned migrations with [Atlas](https://entgo.io/docs/getting-started) for MySQL, MariaDB, PostgreSQL, and SQLite, and says versioned migrations are the approach it recommends for production. The [CRUD page](https://entgo.io/docs/crud) repeats SQLite, PostgreSQL, and MySQL, and also shows `ent.Open("gremlin", "http://localhost:8182")` under the heading Gremlin (AWS Neptune). Those pages do not show Cloud Firestore, MongoDB, or DynamoDB.

**Transactions.** The [transactions guide](https://entgo.io/docs/transactions) starts a transaction with `client.Tx(ctx)`, uses `tx.User` and the other entity clients, and calls `tx.Commit` or `tx.Rollback`. `tx.Client()` returns a transactional `*ent.Client` for code that already accepts `*ent.Client`. Some drivers accept an isolation level through `client.BeginTx(ctx, &sql.TxOptions{...})`. The guide's sample uses `sql.LevelRepeatableRead`.

**Tests and swapping storage.** The getting-started SQLite opener uses an in-memory DSN: the file name `file:ent`, then `mode=memory`, `cache=shared`, and `_fk=1`. The sample then runs `client.Schema.Create`. That is a SQL engine in memory. Opening PostgreSQL or MySQL is a different `ent.Open` argument. The generated client remains an ent client for the dialect it opened.

**TypeScript.** The getting-started, CRUD, and transactions pages are Go guides.

ent is [open-source](https://github.com/ent/ent). The repository publishes the [Apache License, Version 2.0](https://github.com/ent/ent/blob/master/LICENSE).

### bun

[Bun](https://bun.uptrace.dev/) calls itself "the SQL-first Golang ORM." The [ORM guide](https://bun.uptrace.dev/guide/golang-orm.html) says Bun supports PostgreSQL, MySQL, MSSQL, and SQLite, and that it is built on `database/sql`. The homepage says one codebase can target several SQL databases, and it shows query builders producing ordinary SQL, including common-table expressions.

**What you write.** A Go struct with `bun` struct tags, and query-builder calls. The guide's model embeds `bun.BaseModel` and tags fields, for example `` `bun:",pk,autoincrement"` `` on the id and `` `bun:",notnull"` `` on a name. Queries use `db.NewSelect()`, then `Model`, `Where`, and `Scan`. The guide's first complete program filters on the email. The SQL shape stays visible in the method names (`ColumnExpr`, `TableExpr`, `GroupExpr`, `Where`). You can also pass a raw expression, which the homepage demonstrates with `ColumnExpr("random()")`.

**Code generation.** The homepage and the ORM guide show the struct as code you write. They show `NewCreateTable().Model((*User)(nil))` and a migration registered with `migrations.Add` in Go. They do not show a generate step that emits the model from a separate schema file.

**Databases.** The homepage lists PostgreSQL, MySQL 5.7+ (the MySQL sample comment also names MariaDB), Microsoft SQL Server, and SQLite, each with a dialect package such as `pgdialect`, `mysqldialect`, `mssqldialect`, or `sqlitedialect`. The ORM guide's opening sentence names PostgreSQL, MySQL, MSSQL, and SQLite. Those pages do not name Cloud Firestore, MongoDB, or DynamoDB.

**Transactions.** The [transactions guide](https://bun.uptrace.dev/guide/transactions.html) describes `bun.Tx` as a thin wrapper around `sql.Tx`. You can call `BeginTx`, `Commit`, and `Rollback`, or `RunInTx`, which rolls back when the callback returns an error and commits otherwise. The same methods can take `bun.IDB`, which the guide says works with `*bun.DB`, `bun.Tx`, and `bun.Conn`.

**Tests and swapping storage.** The homepage and the ORM guide open SQLite with `file::memory:?cache=shared` for the development and testing sample. Another database is another `database/sql` opener plus the matching Bun dialect, passed to `bun.NewDB`. The queries stay on `database/sql`.

**TypeScript.** The homepage and the ORM guide describe a Go ORM.

Bun is [open-source](https://github.com/uptrace/bun). The repository publishes its [LICENSE](https://github.com/uptrace/bun/blob/master/LICENSE), a two-clause BSD license.

### DALgo

The [core README](https://github.com/dal-go/dalgo) calls DALgo a database abstraction layer for Go applications: one application programming interface (API) for records, queries, transactions, hooks, and schema-aware key mapping, with the storage backend left as an implementation choice. It is aimed at code that should stay independent of Firestore, SQL, or a test-only database. The same README says DALgo does not try to hide every database difference. An adapter returns `dal.ErrNotSupported` for a capability its backend cannot provide. The core module also contains a package named [`orm`](https://github.com/dal-go/dalgo/tree/main/orm). Its package comment says it maps collections and fields onto dal collection references and comparison conditions. That package is a mapping helper beside the `dal` API. It is a different product from the association model in GORM's guides and from ent's generated graph.

**What you write.** A Go struct and a collection name. The id is the key you pass to the call, not a field the struct has to declare. [`dal.CollectionOf`](https://github.com/dal-go/dalgo/blob/v0.104.2/dal/collection.go) reads the name from a value-receiver `CollectionName` method. `GetData` accepts a `dal.ReadSession`, and a `dal.DB` satisfies that. `SetByID` accepts a `dal.WriteSession`. A plain `dal.DB` is not a write session, so a write is a compile error unless it runs inside `RunReadwriteTransaction`. A missing record comes back as an error. `collection.go` at tag v0.104.2 says to test that error with `record.IsNotFound` from [`github.com/dal-go/record`](https://github.com/dal-go/record). The typed-collection comment in the core README still names `dal.IsNotFound`. The source of the collection, and the module the core requires, use `record.IsNotFound`.

**Code generation.** You write the struct. The README lists a [`mocks`](https://github.com/dal-go/dalgo/tree/main/mocks) package of generated mocks for tests. Those mocks stand in for the interfaces in a unit test. They are not a generated schema client. [Testing Go code without a database](/articles/test-go-without-database-mocks/) compares that mock with the in-memory adapter.

**Databases.** Two adapters ship in the core module: [`dalgo2memory`](https://github.com/dal-go/dalgo/tree/main/adapters/dalgo2memory) and [`dalgo2fs`](https://github.com/dal-go/dalgo/tree/main/adapters/dalgo2fs). The README then names separate modules under [github.com/dal-go](https://github.com/dal-go). Each of these repositories was present in that organization on 1 December 2026. A repository in the list is the module the README names. It is not a promise that every query runs. The [adapter matrix](/adapters/) is the inventory of what each backend implements, and an adapter returns `dal.ErrNotSupported` when it cannot perform a call.

Relational and SQL engines: [`dalgo2sql`](https://github.com/dal-go/dalgo2sql), [`dalgo2postgres`](https://github.com/dal-go/dalgo2postgres), [`dalgo2sqlite`](https://github.com/dal-go/dalgo2sqlite), [`dalgo2mysql`](https://github.com/dal-go/dalgo2mysql), [`dalgo2mssql`](https://github.com/dal-go/dalgo2mssql), [`dalgo2oracle`](https://github.com/dal-go/dalgo2oracle), [`dalgo2duckdb`](https://github.com/dal-go/dalgo2duckdb), [`dalgo2libsql`](https://github.com/dal-go/dalgo2libsql), and [`dalgo2d1`](https://github.com/dal-go/dalgo2d1). The [SQLite adapter page](/adapters/dalgo2sqlite/) is the SQLite reference on this site. The [PostgreSQL adapter page](/adapters/dalgo2postgres/) is the PostgreSQL reference. [Cloudflare D1 from Go with DALgo](/articles/cloudflare-d1-go/) and the [dalgo2d1 adapter page](/adapters/dalgo2d1/) describe that read-only module.

Warehouses and analytics engines named in the same README section: [`dalgo2bigquery`](https://github.com/dal-go/dalgo2bigquery), [`dalgo2snowflake`](https://github.com/dal-go/dalgo2snowflake), [`dalgo2databricks`](https://github.com/dal-go/dalgo2databricks), [`dalgo2athena`](https://github.com/dal-go/dalgo2athena), and [`dalgo2clickhouse`](https://github.com/dal-go/dalgo2clickhouse).

Document, key-value, and search stores named there: [`dalgo2firestore`](https://github.com/dal-go/dalgo2firestore), [`dalgo2datastore`](https://github.com/dal-go/dalgo2datastore), [`dalgo2mongodb`](https://github.com/dal-go/dalgo2mongodb), [`dalgo2couchdb`](https://github.com/dal-go/dalgo2couchdb), [`dalgo2cosmosdb`](https://github.com/dal-go/dalgo2cosmosdb), [`dalgo2dynamodb`](https://github.com/dal-go/dalgo2dynamodb), [`dalgo2redis`](https://github.com/dal-go/dalgo2redis), [`dalgo2cloudflarekv`](https://github.com/dal-go/dalgo2cloudflarekv), [`dalgo2convex`](https://github.com/dal-go/dalgo2convex), [`dalgo2openvaultdb`](https://github.com/dal-go/dalgo2openvaultdb), [`dalgo2elasticsearch`](https://github.com/dal-go/dalgo2elasticsearch), [`dalgo2typesense`](https://github.com/dal-go/dalgo2typesense), and [`dalgo2influxdb`](https://github.com/dal-go/dalgo2influxdb). The [MongoDB adapter page](/adapters/dalgo2mongodb/) matches that module's README: `Get`, `GetMulti`, and `Exists` are supported, and writes return `dal.ErrNotSupported`. The [Redis adapter page](/adapters/dalgo2redis/) matches the dalgo2redis README: native read commands are allowlisted, and writes are not supported.

HTTP, Git, and file stores named there: [`dalgo2http`](https://github.com/dal-go/dalgo2http), [`dalgo2postgrest`](https://github.com/dal-go/dalgo2postgrest), [`dalgo2git`](https://github.com/dal-go/dalgo2git), [`dalgo2files`](https://github.com/dal-go/dalgo2files), [`dalgo2logs`](https://github.com/dal-go/dalgo2logs), and [`dalgo2namecheap`](https://github.com/dal-go/dalgo2namecheap).

The README says deprecated BuntDB and BadgerDB adapters are not listed as supported production targets. [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) shows openers for memory, SQLite, Postgres, and Firestore. [Switching between PostgreSQL and Firestore](/articles/switch-postgres-to-firestore/) walks one repository opened on both of those stores.

**Transactions.** The README documents callback-style workers: `RunReadwriteTransaction` and `RunReadonlyTransaction`. Options can carry an isolation-level request and a human-readable message. [Database transactions in Go: the closure pattern, read-only vs read-write](/articles/go-database-transactions/) is the longer account of that closure. Because `SetByID` requires a `dal.WriteSession`, the write in the check below is inside the callback. A read through `GetData` accepts the plain `dal.DB`.

**Tests and swapping storage.** `dalgo2memory.New` requires a profile. `New(nil)` panics. `FirestoreProfile()` follows Cloud Firestore transaction rules, including a rejection of a read that follows a write inside the transaction. `SingleWriterProfile()` follows a store that serializes writers, which the package comment compares with SQLite. `NewDB` still exists, calls `New(FirestoreProfile())`, and is marked deprecated. The same `LoadUser` function accepts whatever `dal.DB` the caller opened. A second store is a second adapter passed into that function. [Testing Go code without a database](/articles/test-go-without-database-mocks/) is the longer testing page.

**TypeScript.** [`@dalgo/core`](https://github.com/dal-go/dalgo-js) is a separate package for browser and Node code. It does not execute the Go functions on this page. [Database abstraction layer for TypeScript: @dalgo/core](/articles/typescript-database-abstraction/) covers records, queries, transactions, and the comparison with Prisma, Drizzle, TypeORM, and Kysely. The [adapter matrix](/adapters/) has Go and TypeScript columns.

The Go module is [MIT-licensed](https://github.com/dal-go/dalgo/blob/main/LICENSE). `@dalgo/core` is published from [dalgo-js](https://github.com/dal-go/dalgo-js) under the [MIT License](https://github.com/dal-go/dalgo-js/blob/main/LICENSE).

### GORM, in one paragraph

[GORM](https://gorm.io/docs/) is the other full ORM readers usually place beside sqlc and ent. Its guide calls it a full-featured ORM and documents associations, hooks, eager loading, auto migration, and transactions on the relational databases its connecting guide lists. The call shape is a Go struct and a `*gorm.DB`, which is a different product from sqlc's generated SQL methods, from ent's generated graph, from Bun's query builder, and from DALgo's adapter-backed `dal.DB`. [DALgo vs GORM](/articles/dalgo-vs-gorm/) is that comparison. This page does not repeat it.

## The same read, four shapes

Each block is a documented way to load one record. The filters are the ones the official sample uses. sqlc's tutorial loads an author by numeric id. ent's getting-started query loads one user by name. Bun's scanning section loads one user by numeric id. DALgo's typed collection loads one user by the id you pass, which is a string in the sample below. This page did not rewrite those samples into a single invented query, and it did not execute the sqlc, ent, or bun listings.

sqlc, from the [PostgreSQL tutorial](https://docs.sqlc.dev/en/latest/tutorials/getting-started-postgresql.html). The comment is the contract `sqlc generate` reads. `queries` is `tutorial.New(conn)` on the `pgx` connection the tutorial opens.

```sql
-- name: GetAuthor :one
SELECT * FROM authors
WHERE id = $1 LIMIT 1;
```

```go
fetchedAuthor, err := queries.GetAuthor(ctx, insertedAuthor.ID)
```

ent, from the [getting-started page](https://entgo.io/docs/getting-started). `Only` fails when no user is found or more than one user is returned. The predicate in that sample is the name field. The page's schema for `User` is `age` and `name`.

```go
func QueryUser(ctx context.Context, client *ent.Client) (*ent.User, error) {
	u, err := client.User.
		Query().
		Where(user.Name("a8m")).
		Only(ctx)
	if err != nil {
		return nil, fmt.Errorf("failed querying user: %w", err)
	}
	return u, nil
}
```

Bun, from the [ORM guide](https://bun.uptrace.dev/guide/golang-orm.html). The struct is the guide's model. The scan is the guide's "single struct" example, which filters on `id`. The guide's first complete program selects by email with the same `NewSelect`, `Model`, `Where`, and `Scan` chain.

```go
type User struct {
	bun.BaseModel `bun:"table:users,alias:u"`

	ID    int64  `bun:",pk,autoincrement"`
	Name  string `bun:",notnull"`
	Email string `bun:",unique"`
}

user := new(User)
err := db.NewSelect().Model(user).Where("id = ?", 1).Scan(ctx)
```

DALgo, from [`dal.Collection.GetData`](https://github.com/dal-go/dalgo/blob/v0.104.2/dal/collection.go) at tag v0.104.2. `Users` holds no connection. The caller passes a `dal.DB`.

```go
package store

import (
	"context"

	"github.com/dal-go/dalgo/dal"
)

type User struct {
	Name  string
	Email string
}

func (User) CollectionName() string { return "users" }

var Users = dal.CollectionOf[string, User]()

func LoadUser(ctx context.Context, db dal.DB, id string) (User, error) {
	return Users.GetData(ctx, db, id)
}
```

On 1 December 2026 that function was compiled and run against `github.com/dal-go/dalgo` v0.104.2 and `github.com/dal-go/record` v0.1.5. The program opened `dalgo2memory.New` with `SingleWriterProfile`, stored a user inside `RunReadwriteTransaction` with `Users.SetByID`, and `LoadUser` returned that record's email. A second call, for an id that had not been stored, returned an error that `record.IsNotFound` recognized. The sqlc, ent, and bun listings on this page were not compiled here.

## Where the documented designs diverge

| | [sqlc](https://sqlc.dev/) | [ent](https://entgo.io/docs/getting-started) | [Bun](https://bun.uptrace.dev/) | [DALgo](https://github.com/dal-go/dalgo) |
| --- | --- | --- | --- | --- |
| What you write | SQL schema and named SQL queries. | A Go schema of fields and edges. | Go structs with `bun` tags, and SQL-shaped builder calls. | A Go struct, a collection name, and record keys. The id is the key argument. |
| Code generation | `sqlc generate` emits the Go methods and models. | `go generate` emits the client and the entity builders. | The guides show a struct you write. | The record type is a struct you write. The `mocks` package is generated test doubles. |
| Databases the docs name | Built-in Go: MySQL and PostgreSQL Stable; SQLite, ClickHouse, DuckDB, Spanner, and SQL Server Beta. | Getting started: SQLite, PostgreSQL, MySQL (MariaDB). CRUD also shows Gremlin (AWS Neptune). | PostgreSQL, MySQL 5.7+ (the MySQL sample also names MariaDB), SQL Server, and SQLite. | In-memory and filesystem adapters in the core module, plus the separate modules under github.com/dal-go listed above. The [adapter matrix](/adapters/) is the capability inventory. |
| Transactions | Begin on the driver, then `Queries.WithTx`. | `client.Tx`, then commit or roll back. `BeginTx` can set an isolation level. | `BeginTx` or `RunInTx` on a `bun.Tx`. `bun.IDB` accepts `*bun.DB`, `bun.Tx`, and `bun.Conn`. | `RunReadwriteTransaction` and `RunReadonlyTransaction`. A typed-collection write needs a `dal.WriteSession`. |
| Tests and swapping the store | The tutorial runs generated code on the SQL connection it configured. | In-memory SQLite in the getting-started opener, or another `ent.Open` dialect. | In-memory SQLite in the homepage and ORM-guide samples, or another `database/sql` dialect. | `LoadUser` takes `dal.DB`. The checked run used `dalgo2memory.New` with `SingleWriterProfile`. Another adapter is another `dal.DB`. |
| Document and key-value stores | The language-support table does not name Cloud Firestore, MongoDB, or DynamoDB. | The pages cited here do not show those three. They do show a Gremlin opener. | The pages cited here name SQL engines. | The README names Firestore, Datastore, MongoDB, DynamoDB, Redis, and the other stores listed above. The MongoDB adapter's README says writes return `dal.ErrNotSupported`. |
| TypeScript | `sqlc-gen-typescript` is Beta for MySQL and PostgreSQL. | The guides cited here are Go. | The guides cited here are Go. | [`@dalgo/core`](https://github.com/dal-go/dalgo-js), documented in the [TypeScript article](/articles/typescript-database-abstraction/). |

## When to choose which

Choose the tool whose job matches the service. The sentences below are the jobs the projects' own docs describe.

**Choose sqlc** when the SQL for one engine should stay in the repository as the source of truth, and the Go call sites should be generated from that SQL. The PostgreSQL tutorial is that workflow: `schema.sql`, `query.sql`, `sqlc generate`, then `queries.GetAuthor`. Stay on the engines and the stability column the [language-support table](https://docs.sqlc.dev/en/latest/reference/language-support.html) lists for the generator you enable. A window function or any other statement the engine accepts can live in `query.sql`, because you wrote the SQL.

**Choose ent** when the product is a generated entity graph: fields, edges, and the migrations the getting-started page documents, on SQLite, PostgreSQL, MySQL, or the Gremlin opener the CRUD page shows. `client.User.Query()`, `Where`, `Only`, and `edge.To` are the model that guide is written for. Use the versioned Atlas migrations that page recommends when the schema change has to be reviewed before it runs.

**Choose Bun** when you want an ORM that stays close to SQL on `database/sql`, for PostgreSQL, MySQL, SQL Server, or SQLite, and you want to write the struct and the query builder yourself. `NewSelect`, `Where`, and `Scan` keep the statement visible. `bun.IDB` lets one function accept a database or a transaction. Pick Bun when every deployment is one of those SQL engines.

**Choose DALgo** when the same Go functions must run against more than one store, and a test double counts. `LoadUser` takes `dal.DB`. The checked program passed the database from `dalgo2memory.New` and `SingleWriterProfile`. A production `main` can pass a SQL adapter or [`dalgo2firestore`](https://github.com/dal-go/dalgo2firestore) instead, for the operations that adapter implements. [Switching between PostgreSQL and Firestore](/articles/switch-postgres-to-firestore/) is that wiring. The limit is the intersection of the adapters you actually run: a call the backend cannot do returns `dal.ErrNotSupported`. The MongoDB module is a read-only example of that limit. A window function, a recursive common-table expression, or a Firestore realtime listener belongs on the driver that has it. [When to use DALgo, and when not to](/articles/when-to-use-dalgo/) walks those cases.

**Choose GORM** when the service is a relational model and you want the associations, eager loading, conventions, soft delete, and `AutoMigrate` that its guides document. [DALgo vs GORM](/articles/dalgo-vs-gorm/) is the page for that choice, including where GORM remains the better fit.

A [repository](/articles/go-repository-pattern/) can sit in front of any of these. `Get` and `Save` can call sqlc, ent, Bun, GORM, or DALgo. What DALgo adds, when you need it, is one concrete handle that more than one adapter can implement, including the in-memory one.

## FAQ

### What does dalgo vs sqlc compare?

It compares a database abstraction layer with a SQL code generator. DALgo's README describes application code that accepts `dal.DB`, with an adapter behind it, including an adapter whose store is not a relational database. sqlc's site describes SQL you write and Go that `sqlc generate` emits for the engine in `sqlc.yaml`. The [abstraction-layer article](/articles/go-database-abstraction-layer/) is the longer definition of the layer.

### How do sqlc vs ent differ?

sqlc starts from SQL files. The PostgreSQL tutorial's `GetAuthor` query is a `SELECT` with a name comment, and the generated method takes the id. ent starts from a Go schema of fields and edges, and `go generate` emits the client. The getting-started read is `client.User.Query()`, a `Where` on `user.Name`, and `Only`. Both are aimed at the relational databases their pages name. ent's page also documents graph edges and schema migration. sqlc's tutorial keeps the SQL in the repository as the source of the call sites.

### How do ent vs bun differ?

ent generates a typed entity client from Go schema code, including edges. Bun is a SQL-first ORM on `database/sql`: you write a struct with `bun` tags and call builders such as `NewSelect().Model(user).Where("id = ?", 1).Scan(ctx)`. ent's getting-started page shows SQLite, PostgreSQL, and MySQL, and the CRUD page adds a Gremlin opener. Bun's homepage shows PostgreSQL, MySQL, SQL Server, and SQLite. Choose ent when the generated graph is the model. Choose Bun when the SQL-shaped builder is the model.

### Where does GORM fit in sqlc vs gorm vs ent?

GORM is the full ORM in that trio. Its guides describe associations, hooks, eager loading, and auto migration on a `*gorm.DB`. sqlc keeps the SQL and generates the Go. ent generates an entity graph from a Go schema. DALgo is the database abstraction layer you add to the comparison when the same record calls must also run on a non-SQL store or on the in-memory adapter. [DALgo vs GORM](/articles/dalgo-vs-gorm/) covers the GORM pair. [Go ORM and data-access libraries compared (2026)](/articles/go-orm-comparison-2026/) is the wider survey.

### Can one DALgo read run on memory, SQL, and Firestore?

`LoadUser` above takes `dal.DB`. The program run for this page passed an in-memory database opened with `dalgo2memory.New` and `SingleWriterProfile`. The same function accepts any other value that implements `dal.DB`, which is how the SQL and Firestore adapters are written. The adapter still has to implement the call. A missing capability returns `dal.ErrNotSupported`. SQL still needs the table, and Firestore still has its own client. The [adapter matrix](/adapters/) is the checklist before promising a method on a backend.

## Sources

Public project documentation and repository source, read on 1 December 2026. The DALgo read was compiled and run that day against tag v0.104.2, commit [0702098d](https://github.com/dal-go/dalgo/commit/0702098d56450e93f8e982a3f5c553ac7800cfb7), which was the newest tag on [dal-go/dalgo](https://github.com/dal-go/dalgo) at the time, together with `github.com/dal-go/record` v0.1.5. The run used `dalgo2memory.New` with `SingleWriterProfile`. It stored one user with `SetByID` inside `RunReadwriteTransaction`, read it back with `GetData`, and checked `record.IsNotFound` for a missing id. The sqlc, ent, and bun samples were not executed. This page is not a benchmark.

- [sqlc](https://sqlc.dev/) and [github.com/sqlc-dev/sqlc](https://github.com/sqlc-dev/sqlc), including the [PostgreSQL tutorial](https://docs.sqlc.dev/en/latest/tutorials/getting-started-postgresql.html), the [language-support table](https://docs.sqlc.dev/en/latest/reference/language-support.html), and the [transactions guide](https://docs.sqlc.dev/en/latest/howto/transactions.html). License: [MIT](https://github.com/sqlc-dev/sqlc/blob/main/LICENSE).
- [ent getting started](https://entgo.io/docs/getting-started), [CRUD](https://entgo.io/docs/crud), and [transactions](https://entgo.io/docs/transactions). Source: [ent/ent](https://github.com/ent/ent). License: [Apache 2.0](https://github.com/ent/ent/blob/master/LICENSE).
- [Bun](https://bun.uptrace.dev/), the [ORM guide](https://bun.uptrace.dev/guide/golang-orm.html), and [transactions](https://bun.uptrace.dev/guide/transactions.html). Source: [uptrace/bun](https://github.com/uptrace/bun). License: [LICENSE](https://github.com/uptrace/bun/blob/master/LICENSE).
- [dal-go/dalgo](https://github.com/dal-go/dalgo) v0.104.2, including the README, `dal/collection.go` (`GetData`, `SetByID`, `record.IsNotFound`), and `adapters/dalgo2memory/database.go` (`New`, `FirestoreProfile`, `SingleWriterProfile`, deprecated `NewDB`). License: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [`github.com/dal-go/record`](https://github.com/dal-go/record) v0.1.5, required by that dalgo tag.
- [`@dalgo/core`](https://github.com/dal-go/dalgo-js) from [dal-go/dalgo-js](https://github.com/dal-go/dalgo-js). License: [MIT](https://github.com/dal-go/dalgo-js/blob/main/LICENSE).
- Adapter modules named in the core README and present under github.com/dal-go on 1 December 2026, including [dalgo2sql](https://github.com/dal-go/dalgo2sql), [dalgo2sqlite](https://github.com/dal-go/dalgo2sqlite), [dalgo2postgres](https://github.com/dal-go/dalgo2postgres), [dalgo2firestore](https://github.com/dal-go/dalgo2firestore), and [dalgo2mongodb](https://github.com/dal-go/dalgo2mongodb). The MongoDB README states that writes return `dal.ErrNotSupported`.
- [dal-go/dalgo2redis](https://github.com/dal-go/dalgo2redis), checked on 8 December 2026. The README allowlists native read commands and says writes are not supported. See [Redis in Go with DALgo: the dalgo2redis adapter (read-only)](/adapters/dalgo2redis/).
- [DALgo vs GORM](/articles/dalgo-vs-gorm/), [Database abstraction layer in Go](/articles/go-database-abstraction-layer/), [Repository pattern in Go](/articles/go-repository-pattern/), and [Go ORM and data-access libraries compared (2026)](/articles/go-orm-comparison-2026/).
