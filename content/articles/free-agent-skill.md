---
title: "Free AGENTS.md and AI agent skill for DALgo (Go, TypeScript)"
slug: free-agent-skill
date: 2026-12-23
description: "Copy-pasteable DALgo AGENTS.md and AI coding agent skill for Go and TypeScript: verified imports, transaction patterns, and in-memory test guardrails."
summary: "Copy-pasteable AGENTS.md, CLAUDE.md, and Cursor rules snippets for writing idiomatic DALgo code in Go and @dalgo/core in TypeScript, verified against main."
order: 1
schema: techarticle
dependencies: Go, TypeScript
---

A Database Abstraction Layer (DAL) is a library that sits between application code and a database so business logic can read and write records without calling one vendor's client. [DALgo](/go/) is an [open-source](https://github.com/dal-go/dalgo) DAL for [Go](https://go.dev/) and [TypeScript](https://www.typescriptlang.org/) under the [MIT license](https://github.com/dal-go/dalgo/blob/main/LICENSE), explained in [Database abstraction layer in Go](/articles/go-database-abstraction-layer/). An Application Programming Interface (API) is the set of types and functions a program calls. Create, Read, Update, and Delete (CRUD) are the four basic record operations. Object-Relational Mapping (ORM) is a library pattern that maps language structs or classes to relational database rows, and Structured Query Language (SQL) is the query language relational databases use. An `AGENTS.md` file is a repository-level Markdown instruction file read by AI coding agents so they follow your project's real imports, interfaces, and test patterns instead of guessing.

This page is a free resource you can paste directly into `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/`, or `.github/copilot-instructions.md`. Every package path, interface name, method signature, and error helper below was verified directly against [`dal-go/dalgo`](https://github.com/dal-go/dalgo) (`main`, commit [`ae226952435b`](https://github.com/dal-go/dalgo/commit/ae226952435bd053ba7f6227072526d75660479e)) and [`dal-go/dalgo-js`](https://github.com/dal-go/dalgo-js) (`main`, commit [`75f0efac695d`](https://github.com/dal-go/dalgo-js/commit/75f0efac695d9d890670fca9e294ccce9b50c4df)) on 23 December 2026.

## Go DALgo snippet for AGENTS.md

Paste the block below into your Go repository's `AGENTS.md` (or `CLAUDE.md` / `.cursor/rules/dalgo.mdc`). It keeps agents on the real `dal-go/dalgo` and `dal-go/record` APIs and prevents common hallucinations such as invented ORM struct tags, driver imports in domain packages, or deprecated test constructors.

```markdown
## DALgo (Go) database rules

### Verified module imports
- Core interfaces and transactions: `github.com/dal-go/dalgo/dal`
- Keys, records, and not-found checks: `github.com/dal-go/record`
- In-memory adapter for unit tests: `github.com/dal-go/dalgo/adapters/dalgo2memory`
- Columnar recordsets (when working with tabular results): `github.com/dal-go/dalgo/recordset`

### Core patterns
- Accept `dal.DB`, `dal.ReadSession`, `dal.ReadTransaction`, or `dal.ReadwriteTransaction` in business logic instead of vendor database clients.
- Use `*record.Key` (`record.NewKeyWithID`) and `record.Record` (`record.NewRecordWithData`), or define a typed collection handle with `dal.CollectionOf[K, T]()` where `T` implements `CollectionName() string`.
- Perform all writes (`Insert`, `Set`, `Update`, `Delete`) inside `db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error { ... })`.
- Perform grouped reads inside `db.RunReadonlyTransaction(ctx, func(ctx context.Context, tx dal.ReadTransaction) error { ... })`, or single reads through `dal.ReadSession` (which `dal.DB` embeds).
- Check missing records with `record.IsNotFound(err)` or `errors.Is(err, record.ErrRecordNotFound)`. Check unsupported adapter operations with `errors.Is(err, dal.ErrNotSupported)`.
- Test domain and repository code against `dalgo2memory.New(dalgo2memory.FirestoreProfile())` and `dalgo2memory.New(dalgo2memory.SingleWriterProfile())` using `go test` before wiring a production adapter.

### Do not
- Do not import database driver or adapter packages (such as `database/sql`, `cloud.google.com/go/firestore`, `go.mongodb.org/mongo-driver`, or `dalgo2*` adapters) into domain or business-logic packages; construct adapters only in `main`, composition-root wiring, or tests.
- Do not invent `dal.Key`, `dal.Record`, or `dal.ReadWriteTransaction` (capital W). Keys and records live in `github.com/dal-go/record`, and the transaction interface is `dal.ReadwriteTransaction` (lowercase w).
- Do not invent ORM struct tags, auto-migration methods, or schema-sync calls; DALgo is a database abstraction layer, not an ORM.
- Do not call deprecated `dalgo2memory.NewDB()` in new tests; call `dalgo2memory.New(...)` with an explicit `dalgo2memory.Profile`.
- Do not assume every adapter supports writes or transactions. Check `https://dalgo.io/adapters/status.json` (each adapter's `go.status` and `go.capabilities`, such as `"readonly"` vs `"implemented"` with `"crud"` and `"transactions"`) before targeting an adapter.
```

A minimal Go repository function and in-memory test following those rules looks like this:

```go
package todos

