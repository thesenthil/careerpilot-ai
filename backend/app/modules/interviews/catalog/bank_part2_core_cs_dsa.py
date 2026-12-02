"""Original Interview Bank Part 2: Data, CS Core, DSA & APIs (80 questions across 8 topics)."""

from __future__ import annotations

from app.modules.interviews.catalog.bank_part1_languages_web import _build
from app.modules.interviews.catalog.categories_personas import QuestionSeed

_ROLES_BE = ("Backend Engineer", "Software Engineer")
_ROLES_DATA = ("Backend Engineer", "Data Engineer", "Software Engineer")

_SQL = _build(
    "sql",
    "technical",
    _ROLES_DATA,
    [
        (
            "sql-execution-order",
            "Logical Execution Order",
            "easy",
            "intern",
            (
                "Explain the logical evaluation order of SQL clauses (`SELECT`, `FROM`, "
                "`WHERE`, `GROUP BY`, `HAVING`, `ORDER BY`, `LIMIT`)."
            ),
            "FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT",
            "Why WHERE cannot filter aliases/aggregates",
            "HAVING filters groups",
            "Thinking SQL runs SELECT first",
            "Using SELECT aliases inside WHERE predicates",
            "Can PostgreSQL sort by a SELECT alias in ORDER BY?",
            "How do window functions fit cleanly?",
            (
                "Understanding SQL's logical order explains why `WHERE` filters raw rows while "
                "`HAVING` filters grouped aggregates."
            ),
            (
                "Filter `status = 'completed'` in `WHERE` before `GROUP BY`, then keep `HAVING "
                "COUNT(*) >= 2`."
            ),
        ),
        (
            "sql-joins-nulls",
            "JOIN Types & NULL Semantics",
            "easy",
            "fresher",
            (
                "Contrast `INNER JOIN`, `LEFT JOIN`, and `FULL OUTER JOIN`, and show why `WHERE "
                "right_tbl.col = ...` turns a LEFT JOIN inner."
            ),
            "Left outer preserves unmatched rows as NULL",
            "Filtering right columns in `WHERE` drops NULLs",
            "Place right-table filters in `ON`",
            "Filtering `LEFT JOIN` right columns inside `WHERE` accidentally",
            "Using `= NULL` instead of `IS NULL`",
            "Explain anti-join pattern (`WHERE right.id IS NULL`).",
            "Why avoid `NOT IN` when subqueries can emit NULL?",
            (
                "`LEFT JOIN` keeps parent rows without matches; moving right-table conditions "
                "into `ON` preserves unmatched rows."
            ),
            (
                "Use `NOT EXISTS` instead of `NOT IN` whenever nullable columns exist, avoiding "
                "SQL three-valued logic traps."
            ),
        ),
        (
            "sql-window-functions",
            "Window Functions vs GROUP BY",
            "medium",
            "entry",
            (
                "Compare `GROUP BY` aggregations with window functions (`RANK`, `DENSE_RANK`, "
                "`ROW_NUMBER`, `SUM() OVER`)."
            ),
            "Window preserves per-row granularity",
            "`PARTITION BY` groups without collapsing rows",
            "RANK gaps vs DENSE_RANK contiguous",
            "Assuming window functions reduce row counts like GROUP BY",
            "Using window aliases in WHERE instead of CTE/subquery",
            "Compute Top-2 salaries per department cleanly.",
            "Explain running totals with `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`.",
            (
                "Window functions compute rankings and moving aggregates across partitions "
                "while preserving every detail row."
            ),
            (
                "Wrap `ROW_NUMBER() OVER (PARTITION BY dept ORDER BY salary DESC) AS rn` in a "
                "CTE and filter `rn <= 2`."
            ),
        ),
        (
            "sql-ctes-subqueries",
            "CTEs vs Correlated Subqueries",
            "medium",
            "entry",
            (
                "Contrast non-recursive `WITH` CTEs, correlated subqueries, and `WITH "
                "RECURSIVE` hierarchy traversal."
            ),
            "Readability & step-by-step decomposition",
            "Correlated re-evaluates per outer row",
            "Recursive base UNION ALL step",
            "Writing infinite recursive CTEs without depth/cycle guards",
            "Thinking CTEs always materialize in Postgres 12+ (inlined by default)",
            "How query an org chart manager hierarchy?",
            "Explain `EXISTS` short-circuiting.",
            (
                "CTEs make complex queries readable; `EXISTS` short-circuits cleanly on first "
                "match instead of materializing full joins."
            ),
            (
                "Use `WITH dept_avg AS (...)` to compute per-department averages once cleanly "
                "before comparing employees."
            ),
        ),
        (
            "sql-btree-indexes",
            "B-Tree Composite Indexes",
            "medium",
            "mid",
            (
                "Given composite index `(user_id, created_at DESC)`, which queries use the "
                "index efficiently and which skip it?"
            ),
            "Leftmost prefix rule",
            "`WHERE user_id = ? ORDER BY created_at DESC` avoids sort",
            "Wrapping indexed cols in functions breaks index",
            "Assuming indexing `created_at` helps `WHERE EXTRACT(YEAR FROM created_at) = 2026`",
            "Over-indexing write-heavy tables blindly",
            "Explain covering index (`INCLUDE`) index-only scans.",
            "Contrast B-Tree vs GIN vs HNSW.",
            (
                "Composite B-Tree indexes satisfy queries anchored on the leftmost leading "
                "columns and matching sort order."
            ),
            (
                "Write range predicates `created_at >= '2026-01-01'` cleanly instead of "
                "wrapping the indexed column in a function."
            ),
        ),
        (
            "sql-pagination",
            "Offset vs Keyset Pagination",
            "medium",
            "mid",
            (
                "Why does `OFFSET 100000 LIMIT 20` degrade on large tables, and how does "
                "cursor/keyset pagination fix it?"
            ),
            "OFFSET scans and discards N rows",
            "Keyset `WHERE (created_at, id) < (?, ?)` uses index seek",
            "Handles live insertions without duplicates",
            "Assuming OFFSET skips rows instantaneously without scanning",
            "Omitting tie-breaker `id` in cursor keyset",
            "When is OFFSET acceptable for small UI tables?",
            "Design deterministic cursor tuple sorting.",
            (
                "Large `OFFSET` forces O(N) work every page; keyset pagination seeks in O(log "
                "N) stably even as rows insert."
            ),
            (
                "Track `(last_created_at, last_id)` as the next-page cursor and filter with "
                "tuple comparison."
            ),
        ),
        (
            "sql-query-tuning",
            "`EXPLAIN ANALYZE` Diagnosis",
            "hard",
            "senior",
            (
                "You inspect `EXPLAIN ANALYZE` on a slow query and see `Seq Scan` or wildly "
                "wrong row estimates. What do you inspect next?"
            ),
            "Estimated vs actual rows mismatch",
            "Stale `ANALYZE` statistics",
            "N+1 query loops vs eager JOIN/selectinload",
            "Looking only at `EXPLAIN` plan without `ANALYZE` actual timings",
            "Adding random indexes without reading filter selectivity",
            "When IS a Seq Scan faster than an Index Scan?",
            "Contrast Nested Loop vs Hash Join vs Merge Join.",
            (
                "Mismatched row estimates cause bad join plans; outdated stats, low "
                "selectivity, or function-wrapped predicates trigger scans."
            ),
            (
                "Inspect buffers/actual rows, run `ANALYZE`, eliminate N+1 ORM loops, and "
                "verify index usage on join/filter keys."
            ),
        ),
        (
            "sql-injection",
            "Parameterized Queries & Dynamic Order",
            "easy",
            "intern",
            (
                "Why do prepared parameterized queries stop SQL injection, and how do you "
                "safely handle dynamic `ORDER BY` columns?"
            ),
            "Driver separates SQL syntax tree from data literals",
            "Allowlist `ORDER BY` column/direction maps",
            "Identifiers cannot be parameterized",
            "Using f-strings `'WHERE email = ' + email` directly",
            "Passing user sort strings directly into `text(f'ORDER BY {col}')`",
            "Explain why `LIKE '%' + q + '%'` still needs parameterization.",
            "How does CareerPilot SQL sandbox isolate learner SQL?",
            (
                "Parameters bind data values outside SQL parsing; dynamic table/column sorting "
                "MUST map strictly through server allowlists."
            ),
            (
                "Look up `SORT_COLUMNS[sort_key]` from a fixed dictionary rather than "
                "interpolating user strings."
            ),
        ),
        (
            "sql-dedup-upsert",
            "UPSERT & Deduplication",
            "medium",
            "entry",
            (
                "Show how to deduplicate rows safely or perform idempotent writes using `INSERT "
                "... ON CONFLICT DO UPDATE`."
            ),
            "Unique constraint backs atomic upsert",
            "Avoid race condition check-then-insert",
            "`ROW_NUMBER()` partition deletes dupes",
            "Doing `SELECT` then `INSERT` without unique constraints under concurrency",
            "Leaving stale duplicates before adding unique index",
            "Compare `DO NOTHING` vs `DO UPDATE`.",
            "How avoid deadlock on concurrent batch upserts?",
            (
                "Atomic `ON CONFLICT` upserts enforce uniqueness inside the DB without TOCTOU "
                "race bugs across app workers."
            ),
            (
                "Create a unique index on `(user_id, topic_slug)` and use `ON CONFLICT "
                "(user_id, topic_slug) DO UPDATE`."
            ),
        ),
        (
            "sql-null-aggregates",
            "Aggregate & NULL Edge Cases",
            "easy",
            "fresher",
            (
                "Explain `COUNT(*)` vs `COUNT(col)` vs `COUNT(DISTINCT col)` and how `AVG(col)` "
                "treats NULLs."
            ),
            "`COUNT(*)` counts rows; `COUNT(col)` skips NULL",
            "`AVG` divides by non-NULL count only",
            "`COALESCE` explicit fallback",
            "Assuming `AVG(salary)` treats NULL salary as `0`",
            "Writing `SUM(a) / COUNT(*)` when nulls exist",
            "Contrast `COUNT(DISTINCT x)` performance on huge sets.",
            "How handle empty group division by zero (`NULLIF`)?",
            (
                "SQL aggregates (except `COUNT(*)`) silently skip NULL values; use "
                "`COALESCE(col, 0)` only when zero is intended."
            ),
            "Protect denominator expressions cleanly via `numerator / NULLIF(denominator, 0)`.",
        ),
    ],
)

