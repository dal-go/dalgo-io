---
title: "PostgreSQL in Go with DALgo: the dalgo2postgres adapter"
slug: dalgo2postgres
date: 2026-12-03
updated: 2026-12-28
description: "Golang PostgreSQL with DALgo: dalgo2postgres opens a Postgres DSN in Go and gives records, queries, transactions, and schema through dal.DB."
summary: dalgo2postgres is the PostgreSQL-specific DALgo driver for Go. It opens a server with pgx, wraps dalgo2sql to provide dal.DB, forces the postgres query dialect, and adds PostgreSQL schema introspection, DDL, and concurrent connections.
order: 3
schema: techarticle
repo: https://github.com/dal-go/dalgo2postgres
matrix: postgresql
---

[DALgo](/) is an [open-source](https://github.com/dal-go/dalgo) database abstraction layer for [Go](https://go.dev/) and TypeScript; the Go module is [`github.com/dal-go/dalgo`](https://github.com/dal-go/dalgo). A DAL, short for [database abstraction layer](/articles/go-database-abstraction-layer/), is a library that sits between application code and a database so the program can store and load records without calling one vendor's client; [Wikipedia](https://en.wikipedia.org/wiki/Database_abstraction_layer) uses the same name. An adapter, or driver in this module's own wording, is the package that implements that interface for one kind of store. [PostgreSQL](https://www.postgresql.org/docs/) is a relational database server that stores rows in tables. [SQL](https://en.wikipedia.org/wiki/SQL), short for Structured Query Language, is the language relational databases use for queries. A DSN, short for data source name, is the connection string the driver opens. [`dalgo2postgres`](https://github.com/dal-go/dalgo2postgres) is the [MIT-licensed](https://github.com/dal-go/dalgo2postgres/blob/main/LICENSE) PostgreSQL adapter for DALgo: it opens that server and returns a [`dal.DB`](https://pkg.go.dev/github.com/dal-go/dalgo/dal#DB). [CRUD](https://en.wikipedia.org/wiki/Create,_read,_update_and_delete), short for create, read, update, and delete, names the four record operations on that handle. [DDL](https://en.wikipedia.org/wiki/Data_definition_language), short for data definition language, is the SQL that creates, alters, and drops tables and indexes. An [ORM](https://en.wikipedia.org/wiki/Object%E2%80%93relational_mapping), short for object-relational mapping, is a library that turns language objects into rows of a relational database and back.

This page is the reference for the Go module [`github.com/dal-go/dalgo2postgres`](https://github.com/dal-go/dalgo2postgres), a golang database client for PostgreSQL and a golang DAO that stores records through `dal.DB`. A DAO, short for data access object, is the small type that loads and stores one kind of record. The [adapter matrix](/adapters/) lists what the PostgreSQL row implements. [Database abstraction layer in Go](/articles/go-database-abstraction-layer/) defines this layer and shows an opener for this adapter. [Repository pattern in Go](/articles/go-repository-pattern/) puts a smaller interface in front of `dal.DB`. [Database transactions in Go](/articles/go-database-transactions/) is the read-only and read-write closure. [Switching between PostgreSQL and Firestore in Go](/articles/switch-postgres-to-firestore/) runs the same record calls on PostgreSQL and on Firestore. [SQLite in Go with DALgo: pure-Go dalgo2sqlite adapter](/adapters/dalgo2sqlite/) is the in-process SQL adapter. A read-only MongoDB option is [MongoDB in Go with DALgo: the dalgo2mongodb adapter](/adapters/dalgo2mongodb/). [DALgo vs GORM](/articles/dalgo-vs-gorm/) is the head-to-head with GORM. A broader survey of Go data-access libraries is in [Go ORM and data-access libraries compared (2026)](/articles/go-orm-comparison-2026/). The [quickstart](/quickstart/) and the [FAQ](/faq/) are the shorter product pages.

## What dalgo2postgres is

The module README calls dalgo2postgres a PostgreSQL-specific DALgo driver. It wraps [`github.com/dal-go/dalgo2sql`](https://github.com/dal-go/dalgo2sql) to provide the `dal.DB` surface — transactions, a recordset reader, and Get, Set, Insert, and Delete — and adds PostgreSQL-native implementations of:

- structured queries, compiled by dalgo2sql's typed PostgreSQL compiler, with every value bound and every name quoted
- [`dbschema.SchemaReader`](https://pkg.go.dev/github.com/dal-go/dalgo/dbschema) — schema introspection through `information_schema`, `pg_catalog`, and `pg_indexes`
- [`dbschema.SourceViewReader`](https://pkg.go.dev/github.com/dal-go/dalgo/dbschema) — ordered view columns and normalized view-definition metadata for the configured schema
- [`dbschema.NativeAccessReader`](https://pkg.go.dev/github.com/dal-go/dalgo/dbschema) — the roles that can reach a table natively, with privileges, sources, and coverage
- [`ddl.SchemaModifier`](https://pkg.go.dev/github.com/dal-go/dalgo/ddl) and [`ddl.Applier`](https://pkg.go.dev/github.com/dal-go/dalgo/ddl) — PostgreSQL `CREATE TABLE`, `CREATE INDEX`, `DROP TABLE`, and `ALTER TABLE`
- [`dal.ConcurrencyAware`](https://pkg.go.dev/github.com/dal-go/dalgo/dal) — `SupportsConcurrentConnections()` returns true, because PostgreSQL accepts concurrent connections from multiple goroutines and processes

`*Database` embeds `dal.ConcurrencyAvailable` and satisfies `dal.DB`. Construct it with `NewDatabase` or `NewDatabaseWithOptions`, and close it when you are finished. `Close` closes the underlying `*sql.DB`.

The facts on this page were checked against [dalgo2postgres v0.11.13](https://github.com/dal-go/dalgo2postgres/tree/v0.11.13) (commit `76b1df076077dff2cbbc1888b72325174dc2158d` on `main`), which depends on [dalgo](https://github.com/dal-go/dalgo/tree/9774060631dbd7ce7058f4126f7fb765aba0a491) `v0.104.3-0.20261201100404-9774060631db`, [dalgo2sql v0.32.9](https://github.com/dal-go/dalgo2sql/tree/v0.32.9), [record](https://github.com/dal-go/record/tree/a7001b3b931a632709c54222e51c49aaa1605991) `v0.1.6-0.20261201094123-a7001b3b931a`, and [github.com/jackc/pgx/v5 v5.10.0](https://github.com/jackc/pgx/tree/v5.10.0). A short create, read, update, and delete program compiled with `CGO_ENABLED=0` against those versions on 3 December 2026. `NewDatabase` pings the server at construction time, so that program was not executed against a live PostgreSQL instance.

## The PostgreSQL driver: pgx

dalgo2postgres registers [`github.com/jackc/pgx/v5/stdlib`](https://pkg.go.dev/github.com/jackc/pgx/v5/stdlib) and opens the database with `sql.Open("pgx", dsn)`. The [pgx v5.10.0 README](https://github.com/jackc/pgx/blob/v5.10.0/README.md) calls pgx a pure Go driver and toolkit for PostgreSQL, and says it includes an adapter for the standard `database/sql` interface. The dalgo2postgres package comment and README both state that this build uses `CGO_ENABLED=0`. Official PostgreSQL documentation is at [postgresql.org/docs](https://www.postgresql.org/docs/). Connection strings are documented in the [PostgreSQL libpq connection page](https://www.postgresql.org/docs/current/libpq-connect.html). The README's minimal example uses a URL of the form `postgres://user:pass@localhost:5432/mydb?sslmode=disable`.

## Install and constructors

```text
go get github.com/dal-go/dalgo2postgres
```

`NewDatabase(dsn)` opens the server with pgx, pings so a bad DSN or a server that cannot be reached fails at construction time, wraps the `*sql.DB` with `dalgo2sql.NewDatabase`, and returns a `*Database`. A failure to open or reach the server is a `*dalgo2postgres.ConnectionError`. Optional `Option` values choose the schema the schema reader inspects (`WithSchema`, default `"public"`) and how names are matched and written (`WithIdentifierMode`).

`NewDatabaseWithOptions(dsn, schema, opts)` is the same path with a `dal.Schema` and `dalgo2sql.DbOptions`. Use it to name each collection's primary-key columns. The README says those recordset options are required for Insert, Get, and Delete with `map[string]any` data. The primary-key list is what the check uses, and that check does not look at whether the record data is a map or a typed struct. An insert whose id is only in the key fails when the list is empty: dalgo2sql returns `primary key is not defined for recordset users: the ID of the record's key has no column to be written to`. Get returns an error that the primary key is not defined in that case. Delete uses the column `ID` when no recordset is declared, and refuses a declared recordset that names no primary key. The listing registers `users` with `id` as that column.

Three fields of `opts` are replaced whatever the caller set: `Placeholder` is always `dalgo2sql.PlaceholderDollar` (`$1`, `$2`, …), `StructuredQueryDialect` is always `"postgres"`, and `IdentifierCase` is the mode resolved below. `IsAlreadyExists` is set to `dalgo2postgres.IsAlreadyExists` only when the caller leaves it nil. That hook reports a `*pgconn.PgError` whose SQLSTATE is `23505` (`unique_violation`), which the [PostgreSQL error-codes appendix](https://www.postgresql.org/docs/current/errcodes-appendix.html) lists as a unique-constraint violation, so an insert of an existing key matches `record.IsAlreadyExists`.

`IdentifierFoldLower` is the default. It lower-cases every name before quoting it, which is also what this package's DDL stores, so `Name` and `name` are the same column on a database this package created. `WithIdentifierMode` set to `IdentifierExact`, or `DbOptions.IdentifierCase` set to `IdentifierCaseExact`, writes names as spelled, inside quotes, for databases whose tables were created with mixed-case names. Giving both spellings with different modes is an error, returned before the constructor connects. The README says not to put a field mask or an access check on a folding handle unless the names it compares are folded first.

## How structured queries are compiled

Structured queries are compiled by [dalgo2sql](https://github.com/dal-go/dalgo2sql)'s typed PostgreSQL compiler, not by a second query engine inside dalgo2postgres. `NewDatabase` and `NewDatabaseWithOptions` force `DbOptions.StructuredQueryDialect` to `"postgres"` whatever the caller passes, including the empty string, `"sqlite"`, and `"mysql"`. With that dialect, filtering, ordering, grouping, aggregation, and joins run on the server. Every constant is a bound argument and every name is double-quoted. The legacy text emitter, which writes values into the SQL text, is not reachable through these constructors.

A caller's own compiler is refused. `DbOptions.NativeStructuredQueryCompiler`, `NativeJoinEligibility`, and `NativeJoinHintTranslator` make the constructor return an error before it connects. The package comment says the database would otherwise declare the dialect's capabilities and then send the statement to a compiler that promised neither the bound arguments nor the quoted names.

`*Database` declares what the dialect runs on the server (`dal.QueryCapabilitiesProvider`, `dal.NativeJoinProvider`, and `dal.JoinFieldsProvider`). The README's server list is filters, `ORDER BY`, `LIMIT`, `OFFSET`, `GROUP BY` and `HAVING` with `COUNT`, `SUM`, `AVG`, `MIN`, and `MAX`, arithmetic, select-all with exclusions, and joins whose `ON` pair has the same type category. A query with a subquery is read by DALgo's own engine over plain statements. `FIRST` and `LAST` are refused. A derived source is refused. The [dalgo2postgres README](https://github.com/dal-go/dalgo2postgres) is the list of those limits, each pinned by a test in that module.

Key reads and writes (`Get`, `Exists`, `Set`, `Insert`, `Update`, `Delete`, and their multi forms) are a separate path. They accept a plain identifier of at most 63 bytes, written unquoted, so PostgreSQL folds it to lower case. Any other name is refused with an error that matches `dalgo2sql.ErrUnsafeName` before a statement is sent. A recordset for a key read is found only under the collection name exactly as the key spells it, with no folding.

## Schema, DDL, and transactions

`*Database` implements `dbschema.SchemaReader`. `ListCollections`, `DescribeCollection`, `ListIndexes`, `ListConstraints`, and `ListReferrers` read one PostgreSQL schema, the configured one (`WithSchema`, default `"public"`), through `information_schema`, `pg_catalog`, and `pg_indexes`. `ListSchemas`, `ListSchemaCollections`, and `ListSchemaViews` are methods of this adapter. `ListViews` lists views and materialized views. `ListSourceViews` implements `dbschema.SourceViewReader`: ordered column names and PostgreSQL's normalized `pg_get_viewdef` text, as metadata, without executing the view SQL. `ReadNativeAccess` implements `dbschema.NativeAccessReader` for PostgreSQL 13 and later. The README says an older server answers a `*dbschema.NotSupportedError`, and that the result is an inventory of roles and privileges, not an authorization decision. `RunReadonlySchemaTransaction` runs schema reads on one read-only transaction.

`*Database` also implements `ddl.SchemaModifier`, and `postgresAlterApplier` implements `ddl.Applier` for one `AlterCollection` call. `CreateCollection` issues `CREATE TABLE` and any `CREATE INDEX` from the collection definition, inside one transaction. `DropCollection` issues `DROP TABLE`. `AlterCollection` applies add, drop, rename, and modify operations, including `CREATE INDEX` and `DROP INDEX`, and a column type change is `ALTER TABLE … ALTER COLUMN … TYPE`. `SupportsTransactionalDDL()` returns true. Names that are not plain identifiers, or that are longer than 63 bytes after lower-casing, are refused with an error that matches `dalgo2sql.ErrUnsafeName` before the transaction begins. Application code can call [`ddl.CreateCollection`](https://pkg.go.dev/github.com/dal-go/dalgo/ddl) with a `dal.DB` that implements `SchemaModifier`, which is how the example's `EnsureUsersTable` helper works. On a handle that is not a schema modifier, that helper returns a `*dbschema.NotSupportedError`.

Transactions use the same callback workers as the rest of DALgo. `RunReadonlyTransaction` and `RunReadwriteTransaction` on `*Database` call the embedded `dal.DB`. The constructors assign that field to `dal.NewDB` wrapped around the dalgo2sql backend, so a read-write callback's writes run DALgo's validation and before-save hooks before the adapter sees them. At [dalgo2sql v0.32.9](https://github.com/dal-go/dalgo2sql/blob/v0.32.9/database.go), `RunReadonlyTransaction` appends `TxWithReadonly` and begins a `database/sql` transaction with `ReadOnly` set, unless a previous begin on that handle failed with `sql: driver does not support read-only transactions`, in which case it begins again with `ReadOnly` false. The callback still receives a `dal.ReadTransaction`, which has no write methods. `RunReadwriteTransaction` begins with an empty `sql.TxOptions`. If the options mark the transaction read-only, it returns an error and does not begin. `finishTransaction` commits when the callback returns no error, rolls back when it returns one, and rolls back a callback that panics or ends its goroutine with `runtime.Goexit`. The callback runs once. This path does not retry it. [Database transactions in Go](/articles/go-database-transactions/) is that closure next to `database/sql`, pgx `BeginFunc`, and Firestore. PostgreSQL's own transaction behaviour is the [PostgreSQL tutorial](https://www.postgresql.org/docs/current/tutorial-transactions.html).

`Get` is available on `dal.DB` itself. `Set`, `Insert`, `Upsert`, `Delete`, and `Update` also exist on `*Database`, but `UpdateRecord` at the database level returns `dal.ErrNotImplementedYet`. The method comment says to use `Update` with an explicit key, or `UpdateRecord` inside `RunReadwriteTransaction`, where the transaction object supports it. A plain `dal.DB` is a read session, so `GetData` can take it directly. Writes take a `dal.WriteSession`, which a plain `dal.DB` is not, so `InsertWithID`, `SetByID`, `UpdateByID`, and `DeleteByID` run inside `RunReadwriteTransaction`.

## A short CRUD example

The listing below opens PostgreSQL through both constructors, creates a `users` table, and runs insert, get, set, update, and delete inside a read-write transaction, plus one read inside a read-only transaction. It compiled with `CGO_ENABLED=0` against dalgo2postgres v0.11.13 on 3 December 2026. It was not executed against a live server, because `NewDatabase` pings at construction time.

DDL lower-cases quoted names, so the columns declared as `Name` and `Email` are stored as `name` and `email`. Key writes send the exported Go field names unquoted, and PostgreSQL folds those to the same lower-case identifiers. The README says typed clients round-trip because JSON unmarshalling is case-insensitive. A raw map of stored names shows the folded names.

```go
package store

import (
	"context"

	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/dalgo/dbschema"
	"github.com/dal-go/dalgo/ddl"
	"github.com/dal-go/dalgo2postgres"
	"github.com/dal-go/dalgo2sql"
	"github.com/dal-go/record"
	"github.com/dal-go/record/update"
)

// User is stored in the users table. SQL adapters write the exported field names as column names.
// The id is the record key, not a field of User.
// dalgo2postgres DDL lower-cases quoted names, so Name and Email are stored as name and email.
type User struct {
	Name  string
	Email string
}

func (User) CollectionName() string { return "users" }

var Users = dal.CollectionOf[string, User]()

// OpenPostgres opens PostgreSQL. NewDatabase is the minimal constructor.
// The caller closes the returned database.
func OpenPostgres(dsn string) (*dalgo2postgres.Database, error) {
	return dalgo2postgres.NewDatabase(dsn)
}

// OpenPostgresWithRecordsets names the users primary key.
// Recordset options define that column. The README requires them for
// Insert, Get, and Delete with map[string]any data. Insert and Get need
// the same primary-key definition for a typed struct: without it, an insert
// whose id is only in the key returns
// "primary key is not defined for recordset users".
// The caller closes the returned database.
func OpenPostgresWithRecordsets(dsn string) (*dalgo2postgres.Database, error) {
	return dalgo2postgres.NewDatabaseWithOptions(dsn, dal.NewSchema(nil, nil), dalgo2sql.DbOptions{
		Recordsets: map[string]*dalgo2sql.Recordset{
			"users": dalgo2sql.NewRecordset("users", dalgo2sql.Table, []dal.FieldRef{dal.Field("id")}),
		},
	})
}

func EnsureUsersTable(ctx context.Context, db dal.DB) error {
	return ddl.CreateCollection(ctx, db, dbschema.CollectionDef{
		Name: "users",
		Fields: []dbschema.FieldDef{
			{Name: "id", Type: dbschema.String, Nullable: false},
			{Name: "Name", Type: dbschema.String, Nullable: false},
			{Name: "Email", Type: dbschema.String, Nullable: false},
		},
		PrimaryKey: []dal.FieldName{"id"},
	})
}

func CreateUser(ctx context.Context, db dal.DB, id string, user User) error {
	return db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		_, err := Users.InsertWithID(ctx, tx, id, user)
		return err
	})
}

func LoadUser(ctx context.Context, db dal.DB, id string) (User, error) {
	return Users.GetData(ctx, db, id)
}

func SaveUser(ctx context.Context, db dal.DB, id string, user User) error {
	return db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		return Users.SetByID(ctx, tx, id, user)
	})
}

func RenameUser(ctx context.Context, db dal.DB, id, name string) error {
	return db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		return Users.UpdateByID(ctx, tx, id, []update.Update{update.ByFieldName("Name", name)})
	})
}

func RemoveUser(ctx context.Context, db dal.DB, id string) error {
	return db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		return Users.DeleteByID(ctx, tx, id)
	})
}

func ReadOnlyLoad(ctx context.Context, db dal.DB, id string) (User, error) {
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

func Missing(err error) bool {
	return record.IsNotFound(err)
}
```

## When to choose PostgreSQL

Choose PostgreSQL when the service needs a networked database server, concurrent writers, or PostgreSQL SQL. `SupportsConcurrentConnections()` is true on this adapter. [Switching between PostgreSQL and Firestore in Go](/articles/switch-postgres-to-firestore/) shows this constructor and what still differs when the same records move to Firestore.

Choose [dalgo2sqlite](/adapters/dalgo2sqlite/) when the database should live in-process: a local application, an embedded store, or a test that wants a real SQL engine in a temporary file or in memory. That adapter reports a single writer. Choose [dalgo2firestore](https://github.com/dal-go/dalgo2firestore) when the product is a Cloud Firestore document store; [Firestore in Go: CRUD and transactions with DALgo](/articles/go-firestore-tutorial/) is that walkthrough. A read-only MongoDB option is [MongoDB in Go with DALgo: the dalgo2mongodb adapter](/adapters/dalgo2mongodb/); that module reads through `dal.DB` and does not write. A read-only Redis option is [Redis in Go with DALgo: the dalgo2redis adapter (read-only)](/adapters/dalgo2redis/); that module runs an allowlist of native read commands and does not write.

DALgo does not hide every engine difference. A refused name comes back as an error that matches `dalgo2sql.ErrUnsafeName`. Database-level `UpdateRecord` returns `dal.ErrNotImplementedYet`. A query the PostgreSQL compiler declines may run in DALgo's engine, or it may be refused, as the README lists. [When to use DALgo, and when not to](/articles/when-to-use-dalgo/) is the wider limit list.

## Capability summary

The [adapter matrix](/adapters/#adapter-postgresql) is the inventory. Its Go source inventory lists these capabilities as implemented: point-read, structured-query, native-sql, crud, transactions, and schema, with the limit "Native PostgreSQL dialect and server semantics apply." The runtime table on that same row leaves Read, Write, Queries, Transactions, and Schema discovery unverified, because those cells have not been audited for the matrix's runtime contract. This page does not add capabilities to that row. The TypeScript cell is absent. The inventory says no dedicated implementation was found in the audited DALgo organization, core, or monorepo, and that this is not a global nonexistence claim.

## FAQ

### What is dalgo2postgres?

dalgo2postgres is the PostgreSQL-specific DALgo adapter for Go. It opens a PostgreSQL server with pgx, wraps dalgo2sql to implement `dal.DB`, forces the `postgres` structured-query dialect, and adds PostgreSQL schema introspection, DDL, and concurrent connections. The module is [`github.com/dal-go/dalgo2postgres`](https://github.com/dal-go/dalgo2postgres).

### How do I open a PostgreSQL database with DALgo?

Call `dalgo2postgres.NewDatabase(dsn)` when you do not pass per-collection primary-key columns. Call `NewDatabaseWithOptions(dsn, schema, dalgo2sql.DbOptions{Recordsets: ...})` to define those columns. The README requires them for Insert, Get, and Delete with `map[string]any` data. Insert and Get need that primary-key definition for a typed struct as well: without it, an insert whose id is only in the key returns `primary key is not defined for recordset users`. Both constructors ping the server and force the `postgres` dialect. Close the returned `*Database`.

### Does dalgo2postgres compile structured queries on the server?

Yes, for the queries dalgo2sql's typed PostgreSQL compiler accepts. Filtering, ordering, grouping, aggregation, and joins run on the server, with values bound and names quoted. The constructors force the dialect to `"postgres"` and refuse a native compiler override, so a structured query does not use the legacy text emitter. Subqueries are read by DALgo's engine. The module README lists what is refused.

### When should I use PostgreSQL instead of SQLite or Firestore?

Use dalgo2postgres when the service needs a PostgreSQL server, concurrent writers, or PostgreSQL SQL. Use [dalgo2sqlite](/adapters/dalgo2sqlite/) for an in-process SQLite file or memory database. Use dalgo2firestore when the product is Cloud Firestore. The same domain functions can sit on `dal.DB` in each case, with table DDL on the SQL adapters and a Firestore client lifecycle on Firestore.

## Sources

Public module documentation and source, checked on 3 December 2026.

- [dal-go/dalgo2postgres](https://github.com/dal-go/dalgo2postgres) v0.11.13, commit `76b1df076077dff2cbbc1888b72325174dc2158d`, including `NewDatabase`, `NewDatabaseWithOptions`, `RunReadonlyTransaction`, `RunReadwriteTransaction`, `ListSourceViews`, `ReadNativeAccess`, schema and DDL types, and the `github.com/jackc/pgx/v5/stdlib` driver registration (`sql.Open("pgx", dsn)`, `CGO_ENABLED=0`). License: [MIT](https://github.com/dal-go/dalgo2postgres/blob/main/LICENSE).
- [dal-go/dalgo](https://github.com/dal-go/dalgo) commit `9774060631dbd7ce7058f4126f7fb765aba0a491` (the pseudo-version dalgo2postgres v0.11.13 requires), [dal-go/dalgo2sql](https://github.com/dal-go/dalgo2sql) v0.32.9 commit `39dfae44c06c518be9861c40d45ffb3ae848c8ef` (`RunReadonlyTransaction`, `RunReadwriteTransaction`, `finishTransaction`), [dal-go/record](https://github.com/dal-go/record) commit `a7001b3b931a632709c54222e51c49aaa1605991`. DALgo license: [MIT](https://github.com/dal-go/dalgo/blob/main/LICENSE).
- [github.com/jackc/pgx](https://github.com/jackc/pgx) v5.10.0, commit `7293fb11125be0373a92f716683f2d494f6fd4b0`. The [v5.10.0 README](https://github.com/jackc/pgx/blob/v5.10.0/README.md) calls pgx a pure Go driver and toolkit for PostgreSQL and documents the `database/sql` adapter. This module imports `github.com/jackc/pgx/v5/stdlib`.
- [PostgreSQL documentation](https://www.postgresql.org/docs/), including [connection strings](https://www.postgresql.org/docs/current/libpq-connect.html), the [transaction tutorial](https://www.postgresql.org/docs/current/tutorial-transactions.html), and the [error-codes appendix](https://www.postgresql.org/docs/current/errcodes-appendix.html) (`23505`).
- [Adapter matrix](/adapters/) PostgreSQL row, and the dalgo2postgres README on the forced `"postgres"` dialect, quoted names, bound values, and the refused native-compiler fields.