import (
	"context"

	"github.com/dal-go/dalgo/dal"
	"github.com/dal-go/record"
)

type Todo struct {
	Title string
	Done  bool
}

func (Todo) CollectionName() string { return "todos" }

var Todos = dal.CollectionOf[string, Todo]()

func CompleteTodo(ctx context.Context, db dal.DB, id string) (Todo, error) {
	var updated Todo
	err := db.RunReadwriteTransaction(ctx, func(ctx context.Context, tx dal.ReadwriteTransaction) error {
		todo, err := Todos.GetData(ctx, tx, id)
		if err != nil {
			return err
		}
		todo.Done = true
		if err := Todos.SetByID(ctx, tx, id, todo); err != nil {
			return err
		}
		updated = todo
		return nil
	})
	return updated, err
}

func IsMissing(err error) bool {
	return record.IsNotFound(err)
}
```

For full runnable tests using `dalgo2memory.New` with `dalgo2memory.FirestoreProfile()` and `dalgo2memory.SingleWriterProfile()`, see [Testing Go database code without mocks](/articles/test-go-without-database-mocks/).

## TypeScript @dalgo/core snippet for AGENTS.md

For TypeScript and browser repositories that use [`@dalgo/core`](https://github.com/dal-go/dalgo-js) ([MIT license](https://github.com/dal-go/dalgo-js/blob/main/LICENSE)), paste this block into `AGENTS.md`, `CLAUDE.md`, or `.cursor/rules/`. The package is published on npm at version `0.9.0` (Node >=20, ECMAScript module).

```markdown
## DALgo (TypeScript / @dalgo/core) database rules

### Verified package imports
- Core contracts and builders: `@dalgo/core` (`key`, `Key`, `collection`, `collectionGroup`, `Database`, `ReadSession`, `QueryExecutor`, `WriteSession`, `ReadwriteTransaction`, `RecordSnapshot`, `StructuredQuery`, `QueryPage`, `DalgoError`, `NotFoundError`, `AlreadyExistsError`, `UnsupportedError`, `CapabilityAware`, `isCapabilityAware`).

### Core patterns
- Accept `Database` (or narrow `ReadSession` / `QueryExecutor`) in application and domain modules instead of vendor SDKs.
- Build hierarchical keys with `key("spaces", spaceId)` and `parent.child("items", itemId)`, or scope a typed collection with `collection<T>("items").in(parentKey)`.
- Build immutable structured queries with `todos.query().where("done", "==", false).orderBy("rank").limit(20).build()` and run them via `db.query(...)` (which returns `QueryPage<T>`).
- Narrow `RecordSnapshot<T>` on `snapshot.exists` before reading `snapshot.data`.
- Perform all writes (`insert`, `set`, `update`, `delete`) inside `db.runReadwriteTransaction(async (tx) => { ... })`. TypeScript `Database` has no separate read-only transaction method; reads run on `Database` or inside the read-write callback.
- Discover optional database capabilities at runtime with `isCapabilityAware(db)` and `await db.capabilities()` rather than branching on engine names.