_DBMS = _build(
    "dbms",
    "technical",
    _ROLES_BE,
    [
        (
            "dbms-acid",
            "ACID Guarantees",
            "easy",
            "intern",
            (
                "Explain Atomicity, Consistency, Isolation, and Durability in an RDBMS with a "
                "concrete bank-transfer example."
            ),
            "All-or-nothing commit/rollback (Atomicity)",
            "Invariants/FKs enforced (Consistency)",
            "Committed writes survive crashes via WAL",
            "Equating Consistency solely with eventual replication",
            "Confusing Atomicity with Isolation",
            "What role does the Write-Ahead Log (WAL) play?",
            "How can a bug still happen if balance check runs outside transactions?",
            (
                "ACID pairs crash-safe WAL durability and atomic rollback with relational "
                "constraints and concurrency isolation."
            ),
            (
                "Wrap debit + credit inside one transaction checking `balance >= amount` "
                "atomically (`FOR UPDATE` or atomic `WHERE`)."
            ),
        ),
        (
            "dbms-isolation-levels",
            "Isolation Levels & Anomalies",
            "hard",
            "mid",
            (
                "Contrast Dirty Read, Non-Repeatable Read, Phantom Read, and Write Skew across "
                "Isolation Levels in PostgreSQL."
            ),
            "READ COMMITTED per-statement snapshot",
            "REPEATABLE READ prevents phantoms in PG MVCC",
            "SERIALIZABLE (SSI) prevents write skew",
            (
                "Repeating textbook claims that REPEATABLE READ allows phantoms in PostgreSQL "
                "(PG blocks them)"
            ),
            "Ignoring write skew under snapshot isolation",
            "Explain the classic on-call doctor Write Skew anomaly.",
            "When retry serialization errors (`40001`) cleanly?",
            (
                "PostgreSQL uses MVCC snapshots; `READ COMMITTED` sees fresh commits per query "
                "while `REPEATABLE READ` freezes transaction snapshot."
            ),
            (
                "Use `SERIALIZABLE` or explicit row locking (`SELECT ... FOR UPDATE`) when "
                "invariants span multiple rows."
            ),
        ),
        (
            "dbms-mvcc",
            "MVCC vs Two-Phase Locking",
            "hard",
            "senior",
            (
                "How does Multi-Version Concurrency Control (MVCC) let readers never block "
                "writers, and what is the VACUUM cost?"
            ),
            "Row versions (`xmin`/`xmax`) per snapshot",
            "Readers never take shared read locks",
            "Dead tuples require `VACUUM` cleanup",
            "Assuming MVCC updates rows in-place like simple locks",
            "Disabling autovacuum causing bloat & XID wraparound",
            "Contrast HOT updates vs normal tuple updates.",
            "Why keep transactions short under MVCC?",
            (
                "MVCC stores multiple tuple versions so concurrent reads stay lock-free, at the "
                "expense of dead-tuple cleanup via VACUUM."
            ),
            (
                "Never hold idle transactions open during slow HTTP/LLM calls because they "
                "block autovacuum from reclaiming tuples."
            ),
        ),
        (
            "dbms-normalization",
            "1NF, 2NF, 3NF, BCNF vs Denorm",
            "easy",
            "fresher",
            "Explain 1NF, 2NF, 3NF, and when intentional denormalization makes sense.",
            "Atomic values (1NF), full PK dependency (2NF), zero transitive deps (3NF)",
            "Reduces update anomalies",
            "Read-heavy JSONB/snapshots",
            "Creating comma-separated columns (`'python,sql'`) violating 1NF",
            "Over-normalizing analytics logs causing 12-way joins",
            "Give an example of an Update Anomaly in unnormalized data.",
            "Why store JSONB snapshots alongside normalized versions?",
            (
                "Normalization eliminates redundant facts and update anomalies; controlled "
                "denormalization snapshots immutable history cleanly."
            ),
            (
                "Normalize core user/question/session entities while storing immutable "
                "`snapshot_json` on version tables."
            ),
        ),
        (
            "dbms-deadlocks",
            "Deadlocks & Lock Ordering",
            "medium",
            "mid",
            (
                "How does a database deadlock occur, how does Postgres detect it, and how do "
                "you prevent deadlocks in application code?"
            ),
            "Circular wait across two transactions locking A->B vs B->A",
            "Deadlock detector aborts victim tx",
            "Consistent lock acquisition ordering",
            "Thinking lock timeouts are the same as deadlock prevention",
            "Updating batch rows in arbitrary client order",
            "How does `SELECT ... FOR UPDATE SKIP LOCKED` build job queues safely?",
            "Explain `NOWAIT`.",
            (
                "Deadlocks arise when transactions grab locks in opposing orders; canonical "
                "sort order breaks circular waits."
            ),
            (
                "Sort target IDs identically before locking multiple rows, and catch deadlock "
                "retries cleanly."
            ),
        ),
        (
            "dbms-bplustree",
            "B+Tree Internals",
            "medium",
            "mid",
            (
                "Why do databases favor B+Trees over binary search trees or hash indexes for "
                "general storage engines?"
            ),
            "High fan-out minimizes disk/page seeks (3-4 hops)",
            "All values in linked leaf pages",
            "Fast range scans (`BETWEEN`, `<`)",
            "Claiming hash indexes support sorted range queries cleanly",
            "Thinking balanced BST fits disk block I/O efficiently",
            "Contrast clustered vs non-clustered (heap + index) storage in InnoDB vs PostgreSQL.",
            "Explain page splits.",
            (
                "Wide B+Tree nodes match 8KB/16KB OS pages and link leaves sequentially, making "
                "range scans and lookups blazing fast."
            ),
            (
                "Leaf sibling pointers let range predicates scan contiguous leaf pages instead "
                "of re-descending the tree."
            ),
        ),
        (
            "dbms-sharding-partitioning",
            "Partitioning vs Sharding",
            "medium",
            "mid",
            (
                "Compare PostgreSQL table partitioning (`RANGE` by date) against horizontal "
                "multi-node sharding."
            ),
            "Partitioning splits one table inside single instance",
            "Sharding distributes across nodes (cross-shard joins hard)",
            "Shard key hotspot risks",
            "Jumping to complex cross-node sharding before indexing/partitioning",
            "Picking monotonically increasing timestamps as hash shard key",
            "How does partition pruning speed up time-series queries?",
            "Explain resharding complexity.",
            (
                "Start with indexing, read replicas, and local partitioning; shard across "
                "servers only when single-node writes saturate."
            ),
            (
                "Partition large audit/telemetry tables monthly so dropping expired retention "
                "is an instant metadata operation."
            ),
        ),
        (
            "dbms-n-plus-one",
            "N+1 Query Problem",
            "easy",
            "intern",
            (
                "What is the N+1 query problem in ORMs like SQLAlchemy, and how do "
                "`selectinload` and `joinedload` solve it?"
            ),
            "1 query for parents + N lazy queries per child",
            "Async SQLAlchemy `MissingGreenlet` prevention",
            "`selectinload` emits `WHERE id IN (...)`",
            "Using `joinedload` carelessly with pagination `LIMIT` duplicating parent rows",
            "Relying on implicit lazy loading in async sessions",
            "When prefer `selectinload` over `joinedload` for 1-to-many lists?",
            "How spot N+1 in structured telemetry?",
            (
                "ORMs trigger N hidden round-trips when iterating relationships; explicit eager "
                "loading collapses N queries into 1–2."
            ),
            "Use `selectinload` for collections and avoid `joinedload` on paginated list queries.",
        ),
        (
            "dbms-cap-pacelc",
            "CAP & PACELC Tradeoffs",
            "medium",
            "mid",
            "State the CAP and PACELC theorems cleanly with real examples of CP vs AP systems.",
            "Under Partition (P): choose Consistency or Availability",
            "Else (E): trade Latency vs Consistency",
            "Single-node Postgres isn't distributed CP/AP",
            "Claiming you can have C, A, and P simultaneously during network splits",
            "Forgetting latency tradeoff in normal operation (PACELC)",
            "Why keep auth/payments CP while analytics/caches tolerate AP?",
            "Explain quorum `W + R > N`.",
            (
                "Network partitions are unavoidable in distributed DBs: choose strict state "
                "(`CP`) or continued writes (`AP`) cleanly."
            ),
            (
                "Authoritative user balances/consents need strong consistency; Redis feed "
                "caches tolerate brief staleness."
            ),
        ),
        (
            "dbms-vector-pgvector",
            "Vector Search & `pgvector` HNSW",
            "medium",
            "mid",
            (
                "Compare exact flat cosine similarity vs `pgvector` HNSW indexes when ranking "
                "memories or jobs."
            ),
            "Exact O(N) vs approximate HNSW sub-linear graph search",
            "Cosine `<=>` distance & normalized vectors",
            "Hybrid pre-filtering risks",
            (
                "Putting selective `WHERE user_id = ?` BEFORE HNSW returning fewer than K "
                "results (`hnsw.iterative_scan`)"
            ),
            "Storing mismatching embedding dimensions",
            "Why filter by `user_id` strictly so HNSW never returns another tenant's data?",
            "Compare IVFFlat vs HNSW.",
            (
                "HNSW constructs hierarchical proximity graphs for fast ANN search while "
                "maintaining single-DB transactional consistency."
            ),
            (
                "Pair `user_id` tenancy isolation with normalized 384-dim `all-MiniLM-L6-v2` "
                "embeddings in PostgreSQL."
            ),
        ),
    ],
)

_OS = _build(
    "operating_systems",
    "technical",
    _ROLES_BE,
    [
        (
            "os-process-vs-thread",
            "Process vs Thread",
            "easy",
            "intern",
            (
                "Compare OS processes and threads regarding memory isolation, context switching "
                "overhead, and failure blast radius."
            ),
            "Isolated virtual address space per process",
            "Shared heap/code, private stack/registers per thread",
            "TLB flush cost on process switch",
            "Saying threads have completely isolated heaps",
            "Forgetting a segfault in one thread crashes the whole process",
            "Explain Inter-Process Communication (pipes, shared memory, sockets).",
            "Contrast user-space coroutines vs OS threads.",
            (
                "Processes isolate address spaces safely across untrusted workloads; threads "
                "share memory cheaply within one app."
            ),
            (
                "Sandboxed code workers MUST isolate via processes/containers/namespaces, never "
                "threads."
            ),
        ),
        (
            "os-virtual-memory",
            "Virtual Memory & Paging",
            "medium",
            "entry",
            (
                "Explain how Virtual Memory, Page Tables, and the TLB map virtual addresses to "
                "physical RAM frames."
            ),
            "Page tables + MMU translation",
            "TLB hardware cache accelerates lookups",
            "Page faults load swap/demand pages",
            "Confusing segmentation with fixed-size paging",
            "Ignoring thrashing when active working set > RAM",
            "Explain Copy-on-Write (`fork()`) efficiency.",
            "What triggers a `SIGSEGV` protection fault?",
            (
                "Virtual memory isolates each process cleanly in contiguous address spaces "
                "while mapping pages dynamically onto physical frames."
            ),
            (
                "`fork()` marks parent/child pages read-only and copies pages lazily only upon "
                "modification."
            ),
        ),
        (
            "os-locks-semaphores",
            "Mutex vs Semaphore & Spinlocks",
            "medium",
            "entry",
            (
                "Contrast a Mutex, a Counting Semaphore, and a Spinlock, including when "
                "spinning hurts single-core performance."
            ),
            "Ownership on mutex vs signaling count on semaphore",
            "Spinlock busy-waits vs OS sleep context switch",
            "Priority inversion risk",
            "Claiming any thread can unlock a strict Mutex safely",
            "Using spinlocks around slow disk/network I/O",
            "What is priority inheritance?",
            "Compare read-write locks vs mutexes.",
            (
                "Mutexes protect critical sections with ownership; semaphores coordinate N "
                "resource slots; spinlocks suit ultra-short kernel waits."
            ),
            "In user space, sleeping mutexes avoid burning CPU cycles under contention.",
        ),
        (
            "os-scheduling",
            "CPU Scheduling & Starvation",
            "easy",
            "fresher",
            (
                "Compare Round Robin, Shortest Job First, and Multi-Level Feedback Queue (MLFQ) "
                "scheduling."
            ),
            "Latency/fairness vs throughput tradeoffs",
            "Time quantum sizing",
            "Aging prevents starvation",
            (
                "Setting Round Robin quantum tiny (high context-switch overhead) or huge "
                "(degrades to FCFS)"
            ),
            "Ignoring starvation in priority queues",
            "How does MLFQ favor interactive I/O tasks automatically?",
            "Contrast preemptive vs cooperative scheduling.",
            (
                "Modern OS schedulers (like Linux EEVDF/CFS) balance interactive responsiveness "
                "and fair CPU share without starving long tasks."
            ),
            "Priority aging gradually boosts waiting tasks so background jobs still progress.",
        ),
        (
            "os-cgroups-namespaces",
            "Linux Namespaces & Cgroups",
            "hard",
            "mid",
            (
                "How do Linux Namespaces and Cgroups isolate containers, and why do cgroup v1 "
                "vs v2 differences affect sandboxes?"
            ),
            "Namespaces isolate visibility (PID, NET, MNT, USER)",
            "Cgroups enforce CPU/RAM/PID caps",
            "cgroup v1 per-controller vs v2 unified tree",
            "Thinking Docker containers are full hardware hypervisor VMs",
            "Running untrusted containers with `--privileged` disabling isolation",
            "Why does CareerPilot keep Judge0 disabled on WSL2 cgroup v2?",
            "Compare containers vs microVMs (Firecracker).",
            (
                "Namespaces hide host resources while Cgroups prevent fork bombs and OOM "
                "exhaustion; microVMs add separate kernel boundaries."
            ),
            (
                "Never mount `--privileged` recklessly; check host kernel cgroup compatibility "
                "before enabling untrusted execution."
            ),
        ),
        (
            "os-deadlock-coffman",
            "Deadlock Conditions (Coffman)",
            "easy",
            "fresher",
            (
                "Name the 4 Coffman conditions required for a deadlock and show how systems "
                "break at least one in practice."
            ),
            "Mutual Exclusion, Hold-and-Wait, No Preemption, Circular Wait",
            "Breaking Circular Wait via lock ordering",
            "Try-lock backoff",
            "Naming only 2 or 3 conditions",
            "Assuming killing one thread frees locks safely without cleanup",
            "Contrast deadlock avoidance (Banker's) vs detection/prevention.",
            "Give a practical lock-ordering example.",
            (
                "All four Coffman conditions must hold simultaneously; canonical resource "
                "ordering cleanly breaks circular wait."
            ),
            "Always lock resources in deterministic ascending ID order across concurrent workers.",
        ),
        (
            "os-system-calls",
            "User Mode vs Kernel Mode",
            "medium",
            "entry",
            (
                "What happens at the CPU privilege level when an application invokes a `read()` "
                "or `open()` system call?"
            ),
            "Ring 3 unprivileged to Ring 0 trap/syscall",
            "Pointer/permission checks in kernel",
            "Kernel page-cache read + copy back",
            "Thinking user apps touch disk controllers directly",
            "Calling tiny 1-byte `read()` syscalls in a tight unbuffered loop",
            "How does `mmap()` reduce user/kernel copies?",
            "Contrast library call vs syscall.",
            (
                "Syscalls switch privilege safely via trap instructions so the OS enforces file "
                "permissions and hardware safety."
            ),
            (
                "Buffered I/O (`BufferedReader`/64KB chunks) amortizes syscall context-switch "
                "overhead dramatically."
            ),
        ),
        (
            "os-io-multiplexing",
            "Blocking I/O vs `epoll` / `select`",
            "hard",
            "mid",
            (
                "Explain why `epoll` (Linux) / `kqueue` (BSD/macOS) scales far better than "
                "`select()` or `poll()` for 10,000 sockets."
            ),
            "`select` O(N) bitmask scan + 1024 FD cap",
            "`epoll` kernel callback tracks ready descriptors O(1)",
            "Edge vs level triggered",
            "Thinking `epoll` eliminates all data copies across sockets",
            "Blocking an `epoll` loop with synchronous computation",
            "Compare Reactor vs Proactor (`io_uring`) models.",
            "Tie `epoll` cleanly back to `uvicorn` / `asyncio`.",
            (
                "`epoll` returns only active sockets in O(k ready) instead of re-scanning "
                "10,000 idle connections every tick."
            ),
            (
                "Python `asyncio` and Node `libuv` register sockets directly on "
                "`epoll`/`kqueue`/`IOCP` underneath."
            ),
        ),
        (
            "os-zombie-orphan",
            "Zombie & Orphan Processes",
            "easy",
            "intern",
            (
                "Distinguish Zombie processes from Orphan processes in Unix/Linux and explain "
                "how `wait()` prevents zombie accumulation."
            ),
            "Zombie finished execution awaiting parent `wait()` exit status",
            "Orphan adopted by PID 1/subreaper",
            "Process table PID exhaustion",
            "Trying `kill -9` on a Zombie process (it is already dead!)",
            "Spawning child workers without reaping exit status",
            "Why matters PID 1 signal/reaper hygiene in Docker containers?",
            "Explain `SIGCHLD`.",
            (
                "Zombies retain minimal PID/exit-status slots until parent calls `waitpid()`; "
                "killing a zombie directly does nothing."
            ),
            "Container PID 1 (`tini` / `--init`) reaps orphaned zombie descendants cleanly.",
        ),
        (
            "os-memory-oom",
            "Memory Leaks & OOM Killer",
            "medium",
            "mid",
            (
                "How does Linux OOM Killer select a process to terminate, and how do you "
                "investigate gradual RSS memory growth?"
            ),
            "Virtual commit vs Resident Set Size (RSS)",
            "`oom_score` + container cgroup limit (`OOMKilled` 137)",
            "`tracemalloc`/heap profiling",
            "Confusing allocated virtual memory with physical RSS RAM",
            "Assuming GC languages never hit OOMKilled",
            "What happens if an ML model loads weights in every worker vs shared/bounded cache?",
            "Monitor `free` RAM before loading Speech models.",
            (
                "Exceeding container/system memory budgets triggers kernel `SIGKILL` (`137`) "
                "abruptly without Python/Node shutdown hooks."
            ),
            (
                "Bound cache sizes, cap concurrent jobs, and verify available RAM cleanly "
                "before loading heavy ML runtimes."
            ),
        ),
    ],
)