### Do not
- Do not assume `@dalgo/core` connects to a database by itself; it ships no database SDK. Import adapters (such as `@dalgo/indexeddb` or `@dalgo/firestore`) only in entry-point wiring or tests.
- Do not invent ORM decorators, schema generators, or SQL query builders on `@dalgo/core`.
- Do not assume every TypeScript adapter supports writes, offsets, or transactions. Check `https://dalgo.io/adapters/status.json` (each adapter's `typescript.status` and `typescript.capabilities`) and the adapter's README before calling an operation.
```

See [DALgo for TypeScript](/typescript/) and [Database abstraction layer for TypeScript: @dalgo/core](/articles/typescript-database-abstraction/) for the full walkthrough and adapter table.

## How to install the snippet in your repository

Pick the file your coding agents read, or keep one canonical `AGENTS.md` and point other tools to it:

| Tool | File path | Notes |
| --- | --- | --- |
| Codex, Cursor, GitHub Copilot, and AGENTS.md-compatible agents | `AGENTS.md` | Place at the repository root, or in a subdirectory (for example `internal/storage/AGENTS.md`) for scoped rules. |
| Claude Code | `CLAUDE.md` | Paste the snippet directly or add a line referencing `AGENTS.md` so you maintain one copy. |
| Cursor project rules | `.cursor/rules/dalgo.mdc` | Add `globs: ["**/*.go"]` or `globs: ["**/*.ts"]` frontmatter so Cursor loads the rule only when editing matching files. |
| GitHub Copilot | `.github/copilot-instructions.md` | Paste the Go or TypeScript block into your repository-wide instructions file. |

## Checklist for verifying agent-generated DALgo code

Even with an `AGENTS.md` rule in place, verify every generated change before merging:

1. **Run `go test` against the in-memory adapter.** Exercise every new Go function by calling `dalgo2memory.New` with `dalgo2memory.FirestoreProfile()` and `dalgo2memory.SingleWriterProfile()`. `FirestoreProfile()` catches read-after-write ordering bugs inside `RunReadwriteTransaction` and optimistic-concurrency conflicts without needing a live database server.
2. **Audit domain-package imports.** Run `go list -f '{{.Imports}}' ./internal/...` (or your domain package paths) and confirm that no database driver or `dalgo2*` adapter package leaked out of `main` or wiring packages.
3. **Check transaction and error discipline.** Confirm that every write in Go runs inside `RunReadwriteTransaction` and checks `record.IsNotFound(err)`, and that every write in TypeScript runs inside `runReadwriteTransaction` and narrows `RecordSnapshot<T>` on `exists`.
4. **Verify target adapter capabilities.** Open [`/adapters/status.json`](/adapters/status.json) or the [adapter matrix](/adapters/) and confirm that the adapter you plan to wire in production lists `"implemented"` (not `"readonly"`) and includes `"crud"` and `"transactions"` if your code writes.

## FAQ

### Where do I put an AGENTS.md snippet for DALgo?

Put it in an `AGENTS.md` file at the root of your repository so every coding agent that reads `AGENTS.md` picks it up automatically. In a monorepo with both Go and TypeScript services, you can place the Go block in `services/api/AGENTS.md` and the TypeScript block in `apps/web/AGENTS.md` so each agent sees only the rules for the language it is editing.

### Does this work with Cursor, Claude Code, and GitHub Copilot?

Yes. The snippets are plain Markdown with no vendor-specific syntax. Cursor reads `AGENTS.md` and `.cursor/rules/*.mdc` files, Claude Code reads `CLAUDE.md` (which can include or reference `AGENTS.md`), and GitHub Copilot reads `AGENTS.md` and `.github/copilot-instructions.md`.

### Does DALgo have an official MCP server or skill?

No. As of 23 December 2026, neither [`dal-go/dalgo`](https://github.com/dal-go/dalgo) nor [`dal-go/dalgo-js`](https://github.com/dal-go/dalgo-js), nor any other repository in the `dal-go` GitHub organization, publishes an official Model Context Protocol (MCP) server or packaged application-developer skill. The `dal-go/dalgo` repository does contain its own `AGENTS.md`, `CLAUDE.md`, and `.github/agents/` files, which are contributor instructions for developing the DALgo library itself rather than rules for applications that import DALgo. The snippets on this page provide the application-level rules you can copy into your own repository.

## Sources

All package paths, types, method signatures, and adapter status fields on this page were checked on 23 December 2026 against public source repositories and site data:

- [`dal-go/dalgo`](https://github.com/dal-go/dalgo) (`main`, commit [`ae226952435b`](https://github.com/dal-go/dalgo/commit/ae226952435bd053ba7f6227072526d75660479e), [MIT license](https://github.com/dal-go/dalgo/blob/main/LICENSE)): `go.mod`, `dal/db_database.go`, `dal/session.go`, `dal/transaction.go`, `dal/collection.go`, `dal/errors.go`, `dal/tx_*.go`, `recordset/`, and `adapters/dalgo2memory/database.go`.
- [`dal-go/dalgo-js`](https://github.com/dal-go/dalgo-js) (`main`, commit [`75f0efac695d`](https://github.com/dal-go/dalgo-js/commit/75f0efac695d9d890670fca9e294ccce9b50c4df), `@dalgo/core` `0.9.0`, [MIT license](https://github.com/dal-go/dalgo-js/blob/main/LICENSE)): `package.json`, `src/index.ts`, `src/database.ts`, `src/key.ts`, `src/collection.ts`, `src/record.ts`, `src/query.ts`, `src/errors.ts`, and `src/capabilities.ts`.
- [DALgo adapter status JSON](/adapters/status.json) (schema version 2, audit date `2026-11-01`) and [adapter matrix](/adapters/).
- [DALgo for Go](/go/), [DALgo for TypeScript](/typescript/), [Database abstraction layer in Go](/articles/go-database-abstraction-layer/), [Database abstraction layer for TypeScript: @dalgo/core](/articles/typescript-database-abstraction/), and [Testing Go database code without mocks](/articles/test-go-without-database-mocks/).