_NET = _build(
    "computer_networks",
    "technical",
    _ROLES_BE,
    [
        (
            "net-tcp-handshake",
            "TCP 3-Way Handshake & Teardown",
            "easy",
            "intern",
            (
                "Trace the TCP 3-way handshake, sequence/ACK numbers, and why `TIME_WAIT` "
                "exists during connection close."
            ),
            "SYN -> SYN-ACK -> ACK",
            "4-way FIN teardown",
            "`TIME_WAIT` (2*MSL) guards delayed duplicate packets",
            "Thinking both sides close in 2 packets instead of 4",
            "Setting `SO_LINGER` dangerously discarding buffered writes",
            "Explain TCP Half-Open / SYN flood & SYN cookies.",
            "How does HTTP Keep-Alive avoid repeated handshakes?",
            (
                "TCP guarantees reliable ordered streams using sequence ACKs and preserves "
                "`TIME_WAIT` briefly so stale packets expire."
            ),
            (
                "Reuse HTTP persistent connections (`httpx.AsyncClient`) to amortize TCP + TLS "
                "handshake latency."
            ),
        ),
        (
            "net-tcp-vs-udp",
            "TCP vs UDP & QUIC/HTTP3",
            "easy",
            "fresher",
            (
                "Contrast TCP and UDP with real use cases, and explain what QUIC (HTTP/3) "
                "improves over TCP+TLS."
            ),
            "Reliable ordered flow/congestion control vs datagrams",
            "Head-of-line blocking in TCP packets",
            "QUIC multiplexes streams over UDP+TLS1.3",
            "Saying UDP is never used for voice/video calls",
            "Claiming UDP guarantees zero packet drops cleanly",
            "Compare WebSocket (TCP) vs WebRTC (UDP/SRTP/ICE) for real-time audio.",
            "Explain 0-RTT connection setup.",
            (
                "TCP guarantees byte order (causing HoL stalls on packet loss); UDP/WebRTC "
                "drops late frames to keep live audio crisp."
            ),
            (
                "Turn-based JSON/audio uploads use HTTPS/WebSockets over TCP; sub-second media "
                "streams favor WebRTC/QUIC."
            ),
        ),
        (
            "net-dns-flow",
            "DNS Resolution Flow",
            "easy",
            "intern",
            (
                "Walk through what happens when a user types `api.careerpilot.ai` cleanly in a "
                "browser DNS lookup."
            ),
            "Browser/OS cache -> Recursive resolver -> Root -> TLD -> Authoritative NS",
            "TTL caching",
            "A/AAAA/CNAME records",
            "Saying the root server stores every domain IP",
            "Setting 24-hour TTL right before an emergency server IP migration",
            "Why care about DNS resolution in SSRF defense?",
            "Explain DNS rebinding attacks.",
            (
                "Hierarchical DNS delegation resolves hostnames globally via cached TTL records "
                "down to authoritative servers."
            ),
            (
                "SSRF validators MUST resolve host IPs right before connecting and block DNS "
                "resolving to `127.0.0.1`/`169.254.169.254`."
            ),
        ),
        (
            "net-tls-https",
            "TLS Handshake & Certificates",
            "medium",
            "entry",
            (
                "Trace a TLS 1.3 handshake cleanly: how do asymmetric certificates establish "
                "fast symmetric encryption?"
            ),
            "Server cert chain verification (CA)",
            "Diffie-Hellman (ECDHE) key exchange -> shared symmetric AES/ChaCha key",
            "Forward secrecy",
            "Thinking asymmetric RSA encrypts the entire HTTP payload directly",
            "Disabling `verify=False` TLS checks in production",
            "Compare TLS 1.2 vs TLS 1.3 RTT latency.",
            "Explain Certificate Authority chain vs self-signed dev certs.",
            (
                "Asymmetric signatures prove server identity while ephemeral DH creates a fast "
                "symmetric session key per connection."
            ),
            (
                "Never disable TLS certificate validation in external API clients; forward "
                "secrecy protects past traffic if keys leak."
            ),
        ),
        (
            "net-http-versions",
            "HTTP/1.1 vs HTTP/2 vs WebSockets",
            "medium",
            "entry",
            (
                "Contrast HTTP/1.1, HTTP/2 multiplexing, Server-Sent Events (SSE), and "
                "bidirectional WebSockets."
            ),
            "HTTP/1.1 6-connection HoL limit vs HTTP/2 single-conn frames",
            "SSE unidirectional server push",
            "WebSocket full-duplex upgrade (`101`)",
            "Opening WebSockets when simple SSE or REST POST suffices",
            "Assuming HTTP/2 eliminates TCP-level packet head-of-line blocking",
            "Why do load balancers timeout idle WebSockets?",
            "Design heartbeat pings cleanly.",
            (
                "HTTP/2 multiplexes concurrent REST frames; SSE handles server-to-client token "
                "streams; WebSockets allow full-duplex frames."
            ),
            (
                "Use WebSockets for interactive voice turn streaming with JSON heartbeats and "
                "clean fallback to REST POST."
            ),
        ),
        (
            "net-congestion-flow",
            "Flow Control vs Congestion Control",
            "hard",
            "mid",
            (
                "Differentiate TCP Flow Control (`rwnd` receiver window) from Congestion "
                "Control (`cwnd` network capacity)."
            ),
            "`rwnd` prevents fast sender overflowing slow receiver buffer",
            "`cwnd` prevents router queue drops (AIMD/CUBIC/BBR)",
            "`min(rwnd, cwnd)` limits in-flight",
            "Mixing up receiver buffer limits with router link congestion",
            "Ignoring slow-start ramp on short connections",
            "Explain Nagle's algorithm vs `TCP_NODELAY` on interactive apps.",
            "Why matters `rwnd=0` backpressure?",
            (
                "Receiver window protects app memory while congestion window probes bottleneck "
                "network bandwidth safely."
            ),
            (
                "Enable `TCP_NODELAY` on latency-sensitive WebSockets so tiny audio/control "
                "frames aren't buffered 40–200ms."
            ),
        ),
        (
            "net-cors-preflight",
            "CORS & Reverse Proxies",
            "medium",
            "entry",
            (
                "Why do browsers send `OPTIONS` CORS preflights, and why does adding "
                "`nginx`/reverse proxy often simplify CORS?"
            ),
            "SOP protection on cross-origin reads/headers (`Authorization`, `x-trace-id`)",
            "Preflight check before mutating/custom headers",
            "Same-origin proxy removes cross-origin split",
            (
                "Saying CORS stops `curl` or attackers from calling APIs (it only guards "
                "browser cross-origin reads)"
            ),
            "Putting wildcard `*` with cookies",
            "List headers that do NOT trigger CORS preflight.",
            "Why expose custom headers explicitly?",
            (
                "CORS protects users' browser sessions from unauthorized cross-origin web "
                "scripts—it is NOT an authentication mechanism."
            ),
            (
                "Keep strict `allow_origins` on FastAPI and expose custom headers like "
                "`x-trace-id` cleanly."
            ),
        ),
        (
            "net-lb-layers",
            "L4 vs L7 Load Balancing & Sticky Sessions",
            "medium",
            "mid",
            (
                "Contrast L4 TCP Load Balancers vs L7 HTTP Reverse Proxies, especially for "
                "stateless REST vs stateful WebSockets."
            ),
            "L4 forwards raw TCP packets quickly",
            "L7 inspects paths, headers, TLS termination, rate limits",
            "Stateless JWT vs WS connection affinity",
            "Storing user sessions in a single server's RAM without Redis behind L7 LB",
            "Terminating WebSocket connections cleanly on deploy",
            "Explain health checks vs readiness probes.",
            "How do WebSockets reconnect gracefully across L7 deploys?",
            (
                "L7 proxies route by URL, terminate TLS, and enforce headers; stateless APIs + "
                "Redis allow seamless scaling."
            ),
            (
                "Persist interview turn state in PostgreSQL/Redis so reconnecting a WebSocket "
                "restores session state seamlessly."
            ),
        ),
        (
            "net-ssrf-protection",
            "SSRF Defense in HTTP Clients",
            "hard",
            "mid",
            (
                "Walk through how Server-Side Request Forgery (SSRF) exploits URL importers and "
                "how to block it completely."
            ),
            "Blocks private RFC1918, loopback, link-local `169.254.169.254`",
            "Validate EVERY redirect target (`follow_redirects=False` loop)",
            "Verify resolved IP + schemes",
            "Checking only string `url.startswith('https://')` without resolving IP",
            "Following `302 -> http://127.0.0.1` blindly",
            "Explain decimal/IPv6 localhost obfuscation (`::1`, `2130706433`).",
            "Why check socket IP directly?",
            (
                "URL fetchers can expose internal cloud metadata or localhost ports if "
                "redirects and resolved IPs aren't inspected."
            ),
            (
                "Disable automatic redirects, validate every hop via `ipaddress` rules, and "
                "forbid non-HTTP(S) schemes cleanly."
            ),
        ),
        (
            "net-latency-math",
            "Latency Breakdown & Keep-Alives",
            "easy",
            "fresher",
            (
                "Break down why one uncached HTTPS API call from browser to server takes >200ms "
                "vs cached local calls."
            ),
            "DNS lookup + TCP SYN + TLS RTT + server compute + payload serialization",
            "Connection reuse drops TCP+TLS overhead",
            "Payload compression",
            "Blaming slow app queries exclusively without checking network RTT",
            "Creating a fresh `AsyncClient` per request in loops",
            "Measure TTFA (Time-To-First-Audio) in voice interviews.",
            "How keep STT->LLM->TTS fast?",
            (
                "Reusing pooled HTTP connections, concise prompts, and fast-tier models keeps "
                "turn response under target latency."
            ),
            (
                "Share persistent `httpx` pools and route interactive turns cleanly to "
                "`gemini-3.5-flash-lite`."
            ),
        ),
    ],
)

_OOP = _build(
    "oop",
    "technical",
    _ROLES_BE,
    [
        (
            "oop-solid",
            "SOLID Principles in Practice",
            "medium",
            "entry",
            (
                "Explain all 5 SOLID principles using concrete backend/service refactoring "
                "examples rather than vague definitions."
            ),
            "SRP, Open/Closed, Liskov Substitution, ISP, Dependency Inversion",
            "Adapters satisfy Protocols without breaking callers",
            "Testability gain",
            "Forcing huge interfaces onto tiny providers (violating ISP)",
            "Misusing inheritance where LSP fails (Square vs Rectangle)",
            "How does `AIGateway` / `CodeExecutionGateway` apply DIP?",
            "Contrast over-abstraction vs pragmatic interfaces.",
            (
                "SOLID keeps domain logic decoupled from vendor SDKs: depend on narrow "
                "Protocols rather than concrete clients."
            ),
            (
                "CareerPilot services depend on `AIGateway`/`SpeechToTextGateway` interfaces "
                "rather than concrete vendors."
            ),
        ),
        (
            "oop-composition",
            "Composition over Inheritance",
            "easy",
            "intern",
            (
                "Why do modern architectures favor composition over deep class inheritance "
                "hierarchies?"
            ),
            "Avoids fragile base class coupling",
            "Runtime behavior swapping via injected collaborators",
            "Shallow readable graphs",
            (
                "Building 5-level inheritance trees (`Base -> Logged -> Cached -> AI`) just to "
                "share helpers"
            ),
            "Inheriting solely for code reuse",
            "Give an example using Persona/Strategy composition.",
            "When IS inheritance appropriate?",
            (
                "Composition delegates clearly to focused collaborators (`Gateway`, "
                "`Repository`, `Policy`) that swap cleanly in tests."
            ),
            (
                "Compose `InterviewEngine` from `Repository`, `AIGateway`, `RubricEvaluator`, "
                "and `ContextBuilder` cleanly."
            ),
        ),
        (
            "oop-strategy-factory",
            "Strategy, Factory & Adapter Patterns",
            "medium",
            "entry",
            (
                "Compare Strategy, Adapter, and Factory patterns using our AI provider / Speech "
                "gateway design."
            ),
            "Adapter translates external SDK shape to internal Protocol",
            "Strategy swaps runtime algorithm/persona behavior",
            "Factory centralizes creation",
            "Mixing all patterns into redundant `AbstractBeanFactoryImpl` boilerplate",
            "Leak external provider exceptions out of Adapters",
            "Show Adapter pattern wrapping `GeminiProvider` vs `OllamaProvider`.",
            "How keep factories testable?",
            (
                "Adapters isolate external API formats, Strategies vary behavior cleanly, and "
                "Factories construct the active implementation."
            ),
            (
                "`GeminiProvider` adapts Google GenAI SDK to our internal `LLMProvider` "
                "contract seamlessly."
            ),
        ),
        (
            "oop-abstraction-encapsulation",
            "Encapsulation & Domain Invariants",
            "easy",
            "fresher",
            (
                "Distinguish Abstraction from Encapsulation, and show how models protect valid "
                "state invariants."
            ),
            "Encapsulation hides internal state behind valid transitions",
            "Abstraction exposes minimal capability contract",
            "State machines block invalid jumps",
            "Calling public getters/setters on every field 'encapsulation'",
            "Allowing callers to mutate `session.status = 'completed'` arbitrarily",
            "Design state transition guard for `draft -> in_progress -> paused -> completed`.",
            "Why keep hidden keys private?",
            (
                "Real encapsulation enforces invariants (`cannot answer a cancelled session`) "
                "instead of exposing dumb setters."
            ),
            (
                "Validate legal state transitions inside dedicated service methods and return "
                "immutable response DTOs."
            ),
        ),
        (
            "oop-polymorphism",
            "Polymorphism & Python Protocols",
            "medium",
            "entry",
            (
                "Contrast static compile-time overloading, runtime inheritance overriding, and "
                "structural `typing.Protocol` in Python."
            ),
            "Protocol structural subtyping without inheritance",
            "Runtime dynamic dispatch",
            "Static verification via `mypy`",
            "Claiming Python supports Java-style method overloading directly without `@overload`",
            "Requiring every mock fake to subclass production class",
            "Show why `FakeCodingMentorProvider` satisfies `LLMProvider` cleanly.",
            "Compare ABC vs `Protocol`.",
            (
                "Python `Protocol` checks method signatures statically (`mypy`) so test fakes "
                "need zero production inheritance."
            ),
            (
                "`SpeechToTextGateway` defined as a `Protocol` supports Browser Web Speech now "
                "and Faster-Whisper later cleanly."
            ),
        ),
        (
            "oop-di-vs-singleton",
            "Dependency Injection vs Singletons",
            "medium",
            "mid",
            (
                "Why are mutable global singletons hazardous in async multi-user backends "
                "compared to Dependency Injection?"
            ),
            "Global mutable state leaks across users",
            "Thread/async race hazards",
            "DI scopes lifetimes per request safely",
            "Keeping global `active_chat_history = []` in a FastAPI module",
            "Using singleton DB sessions across concurrent awaits",
            "How DO singletons stay safe (immutable `get_settings()`)?",
            "Trace IDOR risks from shared AI state.",
            (
                "Mutable singletons risk catastrophic cross-user data leaks and test pollution; "
                "DI scopes dependencies safely per request."
            ),
            (
                "Cache only immutable settings (`@lru_cache get_settings()`); pass fresh user "
                "context per AI turn."
            ),
        ),
        (
            "oop-value-objects",
            "Value Objects vs Entities",
            "medium",
            "mid",
            (
                "Contrast Domain Entities (identity by UUID) vs Value Objects (equality by "
                "attributes, immutable)."
            ),
            "Entities evolve over lifecycle tracking `id`",
            "Value Objects represent validated concepts cleanly (`SpeechMetric` / `Score`)",
            "Zero aliasing bugs",
            "Passing unvalidated dicts `{}` through 6 layers",
            "Allowing mutable value objects in shared caches",
            "How do Python frozen dataclasses / Pydantic models help?",
            "Give an Interview rubric example.",
            (
                "Value Objects replace brittle primitive strings/dicts with immutable validated "
                "domain concepts."
            ),
            (
                "Represent adaptive tier decisions or speech metrics cleanly as frozen "
                "dataclasses or validated Pydantic models."
            ),
        ),
        (
            "oop-repository-layer",
            "Repository Pattern & Layering",
            "easy",
            "fresher",
            (
                "Explain the Repository Pattern and why all `user_id` ownership checks belong "
                "right inside repository queries."
            ),
            "Separates persistence SQL from domain logic",
            "Single enforced `WHERE user_id == current_user.id` boundary",
            "Zero IDOR drift",
            "Checking `if obj.user_id != user.id` inconsistently only in some routes",
            "Exposing SQLAlchemy `Session` directly in React/API schemas",
            "How return 404 safely on unauthorized object lookup?",
            "Compare Active Record vs Repository.",
            (
                "Putting `user_id` filters directly inside repository queries guarantees zero "
                "IDOR across every route calling that method."
            ),
            (
                "`InterviewRepository.get_session(user_id=..., session_id=...)` returns `None` "
                "(`404`) for other users cleanly."
            ),
        ),
        (
            "oop-clean-refactoring",
            "Refactoring Smells & Splitting",
            "hard",
            "mid",
            (
                "You inherit a 900-line `InterviewHandler` god-class mixing HTTP, prompts, "
                "scoring, and SQL. How do you refactor it safely?"
            ),
            "Write characterization tests BEFORE refactoring",
            "Extract focused single-purpose collaborators",
            "Avoid premature over-fragmentation",
            "Rewriting from scratch without regression tests",
            "Splitting into 20 empty 1-line wrapper classes",
            "What boundaries would you create first?",
            "How check circular dependencies?",
            (
                "First lock behavior with tests, then separate transport routers, state "
                "transitions, prompt/AI gateway, and repository."
            ),
            (
                "Keep `AIGateway`, `RubricEvaluator`, `SpeechAnalyzer`, and "
                "`InterviewRepository` focused and testable."
            ),
        ),
        (
            "oop-idempotency-oop",
            "State Pattern & Idempotent Commands",
            "hard",
            "senior",
            (
                "Apply the State Pattern or idempotent command design to handle retried "
                "WebSocket/REST answer submissions cleanly."
            ),
            "Explicit state transition table",
            "Client `idempotency_key` deduplicates retries",
            "Graceful recovery without duplicate turns",
            "Appending duplicate turns if user hits Submit twice during blip",
            "Throwing 500 instead of returning idempotent cached result",
            "Design turn-submission idempotency cleanly.",
            "How recover paused sessions after browser refresh?",
            (
                "State transition tables validate valid actions while client idempotency keys "
                "make network retries 100% safe."
            ),
            (
                "Check `(session_id, turn_index)` or client request ID before inserting a turn "
                "or running duplicate LLM evaluation."
            ),
        ),
    ],
)

_DS = _build(
    "data_structures",
    "technical",
    _ROLES_BE,
    [
        (
            "ds-hashmap-collisions",
            "Hash Tables & Collision Resolution",
            "easy",
            "intern",
            (
                "Explain Hash Tables, load factor resizing, and compare Separate Chaining vs "
                "Open Addressing."
            ),
            "Hash function bucket mapping",
            "Load factor triggers O(n) rehash -> O(1) amortized",
            "Cache locality vs pointer overhead",
            "Saying hash lookup is ALWAYS O(1) worst-case without noting collisions",
            "Using poor modulo on clustered keys",
            "How does Robin Hood or linear probing work?",
            "How implement LRU Cache in O(1) cleanly?",
            (
                "Hash tables trade extra sparse memory for expected O(1) lookups; open "
                "addressing boosts CPU cache hits nicely."
            ),
            (
                "Combine a Hash Map + Doubly Linked List (`OrderedDict`) to achieve O(1) "
                "get/put in an LRU cache."
            ),
        ),
        (
            "ds-stack-queue-deque",
            "Stacks, Queues & Monotonic Deques",
            "easy",
            "fresher",
            (
                "Contrast Stacks, Queues, and Monotonic Deques, and give an O(n) interview "
                "problem solved by a monotonic deque."
            ),
            "LIFO vs FIFO vs monotonic min/max maintenance",
            "Sliding Window Maximum in O(n)",
            "Each item pushed & popped <= 1 time",
            "Scanning full window k elements inside every slide causing O(nk)",
            "Forgetting stale out-of-window front indices",
            "When use a Monotonic Stack vs Deque?",
            "Why use ring-buffer array vs linked nodes?",
            (
                "Monotonic stacks/deques discard dominated elements eagerly, collapsing O(n^2) "
                "window/span queries to O(n)."
            ),
            (
                "Maintain decreasing indices in a deque for Sliding Window Maximum and pop "
                "front when `dq[0] <= i - k`."
            ),
        ),
        (
            "ds-heap-priority-queue",
            "Binary Heaps & Top-K",
            "medium",
            "entry",
            (
                "Explain Binary Heap invariants, O(n) `heapify` vs O(n log n) insertions, and "
                "how to find Top-K streaming items."
            ),
            "Complete binary tree stored in flat array (`2i+1`, `2i+2`)",
            "O(n) bottom-up Floyd heapify",
            "Min-heap of size K -> O(n log k)",
            "Claiming `heapify()` runs in O(n log n)",
            "Sorting entire N array when K << N",
            "Design Streaming Median with two heaps.",
            "How simulate Max-Heap cleanly in Python `heapq`?",
            (
                "Min-heap of size K evicts smaller items cleanly in O(log k), beating O(n log "
                "n) full sorting on huge streams."
            ),
            (
                "Negate numeric keys or wrap `(priority, seq, item)` tuples cleanly with Python "
                "`heapq`."
            ),
        ),
        (
            "ds-trees-traversals",
            "Binary Trees & BST Balancing",
            "easy",
            "fresher",
            (
                "Contrast Preorder, Inorder, Postorder, and Level-order (BFS) traversals, plus "
                "why BSTs need AVL/Red-Black balancing."
            ),
            "DFS stacks vs BFS queue",
            "Sorted inorder property of BST",
            "Skewed BST degrades O(n) without rotations",
            "Saying BST operations are ALWAYS O(log n)",
            "Forgetting Postorder naturally suits subtree deletion/height",
            "How serialize and deserialize a binary tree safely?",
            "Compare Red-Black vs B-Tree.",
            (
                "Tree traversals visit nodes systematically; self-balancing rotations keep "
                "height O(log n) against sorted inserts."
            ),
            (
                "Validate a BST cleanly using `(low, high)` bounds recursion rather than "
                "checking immediate children only."
            ),
        ),
        (
            "ds-trie-prefix",
            "Tries & Autocomplete Structures",
            "medium",
            "entry",
            (
                "Design a Prefix Trie supporting fast skill/question autocomplete and explain "
                "its memory tradeoffs."
            ),
            "Character-indexed edge map + `is_terminal`",
            "O(L) lookup independent of dictionary size N",
            "Space bloat vs Compressed Radix Tree",
            "Scanning N strings with `.startswith()` on every keystroke",
            "Using fixed 26-slot arrays when Unicode keys exist",
            "Contrast Trie vs B-Tree `%prefix%` SQL `LIKE 'py%'`.",
            "How store top-K suggestions per node?",
            (
                "Tries share common prefixes in O(word length) time; compact/compressed radix "
                "tries merge single-child paths."
            ),
            (
                "Use `dict` children for Unicode support or precomputed SQL prefix B-Trees "
                "(`LIKE 'py%'`) in DB-backed search."
            ),
        ),
        (
            "ds-graphs-rep",
            "Graphs: Adj List vs Matrix & Cycles",
            "medium",
            "entry",
            (
                "Compare Adjacency List vs Adjacency Matrix space/edge lookups and how to "
                "detect cycles in directed vs undirected graphs."
            ),
            "O(V + E) sparse list vs O(V^2) dense matrix",
            "Undirected parent check vs Directed 3-color (white/gray/black)",
            "Kahn indegree 0 check",
            (
                "Using undirected visited flag only for directed cycle detection (misses "
                "forward/cross vs back edge!)"
            ),
            "Building V^2 matrix for 100k sparse nodes",
            "Relate directed cycle detection to our Learning Roadmap prerequisite DAG!",
            "When IS adjacency matrix superior?",
            (
                "Directed cycles exist ONLY when DFS hits an active recursion-stack ('gray') "
                "ancestor or Kahn stops with < V nodes."
            ),
            (
                "Represent prerequisite skill DAGs cleanly with adjacency lists and verify "
                "acyclicity via Kahn's topological sort."
            ),
        ),
        (
            "ds-union-find",
            "Disjoint Set Union (Union-Find)",
            "medium",
            "mid",
            (
                "Explain Union-Find with Path Compression and Union by Rank/Size, and state its "
                "practical time complexity."
            ),
            "Connected component forest",
            "Path compression flattens `find()` trees",
            "Nearly O(1) amortized (`alpha(n)` inverse Ackermann)",
            "Implementing Union-Find without rank or path compression (degrades to O(n))",
            "Trying to dynamically delete edges with plain DSU",
            "Solve Kruskal's MST or redundant edge detection using DSU.",
            "Compare DSU vs BFS for static vs incremental graphs.",
            (
                "Path compression + rank balancing shrinks lookup trees dynamically to tiny "
                "constant depth over sequences of unions."
            ),
            (
                "Attach smaller root under larger rank and compress `parent[x] = "
                "find(parent[x])` cleanly."
            ),
        ),
        (
            "ds-lru-lfu",
            "LRU vs LFU Cache Design",
            "hard",
            "mid",
            (
                "Design an O(1) LRU Cache and explain when LFU (with frequency buckets) "
                "outperforms LRU."
            ),
            "Hash Map + Doubly Linked List for O(1) move-to-head",
            "Scan pollution hurts LRU on sequential scans",
            "LFU freq map + linked buckets",
            "Scanning an array for least-recent key in O(N)",
            "Forgetting to evict before inserting over capacity",
            "Why care about cache stampede & TTLs alongside eviction?",
            "Mention `collections.OrderedDict` / `functools.lru_cache`.",
            (
                "LRU evicts oldest untouched item quickly in O(1); LFU resists single bulk "
                "scans wiping hot keys."
            ),
            (
                "Watch out for `functools.lru_cache` on user-scoped methods (`self` leak or "
                "cross-user cache bleed!)."
            ),
        ),
        (
            "ds-bloom-probabilistic",
            "Bloom Filters & HyperLogLog",
            "hard",
            "senior",
            (
                "How does a Bloom Filter save massive memory checking existence, and why does "
                "it have false positives but zero false negatives?"
            ),
            "Bit array + K independent hashes",
            "Bit check 0 guarantees absence (0% false negative)",
            "Cannot delete cleanly (counting variant)",
            "Claiming Bloom filters never have false positives",
            "Deleting bits directly on a standard Bloom filter (corrupts neighbors)",
            "Contrast Bloom filter with HyperLogLog cardinality estimation.",
            "Where use a Bloom filter ahead of RocksDB/SSTables?",
            (
                "Hash bitsets eliminate 99%+ useless disk reads for nonexistent keys using tiny "
                "bit arrays."
            ),
            (
                "SSTables check a compact in-memory Bloom filter before hitting disk to skip "
                "missing key reads."
            ),
        ),
        (
            "ds-segment-fenwick",
            "Segment Tree vs Fenwick (BIT)",
            "hard",
            "senior",
            (
                "Compare Fenwick Tree (Binary Indexed Tree) vs Segment Tree for range queries "
                "with dynamic updates."
            ),
            "O(log n) point update + range aggregate",
            "BIT shorter (`i & -i`) for invertible prefix ops (sum)",
            "Segment Tree supports min/max/lazy propagation",
            "Trying to compute non-invertible Range Maximum using a standard Fenwick Tree",
            "Forgetting lazy push down on range-add Segment Tree",
            "Contrast prefix sums O(1) static vs BIT O(log n) mutable.",
            "Trace `x & -x` lowest set bit trick.",
            (
                "Prefix sums handle immutable arrays in O(1); Fenwick handles mutable prefix "
                "sums cleanly; Segment Trees generalize to min/max/ranges."
            ),
            (
                "Use Segment Tree + lazy propagation when ranges update and query "
                "simultaneously in O(log n)."
            ),
        ),
    ],
)

_ALGOS = _build(
    "algorithms",
    "technical",
    _ROLES_BE,
    [
        (
            "alg-big-o-amortized",
            "Complexity & Amortized Analysis",
            "easy",
            "intern",
            (
                "Contrast Best, Average, Worst, and Amortized complexity, and prove why dynamic "
                "array append is O(1) amortized."
            ),
            "Doubling capacity spreads O(n) copy across n/2 pushes",
            "Time vs auxiliary space (stack frames)",
            "Logarithmic halving",
            "Claiming dynamic array append is O(1) worst-case on every push",
            "Ignoring recursion call stack space in DFS/Merge Sort",
            "Analyze recursive branching factor `O(b^d)`.",
            "Why does polynomial/logarithmic scaling differ under `n = 10^5`?",
            (
                "Doubling capacities geometrically pays 1 credit per push for occasional "
                "copies, bounding total n appends to O(n)."
            ),
            (
                "Rule of thumb: `n <= 10^5` demands `O(n)` or `O(n log n)`, whereas `O(n^2)` "
                "hits 10 billion ops and times out."
            ),
        ),
        (
            "alg-two-pointers-window",
            "Two Pointers & Sliding Window",
            "easy",
            "fresher",
            (
                "Distinguish Two Pointers (sorted / palindrome) from Variable Sliding Window, "
                "and specify when negative numbers break sliding windows."
            ),
            "Monotonic shrink relies on non-negative sum growth",
            "O(n) each pointer advances monotonically",
            "Prefix Sum + HashMap handles negatives",
            "Using positive-sum sliding window when negative integers can appear",
            "Shrinking window inconsistently on duplicates",
            "Walk through Longest Substring Without Repeating Characters.",
            "Explain Fast/Slow cycle entry math.",
            (
                "Sliding window shrinks cleanly ONLY when shrinking/expanding changes "
                "constraint monotonically; negatives require prefix sums."
            ),
            (
                "For `subarray sum == k` with negative numbers, store prefix sum frequencies in "
                "a Hash Map (`prefix - k`)."
            ),
        ),
        (
            "alg-binary-search-answer",
            "Binary Search on Answer",
            "medium",
            "entry",
            (
                "Explain 'Binary Search on the Answer' (`monotonic predicate`) with an example "
                "like Koko Eating Bananas / capacity partitioning."
            ),
            "Predicate `canFinish(mid)` shifts False...False -> True...True",
            "O(n log M) bounds search",
            "Avoid `lo + hi` overflow cleanly",
            "Only thinking binary search applies to sorted static arrays",
            "Breaking invariant loop boundaries (`lo < hi` vs `lo <= hi`)",
            "How test binary search boundaries (`len=0`, `len=1`, all equal)?",
            "Contrast `bisect_left` vs `bisect_right`.",
            (
                "Whenever feasibility `feasible(x)` is monotonic across integers `[L, R]`, "
                "binary search finds min valid `x` in O(log(R-L)) checks."
            ),
            (
                "Pick `lo, hi` bounds carefully and track `best = mid; hi = mid - 1` cleanly "
                "without infinite loops."
            ),
        ),
        (
            "alg-sorting-tradeoffs",
            "Merge vs Quick vs Timsort",
            "medium",
            "entry",
            (
                "Contrast Merge Sort, Quick Sort, Heap Sort, and Python's Timsort on stability, "
                "memory, and adversarial inputs."
            ),
            "Merge: stable O(n log n), O(n) space",
            "Quick: in-place O(n log n) avg, O(n^2) bad pivot",
            "Timsort merges natural runs cleanly",
            "Picking first element pivot on already-sorted input in QuickSort",
            "Assuming Heap Sort is stable",
            "Why randomize QuickSort pivots (or use 3-way partition)?",
            "When use Counting/Radix Sort O(n + k)?",
            (
                "Timsort exploits already-ordered sub-runs safely (`O(n log n)` worst-case & "
                "stable); randomized QuickSort excels in-place on RAM."
            ),
            (
                "Use `sorted()` (Timsort) in Python for objects requiring key stability and "
                "deterministic O(n log n) safety."
            ),
        ),
        (
            "alg-dp-state-transition",
            "Dynamic Programming: Top-Down vs Bottom-Up",
            "medium",
            "mid",
            (
                "Explain Optimal Substructure & Overlapping Subproblems, and contrast "
                "memoization vs iterative tabulation."
            ),
            "State definition -> transition -> base case -> order",
            "Space optimization (`O(W)` 1D array)",
            "Iteration avoids recursion limit",
            (
                "Writing greedy choices where global optimum needs DP (e.g. arbitrary coin "
                "denominations)"
            ),
            "Iterating 0/1 knapsack forwards instead of backwards",
            "Solve Edit Distance state recurrence cleanly.",
            "Reconstruct the actual optimal path from DP table.",
            (
                "Clearly define what `dp[i][j]` means in plain English first—the transition "
                "equation follows naturally from the meaning."
            ),
            (
                "In 0/1 knapsack 1D `dp[w]`, iterate `w` downwards cleanly so each item is used "
                "at most once."
            ),
        ),
        (
            "alg-greedy-proofs",
            "Greedy Choice & Exchange Arguments",
            "medium",
            "mid",
            (
                "When does Greedy succeed vs fail, and how do you justify an "
                "interval-scheduling greedy choice with an exchange argument?"
            ),
            "Sort intervals by earliest end time",
            "Swapping any other first interval never worsens finish headroom",
            "Contrast Fractional vs 0/1 Knapsack",
            "Sorting intervals by start time or shortest duration blindly",
            "Trusting greedy without testing counterexamples",
            "Show a simple coin counterexample breaking greedy `[1, 3, 4]` for target `6`.",
            "Relate Dijkstra to greedy.",
            (
                "An exchange argument proves replacing an optimal step with the greedy choice "
                "keeps validity and preserves optimality."
            ),
            (
                "Always build a small tricky counterexample (`[1, 3, 4]`, overlapping "
                "intervals) to sanity-check greedy intuition."
            ),
        ),
        (
            "alg-backtracking-pruning",
            "Backtracking & Pruning",
            "medium",
            "entry",
            (
                "Trace the recursion tree for Permutations vs Subsets vs N-Queens, and show how "
                "pruning keeps search fast."
            ),
            "Choose -> Explore -> Unchoose state restoration",
            "Sorting + skipping duplicate siblings (`i > start && a[i]==a[i-1]`)",
            "Constraint pruning",
            "Mutating a shared path list without popping or copying (`res.append(path[:])`)",
            "Generating duplicate combinations on repeated numbers",
            "Compute time/space complexity of Subset generation (`O(n * 2^n)`).",
            "Why does backtracking hit exponential bounds cleanly?",
            (
                "Backtracking systematically builds partial candidates and unrolls state "
                "(`pop()`) immediately when constraints fail."
            ),
            (
                "Copy `path[:]` at base leaf nodes and skip duplicate values at the same "
                "recursion depth."
            ),
        ),
        (
            "alg-shortest-paths",
            "BFS, Dijkstra, Bellman-Ford",
            "hard",
            "mid",
            (
                "Compare Unweighted BFS, Dijkstra (min-heap), Bellman-Ford, and Floyd-Warshall "
                "on edge weights and complexities."
            ),
            "BFS O(V+E) for unit weights",
            "Dijkstra O((V+E) log V) fails on negative edges",
            "Bellman-Ford O(VE) detects negative cycles",
            "Running Dijkstra when negative edge weights exist",
            "Re-visiting popped settled nodes redundantly in lazy-heap Dijkstra",
            "How skip stale heap entries (`if d > dist[u]: continue`)?",
            "Solve shortest path in a DAG cleanly (`O(V+E)` topo order).",
            (
                "Pick shortest-path engines by weight rules: unit -> BFS, non-negative -> "
                "Dijkstra, negative -> Bellman-Ford."
            ),
            (
                "In lazy priority-queue Dijkstra, skip popped entries whose distance exceeds "
                "`dist[u]` to keep heap ops crisp."
            ),
        ),
        (
            "alg-mst-kruskal-prim",
            "Kruskal vs Prim MST",
            "hard",
            "mid",
            (
                "Contrast Kruskal's and Prim's Minimum Spanning Tree algorithms on sparse vs "
                "dense graphs."
            ),
            "Kruskal sorts edges O(E log E) + Union-Find",
            "Prim grows tree via priority queue O((V+E) log V)",
            "Dense vs sparse winner",
            (
                "Assuming MST guarantees shortest path between arbitrary two vertices (it "
                "minimizes total tree sum!)"
            ),
            "Forgetting disconnected forests",
            "What happens if edge weights are all distinct?",
            "When check `edges_used == V - 1`?",
            (
                "Kruskal excels on sparse edge lists (`E ~ V`); Prim (`O(V^2)` array variant) "
                "shines on dense graphs."
            ),
            (
                "An MST minimizes total wiring cost across all V nodes, NOT individual "
                "source-to-target shortest distance."
            ),
        ),
        (
            "alg-bit-tricks",
            "Bit Manipulation Tricks",
            "easy",
            "fresher",
            (
                "Explain practical bit operations: checking power of two, finding single "
                "non-duplicate element via XOR, and bitmask subsets."
            ),
            "`x ^ x == 0` cancels pairs cleanly",
            "`(n & (n - 1)) == 0` checks single set bit",
            "Bitmask `(1 << n)` small states",
            "Forgetting operator precedence (`&` lower than `==` in C++/Java/Python!)",
            "Checking power of two without `n > 0` guard",
            (
                "How find TWO unique elements in an array of pairs using rightmost set bit "
                "`diff & -diff`?"
            ),
            "When use bitmasks in DP (`n <= 20`)?",
            (
                "XOR pairs self-cancel cleanly in O(1) space; `n & (n-1)` isolates/clears "
                "lowest set bit cleanly."
            ),
            (
                "Parenthesize `(n & (n - 1)) == 0` carefully because `==` binds tighter than "
                "bitwise `&`."
            ),
        ),
    ],
)

_REST = _build(
    "rest_apis",
    "technical",
    _ROLES_BE,
    [
        (
            "rest-idempotency",
            "Idempotency & HTTP Methods",
            "easy",
            "intern",
            (
                "Contrast safe vs idempotent HTTP methods (`GET`, `PUT`, `PATCH`, `DELETE`, "
                "`POST`), and design an idempotent `POST` endpoint."
            ),
            "GET safe & idempotent; PUT/DELETE idempotent; POST non-idempotent",
            "Client `Idempotency-Key` header + DB unique key",
            "Replay cached outcome",
            "Claiming `POST` is idempotent or `PATCH` is always idempotent",
            "Returning 500 on duplicate retry instead of returning first result cleanly",
            "Why care about idempotency in payment/submission APIs?",
            "Design Redis/DB key TTL cleanly.",
            (
                "Repeated retries over unreliable mobile networks must never duplicate "
                "applications or charges."
            ),
            (
                "Persist `idempotency_key` scoped per `(user_id, route)` inside a transaction "
                "and return the stored outcome on retry."
            ),
        ),
        (
            "rest-status-codes",
            "HTTP Status Codes Accuracy",
            "easy",
            "fresher",
            (
                "Distinguish `400` vs `422`, `401` vs `403`, `404` vs `409`, and `502` vs `503` "
                "in REST API design."
            ),
            "`401` unauthenticated vs `403` unauthorized",
            "`400`/`422` validation vs `409` duplicate state conflict",
            "`503` service unavailable vs `502` upstream gateway error",
            "Returning `200 OK { error: true }` everywhere",
            "Leaking `403` vs `404` letting attackers enumerate other users' UUIDs",
            "Why does CareerPilot return `404` cleanly on cross-user IDOR lookups?",
            "Include RFC 7807 `trace_id` cleanly.",
            (
                "Accurate status codes allow clients, browsers, and retries to react cleanly "
                "without parsing human prose."
            ),
            (
                "Return `404` when querying resources outside `user_id` scope so attackers "
                "cannot distinguish private IDs from nonexistent ones."
            ),
        ),
        (
            "rest-versioning-compat",
            "API Evolution & Backwards Compat",
            "medium",
            "entry",
            (
                "How do you evolve a live REST API safely without breaking existing mobile or "
                "web clients?"
            ),
            "Additive optional fields preserve backwards compat",
            "Explicit URL prefix (`/api/v1/`, `/api/v2/`)",
            "Deprecation headers (`Sunset`)",
            "Renaming or deleting required response fields abruptly",
            "Changing field types (`string -> int`) in place under `/v1/`",
            "Compare URL `/v1/` versioning vs `Accept` header versioning.",
            "How manage OpenAPI schema diffs in CI?",
            (
                "Additive optional changes keep `/api/v1/` stable; breaking structural changes "
                "get `/api/v2/` with migration windows."
            ),
            (
                "Add new optional nullable fields in DTOs cleanly while gating breaking payload "
                "shifts under `/api/v2/`."
            ),
        ),
        (
            "rest-pagination-filtering",
            "Filtering, Sorting & Pagination",
            "medium",
            "entry",
            (
                "Design a clean `GET /api/v1/questions` API supporting search, filtering, "
                "sorting, and safe bounded limits."
            ),
            "Validated `limit` caps (`le=100`) protect DB memory",
            "Deterministic tie-break sort (`id`)",
            "Consistent envelope `{items, total, limit, offset}`",
            "Allowing `limit=1000000` crashing app RAM",
            "Returning inconsistent bare arrays on some routes and wrapped lists on others",
            "Contrast offset pagination vs cursor pagination.",
            "Sanitize wildcard search `%` inputs cleanly.",
            (
                "Bounding query limits (`le=100`) and returning predictable envelopes protects "
                "DB memory and simplifies frontend pagination."
            ),
            (
                "Cap page sizes strictly in FastAPI `Query(ge=1, le=100)` and include stable "
                "secondary ordering."
            ),
        ),
        (
            "rest-auth-jwt-refresh",
            "JWT Access + Refresh Rotation",
            "hard",
            "mid",
            (
                "Design a secure JWT access + rotating refresh token flow handling token theft "
                "detection."
            ),
            "Short 15m access JWT + opaque SHA-256 hashed refresh token in DB",
            "Token rotation revokes used token immediately",
            "Reuse detection revokes family",
            "Storing raw refresh tokens unhashed in PostgreSQL",
            "Giving JWTs 30-day expiry with zero revocation support",
            "Why store refresh tokens in `HttpOnly; SameSite=Lax; Secure` cookies?",
            "Handle multi-tab refresh lock on frontend.",
            (
                "Short access tokens keep stateless verification fast while hashed rotating "
                "refresh tokens enable instant logout and theft revocation."
            ),
            (
                "Store SHA-256(refresh_token) in `refresh_tokens`, rotate on every "
                "`/auth/refresh`, and revoke on logout."
            ),
        ),
        (
            "rest-error-rfc7807",
            "RFC 7807 Problem Details",
            "easy",
            "fresher",
            (
                "Explain RFC 7807 Problem Details format and why separating user-safe messages "
                "from internal stacktraces is vital."
            ),
            "Standard fields (`type`, `title`, `status`, `detail`, `trace_id`)",
            "Sanitized messages prevent secret/SQL leaks",
            "Observability link via `trace_id`",
            "Returning raw Python exceptions or SQL strings in `500` JSON",
            "Inconsistent `{err: ...}` vs `{message: ...}` across endpoints",
            "How redact accidental `GEMINI_API_KEY` substrings inside upstream error text?",
            "Attach `x-trace-id` header cleanly.",
            (
                "Uniform error objects simplify frontend toast/alert handling while server "
                "trace IDs correlate full private logs safely."
            ),
            (
                "Wrap domain errors in `AppError` -> JSON Problem Details and run "
                "`redact_secrets()` before logging or returning messages."
            ),
        ),
        (
            "rest-caching-etag",
            "HTTP Caching, `ETag` & `no-store`",
            "medium",
            "mid",
            (
                "Contrast `Cache-Control: no-store` for private resumes/audio vs "
                "`ETag`/`If-None-Match` conditional caching for public catalogs."
            ),
            "`no-store` blocks proxy/browser caching of PII/secrets",
            "`ETag` saves bandwidth via `304 Not Modified`",
            "`Vary: Authorization` hazard",
            "Letting CDN/shared proxies cache authenticated user profiles",
            "Returning `304` with stale permissions",
            "Why set `Cache-Control: no-store` on resume PDF and audio artifact streams?",
            "How do CDNs cache static catalog endpoints?",
            (
                "Public read-only catalogs benefit from conditional ETags (`304`); sensitive "
                "PII and exports MUST enforce `no-store`."
            ),
            (
                "Emit `Cache-Control: no-store` on `/resumes/*/export` and opt-in audio "
                "artifact endpoints."
            ),
        ),
        (
            "rest-rate-limit-429",
            "Throttling, `429` & Retry-After",
            "medium",
            "entry",
            (
                "Design respectful client and server rate limiting (`429 Too Many Requests`) "
                "for AI-powered endpoints."
            ),
            "Fixed vs Sliding Window / Token Bucket per `user_id`",
            "`Retry-After` header guidance",
            "Bounded exponential backoff w/ jitter",
            "Retrying `429` or `403` errors in infinite tight loops",
            "Ignoring upstream free-tier RPM/TPM limits",
            "Why distinguish `429` rate limit vs `403` missing consent?",
            "Why cap retries at 1–2 attempts cleanly?",
            (
                "Server limits protect quotas and compute; clients honor `Retry-After` cleanly "
                "instead of hammering failing providers."
            ),
            (
                "Apply per-user Redis buckets (`ai`, `voice_turn`) and limit provider retries "
                "strictly without endless loops."
            ),
        ),
        (
            "rest-bulk-async",
            "Long Operations & `202 Accepted`",
            "medium",
            "mid",
            (
                "When an operation takes >5 seconds (generating a complex report or export), "
                "how should REST APIs avoid HTTP timeouts?"
            ),
            "`202 Accepted` returning job/resource ID + status polling/SSE/WS",
            "Clean progress states (`pending`, `ready`, `failed`)",
            "Idempotent retries",
            "Holding synchronous HTTP threads open 90 seconds risking proxy 504",
            "Exposing internal stack traces in job status",
            "When prefer synchronous fast response vs `202` async job?",
            "How cancel an in-flight long operation?",
            (
                "Return `202 Accepted` with a status endpoint (or stream progress cleanly via "
                "WebSocket/SSE) for multi-second workflows."
            ),
            (
                "Stream partial status events or persist turn checkpoints cleanly so "
                "disconnects never lose work."
            ),
        ),
        (
            "rest-webhook-security",
            "Webhooks & Signature Verification",
            "hard",
            "senior",
            (
                "How do you safely ingest incoming webhooks (`HMAC-SHA256`, replay window, "
                "constant-time compare, async processing)?"
            ),
            "HMAC signature over raw request bytes",
            "`hmac.compare_digest` constant-time equality",
            "Timestamp tolerance prevents replay",
            "Comparing HMAC signatures with `==` (timing side-channel)",
            "Doing slow heavy DB/AI work synchronously before returning `200`",
            "Verify parsed JSON re-serialized vs raw bytes hazard!",
            "Why handle out-of-order webhook events cleanly?",
            (
                "Verify HMAC-SHA256 over raw body bytes using constant-time compare, reject "
                "stale timestamps, enqueue quickly, and deduplicate by event ID."
            ),
            "Store processed webhook `event_id` uniquely so duplicate deliveries stay idempotent.",
        ),
    ],
)

PART2_QUESTIONS: tuple[QuestionSeed, ...] = _SQL + _DBMS + _OS + _NET + _OOP + _DS + _ALGOS + _REST
