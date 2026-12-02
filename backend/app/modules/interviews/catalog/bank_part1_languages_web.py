"""Original Interview Bank Part 1: Languages & Web Frameworks (80 questions across 8 topics)."""

from __future__ import annotations

from app.modules.interviews.catalog.categories_personas import QuestionSeed, q

_ROLES_BE = ("Backend Engineer", "Software Engineer")
_ROLES_FE = ("Frontend Engineer", "Full-Stack Engineer")
_ROLES_FS = ("Full-Stack Engineer", "Software Engineer")


def _build(
    cat: str, qtype: str, roles: tuple[str, ...], rows: list[tuple[str, ...]]
) -> tuple[QuestionSeed, ...]:
    out: list[QuestionSeed] = []
    for idx, (slug, topic, diff, lvl, prompt, c1, c2, c3, m1, m2, f1, f2, exp, ex) in enumerate(
        rows, 1
    ):
        _ = idx
        out.append(
            q(
                slug=slug,
                cat=cat,
                topic=topic,
                qtype=qtype,
                diff=diff,
                lvl=lvl,
                roles=roles,
                prompt=prompt,
                concepts=(c1, c2, c3),
                mistakes=(m1, m2),
                follow_ups=(f1, f2),
                explanation=exp,
                example=ex,
            )
        )
    return tuple(out)


_PYTHON = _build(
    "python",
    "technical",
    _ROLES_BE,
    [
        (
            "py-mutability",
            "Mutability",
            "easy",
            "intern",
            (
                "Explain the difference between mutable and immutable objects in Python with "
                "practical pitfalls."
            ),
            "Object identity vs value",
            "Default mutable arg trap",
            "Dictionary key hashability",
            "Saying lists cannot be reassigned",
            "Omitting def-time default evaluation",
            "How do you write safe optional list parameters?",
            "Why do tuples with nested lists fail dict keys?",
            (
                "Immutable objects (int, str, tuple) keep state fixed; mutable objects (list, "
                "dict, set) mutate in place."
            ),
            (
                "Use `None` default sentinel and assign `buf = [] if buf is None else buf` "
                "inside the function."
            ),
        ),
        (
            "py-gil-concurrency",
            "GIL & Concurrency",
            "medium",
            "entry",
            (
                "When does Python's GIL limit concurrency, and how do you choose between "
                "threading, asyncio, and multiprocessing?"
            ),
            "GIL releases on I/O not CPU",
            "asyncio single-thread event loop",
            "multiprocessing separate memory/IPC",
            "Claiming threads speed up pure-Python CPU loops",
            "Confusing asyncio with multi-core parallelism",
            "What happens if sync blocking code runs inside async def?",
            "When do C extensions release the GIL?",
            (
                "Threads/asyncio excel for network/disk I/O waits; multiprocessing (or GIL-free "
                "extensions) parallelizes CPU work."
            ),
            (
                "In FastAPI I use `asyncio` for HTTP/DB waits and worker queues/processes for "
                "heavy CPU parsing."
            ),
        ),
        (
            "py-generators",
            "Generators & Iterators",
            "easy",
            "fresher",
            (
                "How do generators differ from list comprehensions in memory usage and "
                "evaluation timing?"
            ),
            "Lazy yield evaluation",
            "Iterator state suspension",
            "O(1) streaming memory vs O(n)",
            "Trying to index or len() a generator",
            "Re-iterating an exhausted generator without noticing",
            "Explain `yield from` delegation.",
            "When is an eager list faster or safer than a generator?",
            (
                "Generators pause frame state between `yield`s, streaming arbitrarily large "
                "files without allocating full lists."
            ),
            "Streaming a 2GB CSV line-by-line with `(row for row in f)` keeps peak RAM constant.",
        ),
        (
            "py-decorators",
            "Decorators & Closures",
            "medium",
            "entry",
            (
                "Walk through how Python decorators work under the hood and why "
                "`functools.wraps` matters."
            ),
            "First-class functions & closures",
            "Syntactic sugar `fn = dec(fn)`",
            "Preserving `__name__` and metadata",
            "Writing decorator without wrapper function",
            "Losing OpenAPI/FastAPI signature metadata without @wraps",
            "How do you write a parameterized decorator?",
            "How do async decorators differ?",
            (
                "A decorator accepts a callable, defines a closure wrapper preserving state, "
                "and returns the wrapper."
            ),
            (
                "Always decorate the inner wrapper with `@functools.wraps(func)` so "
                "FastAPI/pytest inspect signatures accurately."
            ),
        ),
        (
            "py-async-blocking",
            "Asyncio Pitfalls",
            "hard",
            "mid",
            (
                "A FastAPI service stalls under load even though handlers use `async def`. How "
                "do you diagnose blocking event loops?"
            ),
            "Sync SDK inside async def blocks loop",
            "Threadpool `asyncio.to_thread` offload",
            "Task/DB pool contention",
            "Assuming async keyword makes blocking calls non-blocking",
            "Creating unmanaged background tasks without await/lifespan",
            "Compare FastAPI `def` vs `async def` threadpool behavior.",
            "How do you trace slow coroutines?",
            (
                "Blocking sync HTTP/CPU calls inside `async def` freeze the single worker event "
                "loop for all concurrent clients."
            ),
            (
                "Offload sync CPU/SDK calls with `asyncio.to_thread` or switch to native async "
                "drivers like `asyncpg` and `httpx`."
            ),
        ),
        (
            "py-context-managers",
            "Context Managers",
            "easy",
            "intern",
            (
                "Why prefer `with` statements over manual `try/finally` resource cleanup, and "
                "how do async context managers work?"
            ),
            "`__enter__`/`__exit__` deterministic cleanup",
            "Exception propagation rules",
            "`__aenter__`/`__aexit__` & contextlib",
            "Swallowing exceptions by returning True accidentally",
            "Forgetting DB connections stay open on error paths",
            "How does `@contextlib.asynccontextmanager` simplify setup/teardown?",
            "Compare `__del__` vs context managers.",
            (
                "Context managers guarantee deterministic resource release even when exceptions "
                "interrupt control flow."
            ),
            (
                "DB sessions yield in an async context manager and commit/rollback cleanly in "
                "exit handling."
            ),
        ),
        (
            "py-typing-pydantic",
            "Typing & Pydantic v2",
            "medium",
            "entry",
            (
                "How do Python type hints differ from runtime enforcement, and how does "
                "Pydantic v2 bridge both?"
            ),
            "Static type checking (mypy) vs runtime",
            "Pydantic Schema validation & coercion",
            "Strict boundaries for untrusted input",
            "Believing Python raises TypeError from annotations natively",
            "Using open dicts where strict schemas are needed",
            "When use `TypedDict` vs `dataclass` vs `BaseModel`?",
            "Explain `Field(ge=..., max_length=...)`.",
            (
                "PEP 484 annotations guide static checkers (`mypy`); Pydantic parses and "
                "validates untrusted JSON at runtime."
            ),
            (
                "Use `BaseModel` on API and LLM boundaries while keeping lightweight "
                "`dataclass` for internal pure logic."
            ),
        ),
        (
            "py-memory-gc",
            "Memory & GC",
            "hard",
            "senior",
            (
                "Explain Python's reference counting combined with cyclic garbage collection, "
                "and how memory leaks still happen."
            ),
            "Immediate refcount deallocation",
            "Generational cycle collector (gen 0/1/2)",
            "Module caches & closure reference leaks",
            "Assuming GC prevents unbounded dict/list caches",
            "Forgetting logger/global lists keep objects alive",
            "How does `__slots__` reduce per-instance memory?",
            "Why avoid `weakref` misuse?",
            (
                "CPython frees non-cyclic objects immediately when refcount hits zero and runs "
                "generational GC for cycles."
            ),
            (
                "Real leaks come from unbounded module-level caches or global lists keeping "
                "user data alive across requests."
            ),
        ),
        (
            "py-dict-hash",
            "Dict Internals & Sets",
            "medium",
            "entry",
            (
                "Why are Python dict and set lookups O(1) average, and what contract must "
                "`__hash__` and `__eq__` obey?"
            ),
            "Open-addressing compact hash table",
            "Equal objects MUST have equal hashes",
            "O(n) worst-case hash collisions",
            "Implementing `__eq__` without making `__hash__` consistent",
            "Mutating hashed attributes after insertion",
            "Why did Python 3.7+ preserve dict insertion order?",
            "How does hash randomization prevent DoS?",
            (
                "CPython maps key hashes to sparse index arrays; contract `a == b => hash(a) == "
                "hash(b)` is mandatory."
            ),
            "Never mutate fields used in `__hash__` after inserting an object into a dict or set.",
        ),
        (
            "py-testing-pytest",
            "Testing & Fixtures",
            "medium",
            "entry",
            (
                "How do you design isolated, fast `pytest` suites for async web services "
                "without hitting paid external APIs?"
            ),
            "Dependency injection overrides / fakes",
            "Function-scoped clean DB isolation",
            "Async event loop fixture hygiene",
            "Mutating global state shared across tests",
            "Mocking so deeply that route schemas aren't tested",
            "Compare `monkeypatch` vs FastAPI `dependency_overrides`.",
            "Why keep fakes strictly in tests/",
            (
                "Good async tests swap only external boundaries (LLM/HTTP/payment) with "
                "explicit fakes against real in-memory DBs."
            ),
            (
                "Override `get_ai_gateway` in `tests/` while exercising SQLAlchemy repositories "
                "end-to-end."
            ),
        ),
    ],
)

_JAVA = _build(
    "java",
    "technical",
    _ROLES_BE,
    [
        (
            "java-jvm-memory",
            "JVM Memory & GC",
            "medium",
            "entry",
            (
                "Describe Heap vs Stack memory in the JVM and how generational garbage "
                "collection improves throughput."
            ),
            "Thread-local Stack frames vs shared Heap",
            "Young/Old Gen object survival",
            "Stop-the-world vs concurrent collectors",
            "Assuming primitives always live on Stack (fields live on Heap)",
            "Ignoring reference retention leaks in static maps",
            "What triggers `OutOfMemoryError: Metaspace`?",
            "How does G1GC partition heap regions?",
            (
                "Stacks store per-thread frames/references while objects live in the Heap "
                "managed via Young/Old generations."
            ),
            "Short-lived DTOs die fast in Eden, avoiding costly full Old-Gen collections.",
        ),
        (
            "java-equals-hashcode",
            "equals & hashCode",
            "easy",
            "fresher",
            (
                "Explain the `equals()` and `hashCode()` contract in Java and what breaks in a "
                "`HashMap` if you violate it."
            ),
            "Consistent hash on equal objects",
            "Symmetry, transitivity & null check",
            "Lost map entries / wrong buckets",
            "Overriding `equals` without `hashCode`",
            "Using mutable keys inside HashMap/HashSet",
            "How did Java 8 improve worst-case HashMap bucket chains?",
            "Why use `record` for value keys?",
            (
                "If two equal objects emit different hashes, `HashMap.get()` searches the wrong "
                "bucket and misses existing keys."
            ),
            (
                "Use immutable `record` classes or `Objects.hash(...)` matching fields compared "
                "in `equals()`."
            ),
        ),
        (
            "java-collections",
            "Collections & Complexity",
            "easy",
            "intern",
            (
                "Compare `ArrayList`, `LinkedList`, and `ArrayDeque` for queue, stack, and "
                "random-access workloads."
            ),
            "Contiguous cache-friendly array vs pointer nodes",
            "Amortized O(1) append & O(1) index",
            "ArrayDeque outperforms LinkedList",
            "Thinking LinkedList is faster for queues in practice",
            "Removing inside iteration without Iterator.remove()",
            "How does `ArrayList` resize factor affect cost?",
            "When is `CopyOnWriteArrayList` appropriate?",
            (
                "CPU cache locality makes `ArrayList` and `ArrayDeque` dominate `LinkedList` "
                "across most workloads."
            ),
            (
                "Prefer `ArrayDeque` over `LinkedList` or legacy synchronized `Stack` for "
                "LIFO/FIFO buffers."
            ),
        ),
        (
            "java-concurrency",
            "Threads & Executors",
            "hard",
            "mid",
            (
                "Compare `synchronized`, `ReentrantLock`, and `CompletableFuture` vs Java 21 "
                "virtual threads."
            ),
            "Monitor locks vs explicit tryLock/fairness",
            "Thread pool exhaustion on blocking I/O",
            "Virtual threads mount/unmount on carrier threads",
            "Pinning virtual threads inside long `synchronized` I/O blocks",
            "Creating unbounded `new Thread()` per request",
            "Explain `volatile` vs `AtomicInteger`.",
            "Why use `ReentrantLock` with virtual threads?",
            (
                "Virtual threads scale massive blocking I/O cheaply, whereas CPU pools stay "
                "sized near core count."
            ),
            (
                "Combine `ExecutorService` / virtual threads for I/O while avoiding "
                "`synchronized` around network calls."
            ),
        ),
        (
            "java-streams-optional",
            "Streams & Optional",
            "easy",
            "fresher",
            "What are proper and improper uses of `Optional<T>` and Java Streams?",
            "Lazy intermediate vs eager terminal ops",
            "Optional for return values, not fields/params",
            "Immutable side-effect-free pipelines",
            "Calling `.get()` on Optional without checking",
            "Mutating shared external lists inside parallelStream()",
            "Why avoid `Optional` in JPA entities or DTO fields?",
            "Explain `collect(Collectors.toMap)` duplicate key trap.",
            (
                "Streams declare readable transformations lazily; `Optional` expresses absent "
                "return results explicitly."
            ),
            (
                "Use `Optional.orElseThrow()`/`map()` for return types, never as Serializable "
                "entity fields."
            ),
        ),
        (
            "java-exceptions",
            "Exceptions Hierarchy",
            "easy",
            "intern",
            (
                "Contrast checked vs unchecked exceptions in Java and how modern Spring/REST "
                "services design error handling."
            ),
            "Compile-time checked vs RuntimeException",
            "Domain errors vs unrecoverable faults",
            "Global `@ControllerAdvice` mapping",
            "Swallowing exceptions in empty catch blocks",
            "Wrapping every IOException silently without cause",
            "Why use try-with-resources (`AutoCloseable`)?",
            "How do you prevent stacktrace leaks to HTTP clients?",
            (
                "Checked exceptions enforce caller recovery contracts; modern APIs map domain "
                "exceptions centrally to RFC 7807."
            ),
            (
                "Throw typed unchecked domain exceptions caught cleanly by a central exception "
                "handler."
            ),
        ),
        (
            "java-immutability",
            "Immutability & Strings",
            "medium",
            "entry",
            (
                "Why is `String` immutable in Java, and how do string concatenation loops "
                "affect allocation?"
            ),
            "String Pool deduplication & security",
            "Thread safety without locks",
            "O(n^2) char copy vs StringBuilder",
            "Concatenating strings with `+` inside a tight loop",
            "Comparing strings with `==` instead of `.equals()`",
            "How do Java 16 `record` classes enforce shallow immutability?",
            "Explain `compact strings` in Java 9+.",
            (
                "Immutable strings safely back hash keys, classloader paths, and string-pool "
                "interning."
            ),
            "Inside dynamic loops always accumulate with `StringBuilder` rather than `+=`.",
        ),
        (
            "java-generics",
            "Generics & PECS",
            "hard",
            "mid",
            (
                "Explain type erasure in Java generics and the PECS rule (`? extends T` vs `? "
                "super T`)."
            ),
            "Compile-time erasure & bridge methods",
            "Producer Extends (read), Consumer Super (write)",
            "Invariance of `List<T>`",
            "Expecting `List<Integer>` to be a subtype of `List<Number>`",
            "Checking `obj instanceof List<String>` at runtime",
            "Why do wildcard captures require helper methods?",
            "Compare Java generics vs C++ templates.",
            (
                "Type erasure removes runtime generic arguments for compatibility; PECS enables "
                "safe API covariance/contravariance."
            ),
            (
                "A `copy(List<? super T> dst, List<? extends T> src)` method reads from `src` "
                "and writes safely to `dst`."
            ),
        ),
        (
            "java-spring-transactions",
            "Transactions & DI",
            "medium",
            "mid",
            (
                "How does Spring `@Transactional` work via proxies, and why do self-invocations "
                "bypass transaction boundaries?"
            ),
            "Dynamic proxy interception",
            "Rollback defaults on RuntimeException",
            "Self-invocation `this.method()` skips proxy",
            "Assuming `@Transactional` on private methods starts a tx",
            "Holding DB connections open across external HTTP calls",
            "Compare `REQUIRED` vs `REQUIRES_NEW` propagation.",
            "Why specify `readOnly = true`?",
            (
                "Spring wraps beans in AOP proxies; internal `this.foo()` calls bypass the "
                "proxy completely."
            ),
            (
                "Separate external HTTP calls outside DB transactions and inject a dedicated "
                "transactional collaborator."
            ),
        ),
        (
            "java-testing-junit",
            "JUnit & Mocking Boundaries",
            "medium",
            "entry",
            (
                "How do you balance fast unit tests with Mockito vs real Testcontainers "
                "PostgreSQL integration tests?"
            ),
            "Domain logic pure unit tests",
            "Real SQL constraints in integration DB",
            "Avoid over-mocking repositories",
            "Mocking so many internals that broken SQL queries pass",
            "Sharing dirty DB rows across test methods",
            "Explain `@BeforeEach` isolation strategies.",
            "When use `@WebMvcTest` vs full `@SpringBootTest`?",
            (
                "Pure business math runs in millisecond unit tests; SQL indexes, constraints, "
                "and FKs require real DB integration tests."
            ),
            (
                "Keep Mockito for external HTTP/email adapters while running SQL queries "
                "against real Testcontainers/DB."
            ),
        ),
    ],
)

_JS = _build(
    "javascript",
    "technical",
    _ROLES_FE,
    [
        (
            "js-event-loop",
            "Event Loop & Microtasks",
            "medium",
            "entry",
            (
                "Trace the execution order of synchronous code, `Promise.then` microtasks, and "
                "`setTimeout` macrotasks in JS."
            ),
            "Call stack executes to empty first",
            "Microtask queue drains completely per tick",
            "Rendering/macrotasks follow",
            "Thinking `setTimeout(..., 0)` runs before resolved Promises",
            "Starving the main thread with infinite microtasks",
            "Compare browser event loop vs Node.js phases.",
            "How does `queueMicrotask` behave?",
            (
                "After every macrotask, JS drains ALL queued microtasks (Promises) before "
                "yielding to timers or paint."
            ),
            "Sync logs print first, then Promise microtasks, then `setTimeout(..., 0)` macrotasks.",
        ),
        (
            "js-closures-scope",
            "Closures & Lexical Scope",
            "easy",
            "intern",
            (
                "Explain JavaScript closures and describe a classic React hook stale-closure "
                "bug caused by them."
            ),
            "Function retains lexical outer bindings",
            "Heap retention of captured variables",
            "Stale state in effect/timer callbacks",
            "Saying closures copy variable values at creation time",
            "Omitting state setters/deps in `useEffect`",
            "Fix stale state cleanly using functional updater `setState(prev => ...)`.",
            "Do closures cause memory leaks?",
            (
                "Closures capture live variable bindings from enclosing scopes; callbacks "
                "referencing old renders read outdated values."
            ),
            (
                "Pass `useRef` or functional state updates `setCount(c => c + 1)` inside timers "
                "or mount listeners."
            ),
        ),
        (
            "js-this-binding",
            "`this` & Arrow Functions",
            "easy",
            "fresher",
            "How is `this` determined in regular functions versus arrow functions in strict mode?",
            "Dynamic call-site binding vs lexical `this`",
            "`call`/`apply`/`bind` explicit context",
            "Undefined in detached strict methods",
            "Thinking `this` depends on where a regular function is defined",
            "Using arrow functions when dynamic method `this` is needed",
            "What happens when passing `obj.method` directly to `onClick`?",
            "Why can't arrow functions be `new` constructors?",
            (
                "Regular functions bind `this` at call time (`undefined` in strict standalone "
                "calls); arrows capture enclosing `this`."
            ),
            "Bind event handlers cleanly or use arrow callbacks `(e) => obj.handle(e)`.",
        ),
        (
            "js-prototypes",
            "Prototypes & Inheritance",
            "medium",
            "entry",
            (
                "Explain JS prototype chains (`__proto__` / `Object.getPrototypeOf`) and how "
                "ES6 `class` builds upon them."
            ),
            "Delegated property lookup chain",
            "Prototype vs instance methods memory",
            "`class` syntax as prototype sugar",
            "Claiming JS copies parent methods onto every child instance",
            "Mutating `Object.prototype` globally",
            "Compare `Object.create(null)` vs `{}`.",
            "How does `instanceof` walk the chain?",
            (
                "Objects delegate missing property lookups along `[[Prototype]]` up to "
                "`Object.prototype` and `null`."
            ),
            (
                "Sanitized lookup maps can use `Object.create(null)` or `Map` to avoid "
                "prototype pollution."
            ),
        ),
        (
            "js-promises-async",
            "Promises & Concurrency",
            "medium",
            "entry",
            "Compare `Promise.all`, `Promise.allSettled`, `Promise.race`, and `Promise.any`.",
            "Fail-fast vs complete outcomes settlement",
            "First settled vs first fulfilled",
            "Proper `try/catch` around `await`",
            "Running independent awaits sequentially in a `for` loop",
            "Dropping unhandled rejections cleanly",
            "How do you cancel an in-flight `fetch` with `AbortController`?",
            "Why avoid `forEach(async ...)`?",
            (
                "`Promise.all` fails on first rejection; `allSettled` returns every status; "
                "`any` succeeds on first fulfillment."
            ),
            (
                "In React `useEffect`, cancel stale fetches with `AbortController` so "
                "out-of-order responses never overwrite UI."
            ),
        ),
        (
            "js-equality-coercion",
            "Equality & Coercion",
            "easy",
            "intern",
            (
                "Contrast `==` vs `===` and `Object.is`, and explain truthy/falsy pitfalls with "
                "`0` and `''`."
            ),
            "Strict non-coercing `===` vs abstract `==`",
            "`NaN !== NaN` vs `Object.is(NaN, NaN)`",
            "Nullish coalescing `??` vs `||`",
            "Using `value || default` when `0` is a valid numeric score",
            "Assuming `typeof null === 'null'`",
            "Why check `Array.isArray(x)` cleanly?",
            "Explain `-0` vs `+0` in `Object.is`.",
            (
                "`===` avoids surprise coercions (`0 == ''`); `??` triggers fallback ONLY for "
                "`null` and `undefined`, preserving `0`."
            ),
            "Use `score ?? 0` rather than `score || 0` so valid zero scores don't fall back.",
        ),
        (
            "js-immutability-spread",
            "Shallow Copy & Spread",
            "easy",
            "fresher",
            (
                "Explain why `{ ...obj }` and `arr.slice()` are shallow copies and when "
                "`structuredClone()` is needed."
            ),
            "Top-level key copy vs nested references",
            "Nested object mutation leaks",
            "`structuredClone` deep clone caveats",
            "Believing spread copies nested arrays/objects deeply",
            "Cloning functions/DOM nodes with `JSON.stringify`",
            "What types cannot be cloned by `structuredClone`?",
            "Why does React demand immutable state updates?",
            (
                "Object spread creates new top-level containers while keeping nested objects "
                "shared by reference."
            ),
            (
                "Update nested state immutably (`{ ...user, prefs: { ...user.prefs, theme } }`) "
                "so change detection sees differences."
            ),
        ),
        (
            "js-modules",
            "ESM vs CommonJS",
            "medium",
            "mid",
            (
                "Compare ES Modules (`import`/`export`) and CommonJS (`require`), especially "
                "around tree-shaking and live bindings."
            ),
            "Static parse-time ESM graph enables tree-shaking",
            "ESM exports live read-only bindings",
            "CJS synchronous runtime loads",
            "Putting dynamic logic inside static ES `import` statements",
            "Mixing CJS/ESM default interop bugs blindly",
            "Why does barrel `index.ts` hurt bundler cold start sometimes?",
            "Explain top-level `await`.",
            (
                "Static ESM imports let bundlers eliminate dead exports; CommonJS evaluates "
                "dynamically at runtime."
            ),
            (
                "Configure ESM cleanly and prefer explicit named imports so Next.js treeshakes "
                "unused icons/utilities."
            ),
        ),
        (
            "js-debouncing-throttling",
            "Debounce & Throttle",
            "medium",
            "entry",
            (
                "Distinguish debouncing from throttling with concrete UI examples in search and "
                "scroll handlers."
            ),
            "Debounce waits for quiet burst end",
            "Throttle bounds max execution rate",
            "Cleanup pending timers on unmount",
            "Using throttle for search autosave when debounce is cheaper",
            "Skipping timer cleanup after component unmount",
            "How do you avoid stale inputs in React debounced autosave?",
            "Implement a 6-line debounce cleanly.",
            (
                "Debouncing fires once after inactivity; throttling caps execution frequency "
                "during continuous events."
            ),
            (
                "Use 400ms debounced autosave in editors and flush or cancel timers on "
                "unmount/save click."
            ),
        ),
        (
            "js-security-xss",
            "Browser XSS & Storage",
            "hard",
            "mid",
            (
                "Explain DOM XSS risks and why storing JWTs in `localStorage` vs `HttpOnly` "
                "cookies carries tradeoffs."
            ),
            "Untrusted HTML execution via `innerHTML`/`dangerouslySetInnerHTML`",
            "`HttpOnly` blocks JS cookie reads vs CSRF",
            "Strict CSP & text encoding",
            "Using `eval()` or unsanitized HTML rendering for user markdown",
            "Leaving refresh tokens readable by injected scripts",
            "How does `SameSite=Lax` mitigate CSRF?",
            "Why treat AI-generated markdown as untrusted?",
            (
                "XSS lets injected scripts read `localStorage` freely; `HttpOnly; SameSite` "
                "cookies protect refresh tokens cleanly."
            ),
            (
                "Keep short-lived access tokens scoped cleanly and store refresh tokens "
                "exclusively in `HttpOnly; SameSite=Lax` cookies."
            ),
        ),
    ],
)

_TS = _build(
    "typescript",
    "technical",
    _ROLES_FE,
    [
        (
            "ts-unknown-vs-any",
            "`unknown` vs `any` vs `never`",
            "easy",
            "intern",
            (
                "Compare `unknown`, `any`, and `never` in TypeScript and why `any` disables "
                "type safety."
            ),
            "`unknown` requires narrowing before use",
            "`any` opts out of compiler checks",
            "`never` unreachable/exhaustiveness",
            "Using `any` on API error catches",
            "Forgetting exhaustive `never` check in switch",
            "Write a safe catch block typing `err: unknown`.",
            "When does a function legitimately return `never`?",
            (
                "`unknown` is the type-safe top type demanding runtime guards; `never` "
                "represents impossible states."
            ),
            (
                "Use `catch (err: unknown)` + `err instanceof ApiError` and exhaustive `never` "
                "checks on union reducers."
            ),
        ),
        (
            "ts-discriminated-unions",
            "Discriminated Unions",
            "medium",
            "entry",
            (
                "Design a discriminated union for async API fetch state (`loading`, `success`, "
                "`error`) and explain narrowing."
            ),
            "Shared literal discriminant property (`status`)",
            "Prevents impossible booleans `{loading:true, error:'x'}`",
            "Exhaustive switch",
            "Modeling state with 3 independent nullable booleans",
            "Missing discriminant tag on union branches",
            "How does TypeScript enforce exhaustiveness at compile time?",
            "Compare `interface` vs `type` unions.",
            (
                "Discriminated unions encode valid state transitions cleanly so invalid field "
                "combinations are unrepresentable."
            ),
            (
                "Define `{ status: 'ok'; data: T } | { status: 'error'; message: string }` and "
                "switch cleanly on `state.status`."
            ),
        ),
        (
            "ts-generics-constraints",
            "Generics & Constraints",
            "medium",
            "entry",
            (
                "Explain how `extends` constrains TypeScript generics and write a typed "
                "property accessor using `keyof`."
            ),
            "`T extends Base` bounds allowed inputs",
            "`K extends keyof T` guarantees valid keys",
            "Return `T[K]` preserves field type",
            "Returning `unknown` or `any` from generic wrappers",
            "Widening union literals unnecessarily",
            "Explain `apiRequest<T>(path: string): Promise<T>`.",
            "How does `Partial<T>` use mapped types?",
            (
                "Generic constraints preserve full caller types through reusable wrappers "
                "without sacrificing compile checks."
            ),
            (
                "Write `function pickProp<T, K extends keyof T>(obj: T, key: K): T[K] { return "
                "obj[key]; }` cleanly."
            ),
        ),
        (
            "ts-utility-types",
            "Utility Types & `as const`",
            "easy",
            "fresher",
            (
                "Contrast `Partial`, `Pick`, `Omit`, `Record`, and explain what `as const` "
                "changes on arrays/objects."
            ),
            "Mapped structural transforms",
            "`Record<K, V>` exhaustive key checks",
            "`as const` locks deep `readonly` literals",
            "Using `string` keys instead of finite literal unions",
            "Confusing runtime `Object.freeze` with compile-time `as const`",
            "Build a `BadgeTone` lookup using `Record<BadgeTone, string>`.",
            "Why does `as const` help tuple tabs?",
            (
                "Utility types derive DRY DTO variants cleanly; `as const` narrows literals at "
                "zero runtime cost."
            ),
            (
                "Define tab lists `[['overview', 'Overview']] as const` so `id` infers exact "
                "literal union types."
            ),
        ),
        (
            "ts-type-guards",
            "Type Predicates & `in`",
            "medium",
            "entry",
            (
                "Explain custom type guard predicates (`x is Foo`) vs Zod/runtime validation on "
                "untrusted JSON."
            ),
            "`arg is Type` compile-time contract",
            "`typeof`, `instanceof`, `in` built-in guards",
            "Static types vanish at runtime",
            "Assuming `res.json() as MyType` validates runtime payload fields",
            "Writing dishonest type predicates that always return true",
            "Why check malformed API payloads defensively?",
            "Compare `satisfies` operator vs `: Type` annotation.",
            (
                "TypeScript `as` assertions are erased at build time; runtime JSON boundaries "
                "require field checks."
            ),
            (
                "Validate critical API responses cleanly or use `err instanceof ApiError` "
                "rather than blind `as` casts."
            ),
        ),
        (
            "ts-satisfies",
            "`satisfies` vs Annotations",
            "medium",
            "mid",
            "What problem does the `satisfies` operator solve compared to `: Type` annotations?",
            "Validates shape conformance without widening literals",
            "Preserves exact autocomplete keys",
            "Catches typos early",
            "Losing specific property literals with broad `: Record<string, string>`",
            "Misusing `as` which hides missing properties",
            "Give an example with config maps.",
            "Can `satisfies` be combined with `as const`?",
            (
                "`expr satisfies Type` verifies structure while preserving narrow inferred "
                "literal types on the object."
            ),
            (
                "`const tones = { ok: 'emerald', warn: 'amber' } as const satisfies "
                "Record<string, BadgeTone>` checks spelling cleanly."
            ),
        ),
        (
            "ts-structural-typing",
            "Structural Subtyping",
            "easy",
            "fresher",
            (
                "Explain TypeScript's structural typing ('duck typing') and excess property "
                "checking on object literals."
            ),
            "Compatibility by shape, not nominal class name",
            "Fresh literal excess property error",
            "Aliased variable widening rule",
            "Expecting two identical interfaces to be incompatible",
            "Relying on structural types when domain IDs need branding",
            "How do branded types simulate nominal `UserId` vs `ResumeId`?",
            "Compare structural vs nominal in Java.",
            (
                "Two interfaces with matching shapes assign interchangeably; TypeScript checks "
                "extra keys on direct literals cleanly."
            ),
            (
                "Use branded types `{ readonly __brand: 'ResumeId' } & string` to prevent "
                "swapping UUID arguments."
            ),
        ),
        (
            "ts-conditional-infer",
            "Conditional Types & `infer`",
            "hard",
            "senior",
            (
                "How do distributive conditional types and `infer` extract nested return or "
                "promise types?"
            ),
            "`T extends U ? X : Y` distribution over unions",
            "`infer R` captures inner type variables",
            "`Awaited<T>` recursion",
            "Unintended distribution over union `T` (wrap `[T] extends [U]`)",
            "Over-engineering cryptic types hurting team readability",
            "Implement `MyReturnType<F>` cleanly.",
            "When avoid complex conditional types in app code?",
            (
                "Conditional types inspect shapes programmatically and extract inner types like "
                "Promise payloads via `infer`."
            ),
            (
                "`type Unwrap<T> = T extends Promise<infer U> ? Unwrap<U> : T;` unwraps nested "
                "async return values cleanly."
            ),
        ),
        (
            "ts-strict-tsconfig",
            "`strict` Compiler Flags",
            "medium",
            "mid",
            (
                "Explain why `strictNullChecks`, `noUncheckedIndexedAccess`, and "
                "`noImplicitAny` prevent production crashes."
            ),
            "`T | undefined` explicit null paths",
            "Array indexing `arr[i]` may be `undefined`",
            "Blocks hidden `any` creep",
            "Disabling `strict` to silence errors under deadline",
            "Suppressing errors blindly with `@ts-ignore` / `!` non-null",
            "Compare `@ts-expect-error` vs `@ts-ignore`.",
            "How does `tsc --noEmit` complement Next.js lint?",
            (
                "Strict null checks catch dereferencing absent records at compile time instead "
                "of crashing users in production."
            ),
            (
                "Use `noEmit` in CI and check `if (!item) return null;` instead of unsafe "
                "`item!.name` assertions."
            ),
        ),
        (
            "ts-async-ui-types",
            "React Event & Prop Types",
            "easy",
            "intern",
            (
                "How should you type React component props, `useState`, and `FormEvent` / "
                "`ChangeEvent` cleanly?"
            ),
            "Narrow component prop contracts",
            "`useState<T | null>(null)` explicit nullable inference",
            "HTML element event typing",
            "Importing stale global `React.FC` blindly",
            "Typing event handlers as `any`",
            "How does `ComponentProps<'button'>` simplify wrapper buttons?",
            "Why export shared DTO interfaces from `src/lib/api/`?",
            (
                "Explicitly typing state unions and HTML events ensures parent callers pass "
                "valid callbacks cleanly."
            ),
            (
                "Share typed DTO interfaces in `src/lib/api/` matching FastAPI Pydantic schemas "
                "verbatim."
            ),
        ),
    ],
)

_REACT = _build(
    "react",
    "technical",
    _ROLES_FE,
    [
        (
            "react-reconciliation-keys",
            "Reconciliation & `key`",
            "easy",
            "intern",
            (
                "Why does React need stable `key` props in lists, and what bugs occur when "
                "using array index as `key`?"
            ),
            "Fiber node identity matching across renders",
            "Reordering/deletion corrupts local input state",
            "Unnecessary DOM remounts",
            "Using `Math.random()` inside `key` (remounts every render!)",
            "Claiming index keys are wrong even for static non-reordered lists",
            "When IS an index key acceptable?",
            "Explain resetting component state purposefully by changing `key`.",
            (
                "Keys anchor Fiber state across array insertions/deletions; random keys destroy "
                "DOM state and focus every tick."
            ),
            (
                "Use unique database IDs like `key={item.id}`; or use a deliberate "
                "`key={sessionId}` to reset form state cleanly."
            ),
        ),
        (
            "react-useeffect-deps",
            "`useEffect` & Cleanups",
            "medium",
            "entry",
            (
                "Explain the `useEffect` lifecycle, dependency array pitfalls, and "
                "race-condition cleanup on async fetches."
            ),
            "Post-commit synchronization with external systems",
            "Cleanup cancels timers/subscriptions/fetches",
            "Avoid derived state in effects",
            "Storing `fullName` via `useEffect` instead of inline render derivation",
            "Omitting `cancelled` or `AbortController` flag",
            "How does React 19 StrictMode expose missing cleanups in dev?",
            "When is `useEffect` NOT needed?",
            (
                "`useEffect` synchronizes external systems (DOM, timers, network); pure derived "
                "values belong directly in render."
            ),
            (
                "Guard async effects with `let cancelled = false; ... return () => { cancelled "
                "= true; };`."
            ),
        ),
        (
            "react-rendering-perf",
            "Re-renders & Memoization",
            "medium",
            "entry",
            (
                "What causes unnecessary React re-renders, and when do `useMemo`, "
                "`useCallback`, and `React.memo` actually help?"
            ),
            "Parent render cascades down child subtrees",
            "Referential stability for heavy memoized children",
            "Context splitting avoids broad updates",
            "Wrapping trivial arithmetic in `useMemo` everywhere",
            "Passing fresh `{}` / `() => {}` to `React.memo` child",
            "Why push volatile state down into smaller leaf components?",
            "Mention React Profiler workflow.",
            (
                "Moving local state closer to leaf UI avoids top-level tree renders more "
                "cleanly than premature `useMemo`."
            ),
            (
                "Stabilize callbacks with `useCallback` ONLY when passed to expensive memoized "
                "children or `useEffect` deps."
            ),
        ),
        (
            "react-controlled-uncontrolled",
            "Controlled vs Uncontrolled",
            "easy",
            "fresher",
            (
                "Contrast controlled and uncontrolled form inputs in React and explain the "
                "switching-to-controlled warning."
            ),
            "React `value` single source vs DOM `ref`",
            "Switching `undefined` -> `string` triggers warning",
            "Validation/formatting per keystroke",
            "Initializing form input state with `undefined` instead of `''`",
            "Over-rendering massive 100-field forms without isolating state",
            "When prefer uncontrolled + `FormData`?",
            "How does `useRef` help with DOM focus or audio levels?",
            (
                "Controlled inputs keep React state authoritative (`value ?? ''`), while "
                "uncontrolled refs read DOM on submit."
            ),
            "Always initialize controlled text inputs with `''` rather than `undefined`.",
        ),
        (
            "react-context-patterns",
            "Context & State Architecture",
            "medium",
            "entry",
            (
                "How do you prevent an entire React app from re-rendering whenever a global "
                "`AuthContext` or `ThemeContext` updates?"
            ),
            "Split read vs dispatch or narrow contexts",
            "Memoize context `value` object",
            "Local vs server state separation",
            "Putting rapidly changing form/scroll state into root Context",
            "Returning inline `{ user, login }` object every App render",
            (
                "Why did we build a synchronous React Context `ThemeProvider` instead of script "
                "injection?"
            ),
            "Compare Context vs Zustand/TanStack Query.",
            (
                "Context broadcasts value identity changes cleanly; separating high-frequency "
                "state keeps layout renders minimal."
            ),
            "Wrap provider `value` in `useMemo` and keep per-route state inside route components.",
        ),
        (
            "react-hydration-ssr",
            "Hydration & Mismatches",
            "hard",
            "mid",
            (
                "What causes React hydration mismatch errors in SSR/Next.js apps, and how do "
                "you fix them properly?"
            ),
            "Server HTML differs from initial client render",
            "`Date.now()`, `window`, `localStorage` during first render",
            "Two-pass client mount / CSS classes",
            "Reading `window.localStorage` directly during initial render body",
            "Hiding real bugs blindly with `suppressHydrationWarning` everywhere",
            "How can theme toggling stay hydration-safe?",
            "Explain why `html.classList` updates cleanly in `useEffect`.",
            (
                "Initial client render MUST match server HTML deterministically; browser-only "
                "state resolves after mount."
            ),
            (
                "Initialize theme neutrally for SSR then sync `localStorage` cleanly in an "
                "effect or CSS-first tokens."
            ),
        ),
        (
            "react-error-boundaries",
            "Error Boundaries & Async UI",
            "medium",
            "mid",
            (
                "Explain what React Error Boundaries catch (and do NOT catch) alongside async "
                "loading/error UX states."
            ),
            "Catches render/lifecycle errors in child tree",
            "Does NOT catch event handlers or async promises",
            "Next.js `error.tsx` convention",
            "Assuming Error Boundary catches failed `onClick` fetch rejects",
            "Showing blank white screens on partial API failure",
            "How do you recover gracefully in a complex studio page?",
            "Why preserve user unsaved drafts on network error?",
            (
                "Error boundaries guard render crashes; event/async failures need explicit "
                "`try/catch` + accessible `Alert` banners."
            ),
            (
                "Surface typed `ApiError` messages with `trace_id` while retaining the "
                "candidate's unsaved draft text."
            ),
        ),
        (
            "react-custom-hooks",
            "Custom Hooks Design",
            "easy",
            "fresher",
            (
                "When should you extract a custom hook (`use...`), and what rules enforce React "
                "hooks ordering?"
            ),
            "Top-level unconditional calls (fiber linked list)",
            "Reusable stateful behavior across components",
            "Cleanup isolation",
            "Calling a hook inside `if (...)` or loops",
            (
                "Assuming custom hooks share state between two components (each call owns "
                "separate state)"
            ),
            "Design a `useMicLevel` Web Audio custom hook contract.",
            "How do you test a custom hook with Vitest?",
            (
                "Hooks depend on identical call order per render; custom hooks encapsulate "
                "reusable effect/state lifecycles per consumer."
            ),
            (
                "Extract `useVoiceSession` cleanly so AudioContext/SpeechRecognition lifecycles "
                "stay decoupled from layout JSX."
            ),
        ),
        (
            "react-accessibility",
            "Accessibility & ARIA",
            "medium",
            "entry",
            (
                "Name 5 concrete accessibility practices for interactive React studios (tabs, "
                "modals, audio controls, forms)."
            ),
            "Native `<button>` & keyboard focus order",
            "`aria-live` status updates & `role='alert'`",
            "Contrast WCAG AA & `prefers-reduced-motion`",
            "Using clickable `<div>` tags without keyboard handlers",
            "Conveying status solely via red/green colors without labels",
            "How should voice controls support users without microphones?",
            "How do you label icon-only delete buttons?",
            (
                "Accessible UIs pair semantic HTML controls with ARIA state, keyboard "
                "shortcuts, and screen-reader announcements."
            ),
            (
                "Add `aria-label` on icon buttons, `role='alert'` on notices, and honor "
                "`prefers-reduced-motion` on audio waves."
            ),
        ),
        (
            "react-refs-useimperative",
            "Refs, Portals & DOM Integration",
            "hard",
            "mid",
            (
                "How do you safely integrate imperative browser APIs (Monaco Editor, Web Audio "
                "`AnalyserNode`, `MediaRecorder`) inside React?"
            ),
            "`useRef` holds mutable imperative instances across renders",
            "Avoid triggering renders per 60fps audio frame",
            "Strict teardown in `useEffect`",
            "Storing `MediaRecorder` in `useState` or re-creating AudioContext per keystroke",
            "Forgetting `track.stop()` keeps mic hardware LED active",
            "How do you keep `onRunShortcut` fresh inside Monaco's mount callback?",
            "Explain `requestAnimationFrame` cleanup.",
            (
                "Bridge imperative APIs via `useRef` (mirroring latest callbacks cleanly) and "
                "always release media streams on unmount."
            ),
            (
                "Store latest callback refs and stop all `MediaStream` tracks + "
                "`AudioContext.close()` inside cleanup."
            ),
        ),
    ],
)

_NEXTJS = _build(
    "nextjs",
    "technical",
    _ROLES_FE,
    [
        (
            "next-rsc-vs-client",
            "Server vs Client Components",
            "medium",
            "entry",
            (
                "Contrast Next.js App Router React Server Components (RSC) and `'use client'` "
                "components."
            ),
            "Server components emit zero client JS & access server secrets safely",
            "Client components unlock hooks/browser APIs",
            "Boundary composition",
            "Marking root layouts `'use client'` needlessly",
            "Importing browser `window` or `useState` inside a Server Component",
            "How do you pass Server Component children inside a Client shell?",
            "Why can't non-serializable functions cross RSC->Client props?",
            (
                "Keep pages/shells server-first and push `'use client'` boundaries down to "
                "interactive leaves or authenticated workspaces."
            ),
            (
                "Fetch static shells cleanly on the server while keeping Monaco, Recharts, and "
                "Web Speech inside client leaves."
            ),
        ),
        (
            "next-routing-layouts",
            "App Router Layouts & Groups",
            "easy",
            "intern",
            (
                "Explain Next.js App Router conventions (`layout.tsx`, `page.tsx`, route groups "
                "`(app)`, `loading.tsx`, `error.tsx`)."
            ),
            "Layouts preserve state across nested routes",
            "Route groups `(app)` omit segment from URL",
            "Scoped Suspense & Error boundaries",
            "Assuming `layout.tsx` remounts on child navigation",
            "Forgetting sidebar `usePathname()` requires `'use client'`",
            "Compare `layout.tsx` vs `template.tsx`.",
            "How do dynamic `[id]` routes work with `next build`?",
            (
                "Nested layouts wrap shared navigation seamlessly without re-mounting, while "
                "`(app)` groups share authenticated shells cleanly."
            ),
            (
                "CareerPilot AI uses `(app)/layout.tsx` for sidebar auth protection while "
                "keeping `/` public without sidebar."
            ),
        ),
        (
            "next-rendering-modes",
            "SSR, SSG, ISR & CSR",
            "medium",
            "entry",
            (
                "When do you choose Static Generation (`○`), Dynamic SSR (`ƒ`), ISR, or Client "
                "fetching behind auth?"
            ),
            "Build-time pre-rendering vs request-time HTML",
            "Per-user private tokens belong on client/cookies",
            "Cache revalidation",
            "Storing personalized auth data in build-time static pages",
            (
                "Causing `next build` errors by reading cookies in static routes without "
                "dynamic opt-in"
            ),
            "Why did CareerPilot `/resumes/[id]` show `ƒ (Dynamic)` in `next build`?",
            "Compare `revalidate` vs `no-store`.",
            (
                "Public landing pages thrive statically (`SSG`); private multi-tenant "
                "workspaces fetch user-scoped APIs dynamically."
            ),
            (
                "Static marketing routes render in milliseconds, while `/interviews` and "
                "`/coding` load user state securely with JWT."
            ),
        ),
        (
            "next-env-security",
            "`NEXT_PUBLIC_` Security",
            "easy",
            "fresher",
            "Why must `GEMINI_API_KEY` NEVER carry a `NEXT_PUBLIC_` prefix in Next.js?",
            "`NEXT_PUBLIC_*` is inlined verbatim into browser JS bundles",
            "Anyone opening DevTools inspects public env values",
            "Secrets belong exclusively in FastAPI",
            "Thinking `.env` hides `NEXT_PUBLIC_` variables on client routes",
            "Calling third-party paid AI APIs directly from React",
            "What env var IS appropriate for `NEXT_PUBLIC_`?",
            "How do you rotate exposed keys safely?",
            (
                "Next.js substitutes `NEXT_PUBLIC_*` directly into client JavaScript strings at "
                "compile time."
            ),
            (
                "Only expose `NEXT_PUBLIC_API_BASE_URL` cleanly; proxy all LLM/DB calls through "
                "authenticated FastAPI endpoints."
            ),
        ),
        (
            "next-client-api-layer",
            "Typed API Clients & Trace IDs",
            "medium",
            "mid",
            (
                "How should Next.js frontends structure API communication (token refresh, "
                "`x-trace-id`, error parsing) safely?"
            ),
            "Single typed `apiRequest<T>` client wrapper",
            "Per-request UUID `x-trace-id` header",
            "Single-flight refresh lock avoids concurrent 401 storms",
            "Scattering raw `fetch()` calls across 20 page files",
            "Triggering 5 duplicate refresh calls concurrently on expired JWT",
            "Explain why in-memory access token beats long-lived `localStorage` secrets.",
            "How do RFC 7807 errors map to UI Alerts?",
            (
                "Centralized API clients enforce headers, refresh tokens once cleanly, and "
                "translate Problem Details with trace IDs."
            ),
            (
                "CareerPilot's `apiRequest` attaches `x-trace-id`, parses RFC 7807 `detail`, "
                "and coordinates single-flight cookie refresh."
            ),
        ),
        (
            "next-bundle-splitting",
            "Code Splitting & Dynamic Imports",
            "medium",
            "mid",
            (
                "How does Next.js split heavy client dependencies (Monaco Editor, Recharts) so "
                "initial routes stay fast?"
            ),
            "Per-route JS chunks + `next/dynamic` lazy chunks",
            "Avoid bloating shared root bundle",
            "SSR `ssr: false` for window-only libs",
            "Importing heavy editor libraries in root `AppShell`",
            "Failing SSR build when heavy browser-only widget reads `document`",
            "Compare loading a 2MB editor lazily vs eagerly.",
            "Check First Load JS output from `next build`.",
            (
                "Route-level splitting and dynamic imports defer heavy editors/charts until "
                "users actually open those workspaces."
            ),
            (
                "Isolating `MonacoIDE` and Recharts inside workspace components keeps landing "
                "`/` First Load JS compact (~115 KB)."
            ),
        ),
        (
            "next-caching-pitfalls",
            "Router Cache & Stale UI",
            "hard",
            "mid",
            (
                "In Next.js App Router, why can navigating back show stale client state, and "
                "how do you keep workspaces fresh?"
            ),
            "Client router state vs explicit refetch on mount",
            "Optimistic vs authoritative server reload",
            "`router.refresh()` vs `useEffect` fetch",
            "Expecting static page cache to reflect DB mutations without refetching",
            "Duplicating state in two stores out of sync",
            (
                "When mutate data (e.g. creating a job or interview), what guarantees the list "
                "reflects it immediately?"
            ),
            "Explain `Cache-Control: no-store` for private APIs.",
            (
                "Data workspaces must fetch fresh JSON from backend APIs on mount/mutation "
                "rather than relying on stale cached HTML."
            ),
            (
                "After mutating state via `POST`, either await list refresh or prepend the "
                "verified server response immediately."
            ),
        ),
        (
            "next-middleware-auth",
            "Auth Guarding & Redirects",
            "medium",
            "entry",
            (
                "Explain the difference between edge middleware redirects and backend API "
                "authorization in Next.js + FastAPI apps."
            ),
            "UI guard improves UX redirect cleanly",
            "Real security lives strictly in backend JWT + DB scoping",
            "Never trust client route state",
            "Believing hiding a React route protects API endpoints",
            "Creating infinite `/login` redirect loops while session initializes",
            "How should `AppShell` behave while `loading` auth user?",
            "Prevent unauthenticated flash safely.",
            (
                "UI guards prevent ugly flashes and route cleanly to `/login`, while FastAPI "
                "rejects unauthenticated calls (`401`)."
            ),
            (
                "Show clean `Skeleton` while `authLoading` resolves before redirecting "
                "unauthenticated visitors."
            ),
        ),
        (
            "next-web-apis",
            "SSR vs Browser Web APIs",
            "easy",
            "fresher",
            (
                "Why does accessing `navigator.mediaDevices` or `window.speechSynthesis` at "
                "top-level crash Next.js `next build`?"
            ),
            "Next.js pre-renders routes in Node.js during build",
            "Web APIs only exist in browser runtime",
            "Guard inside `useEffect` or event handlers",
            "Calling `typeof window` unsafely in top-level constants used by server render",
            "Assuming `'use client'` never executes on server",
            "Remember `'use client'` components STILL pre-render initial HTML on server!",
            "Write a safe feature-detection helper.",
            (
                "Even `'use client'` components undergo SSR pre-rendering; `navigator`/`window` "
                "probes MUST happen inside `useEffect` or checks."
            ),
            (
                "Detect `SpeechRecognition` and `speechSynthesis` inside `useEffect` (`typeof "
                "window !== 'undefined'`)."
            ),
        ),
        (
            "next-seo-metadata",
            "Metadata & Accessibility",
            "easy",
            "intern",
            (
                "How does Next.js App Router manage `<title>` metadata and semantic landmarks "
                "cleanly across dark/light themes?"
            ),
            "Static/dynamic `export const metadata` in server layout/pages",
            "Semantic `<main>`, `<nav>`, `<header>` landmarks",
            "CSS variables/Tailwind `dark:` classes",
            "Trying to `export const metadata` inside a `'use client'` file",
            "Using duplicate `<h1>` tags per screen",
            "How do Tailwind CSS variables avoid FOUC on dark mode?",
            "Why verify Playwright `@axe-core` contrast?",
            (
                "Export Metadata from Server layouts/pages and enforce single semantic "
                "landmarks for screen readers cleanly."
            ),
            (
                "Export metadata in `app/layout.tsx` and keep dark/light class tokens synced on "
                "`document.documentElement`."
            ),
        ),
    ],
)

_NODE = _build(
    "nodejs",
    "technical",
    _ROLES_BE,
    [
        (
            "node-libuv-phases",
            "Libuv & Event Loop Phases",
            "medium",
            "entry",
            (
                "Explain how Node.js handles thousands of concurrent I/O operations on a single "
                "JavaScript thread via libuv."
            ),
            "OS non-blocking epoll/kqueue/IOCP polling",
            "Threadpool only for DNS/crypto/some fs",
            "Event loop phase ordering",
            "Saying Node creates one OS thread per HTTP connection",
            "Confusing CPU threadpool (size 4) with network sockets",
            "Compare `process.nextTick` vs `setImmediate`.",
            "When tune `UV_THREADPOOL_SIZE`?",
            (
                "Libuv delegates socket I/O to OS kernel async APIs and reserves a small "
                "threadpool for blocking crypto/file ops."
            ),
            "Keep heavy JSON/image/CPU tasks off the main event loop via worker threads or queues.",
        ),
        (
            "node-streams-backpressure",
            "Streams & Backpressure",
            "hard",
            "mid",
            (
                "Why use Node.js Streams (`pipeline`) for large file uploads/exports instead of "
                "`fs.readFileSync`, and what is backpressure?"
            ),
            "Chunked O(1) memory processing",
            "Slow consumer pauses fast producer (`pause()`/`drain`)",
            "`stream.pipeline` error cleanup",
            "Buffering 500MB upload into RAM with `Buffer.concat`",
            "Leaking file descriptors using `.pipe()` without error handlers",
            "Explain `.pipe()` vs `stream.pipeline()`.",
            "How do Readable/Writable streams interact?",
            (
                "Backpressure prevents slow consumers (disk/network) from overflowing RAM when "
                "producers read faster than writes flush."
            ),
            (
                "Always prefer `await pipeline(srcStream, transform, dstStream)` so errors "
                "destroy streams cleanly."
            ),
        ),
        (
            "node-buffers-encoding",
            "Buffers & Binary Safety",
            "easy",
            "fresher",
            (
                "What is a Node.js `Buffer`, and why must you never slice or parse multi-byte "
                "UTF-8 payloads arbitrarily by byte length?"
            ),
            "Raw fixed memory outside V8 heap",
            "UTF-8 characters span 1–4 bytes",
            "`Buffer.from` vs deprecated `new Buffer`",
            "Slicing raw `Buffer` mid-character causing U+FFFD corruption",
            "Allocating unsafe uninitialized buffers with `allocUnsafe` on untrusted sizes",
            "Compare `Buffer.alloc()` vs `Buffer.allocUnsafe()`.",
            "How validate magic bytes on uploads?",
            (
                "`Buffer` manages off-heap byte arrays; UTF-8 strings need character-aware "
                "decoding or `StringDecoder` across chunks."
            ),
            (
                "Inspect uploaded file signatures safely via `Buffer.subarray` magic bytes and "
                "size caps."
            ),
        ),
        (
            "node-error-handling",
            "Unhandled Rejections & Exit",
            "medium",
            "entry",
            (
                "How should a production Node service handle `unhandledRejection` vs "
                "operational HTTP errors?"
            ),
            "Operational vs programmer bugs",
            "Graceful shutdown (drain sockets, close DB)",
            "Zero-crash request middleware",
            "Catching `uncaughtException` and continuing blindly in corrupted state",
            "Skipping SIGTERM cleanup handlers",
            "Why does Docker send SIGTERM before SIGKILL?",
            "Explain graceful HTTP keep-alive drain.",
            (
                "Operational validation/DB errors return clean HTTP responses; fatal programmer "
                "errors log, drain, and restart cleanly."
            ),
            "Register `SIGTERM`/`SIGINT` hooks to stop accepting requests and close pools cleanly.",
        ),
        (
            "node-worker-threads",
            "Cluster vs Worker Threads",
            "medium",
            "mid",
            (
                "Contrast Node.js `cluster` (processes) with `worker_threads` "
                "(shared-memory/isolated V8 isolates)."
            ),
            "Cluster scales HTTP ports across CPU cores",
            "Worker threads share `SharedArrayBuffer` / run CPU tasks",
            "IPC serialization overhead",
            "Thinking worker_threads speed up HTTP database waits",
            "Copying massive JSON strings on every `postMessage`",
            "How does PM2 / container orchestration replace `cluster`?",
            "When use `Atomics`?",
            (
                "`cluster` spawns independent processes per CPU; `worker_threads` run CPU-heavy "
                "parsing inside one process."
            ),
            (
                "In Docker/Kubernetes, run 1 process per container and offload sporadic CPU "
                "work to a small `worker_threads` pool."
            ),
        ),
        (
            "node-security",
            "Prototype Pollution & ReDoS",
            "hard",
            "mid",
            (
                "Explain Regular Expression Denial of Service (ReDoS) and Prototype Pollution "
                "in Node.js APIs."
            ),
            "Catastrophic backtracking on evil regex",
            "Deep-merging `__proto__`/`constructor` keys",
            "Validate & cap input lengths first",
            "Merging `req.body` directly into plain objects recursively",
            "Using nested `(a+)+$` regex on untrusted input",
            "How do safe schema validators (`zod`) prevent extra keys?",
            "How test regexes against ReDoS?",
            (
                "Evil regexes freeze the single event loop thread for seconds per request; "
                "`__proto__` injection corrupts Object prototypes."
            ),
            (
                "Whitelist allowed keys strictly via schema parsers and use linear-time regexes "
                "with input length limits."
            ),
        ),
        (
            "node-event-emitter",
            "EventEmitter & Leaks",
            "easy",
            "fresher",
            (
                "Explain Node's `EventEmitter` pattern and what triggers "
                "`MaxListenersExceededWarning` in real apps."
            ),
            "Synchronous pub/sub listener arrays",
            "Memory leak from unremoved per-request listeners",
            "`removeListener`/`once` cleanup",
            "Thinking EventEmitter listeners run asynchronously by default",
            "Silencing `setMaxListeners(999)` instead of fixing the leak",
            "What happens if an `error` event has zero listeners?",
            "Contrast EventEmitter with RxJS/streams.",
            (
                "`EventEmitter` calls handlers synchronously; attaching listeners per HTTP "
                "request without cleanup leaks memory fast."
            ),
            (
                "Always clean up listeners on `res.on('close', ...)` and attach explicit "
                "`'error'` handlers."
            ),
        ),
        (
            "node-express-middleware",
            "Middleware & Ordering",
            "easy",
            "intern",
            (
                "Trace how middleware ordering works in Node HTTP frameworks (auth -> rate "
                "limit -> JSON body -> router -> error handler)."
            ),
            "Sequential `next()` pipeline",
            "Auth & rate limits precede heavy body parsing",
            "4-arg error middleware at end",
            "Registering error handlers BEFORE route handlers",
            "Parsing huge 100MB JSON bodies before checking auth/size",
            "What happens if `next(err)` is called inside async handler in Express 4 vs 5?",
            "Why bind `trace_id` at the top?",
            (
                "Middleware order defines security & performance: reject unauthenticated or "
                "oversized traffic before spending CPU."
            ),
            (
                "Inject telemetry/CORS/rate-limits at the top and catch all downstream failures "
                "in one RFC 7807 error middleware."
            ),
        ),
        (
            "node-cjs-require",
            "Module Caching & Circular Deps",
            "medium",
            "mid",
            (
                "How does Node cache `require()`/`import` modules, and what fails silently with "
                "circular dependencies?"
            ),
            "Singleton module exports cached on first load",
            "Incomplete `exports` object returned mid-cycle",
            "Acyclic clean boundaries",
            "Expecting live changes when destructuring CommonJS primitives",
            "Accepting circular imports by moving requires inside functions",
            "How do you break cycles cleanly via dependency inversion?",
            "Notice how AGENTS.md prevents backend cycles cleanly.",
            (
                "Circular imports yield partially initialized module objects in CJS and TDZ "
                "errors in ESM."
            ),
            (
                "Enforce inward-only layering (`schemas -> models -> repositories -> services "
                "-> routers`) so cycles never form."
            ),
        ),
        (
            "node-observability",
            "Async Hooks & Request Tracing",
            "medium",
            "mid",
            (
                "How does `AsyncLocalStorage` propagate `trace_id` across async awaits in "
                "Node.js without passing it to every function?"
            ),
            "Continuation-local async context tracking",
            "Safe isolation across concurrent requests",
            "Zero cross-user leakage",
            "Storing active `userId` on module-level variables",
            "Breaking `AsyncLocalStorage` context inside custom callback queues",
            "Compare Node `AsyncLocalStorage` vs Python `contextvars.ContextVar`.",
            "What never belongs in logs?",
            (
                "`AsyncLocalStorage` binds per-request context cleanly across awaited promises "
                "without cross-request bleed."
            ),
            (
                "Log `trace_id`, route, status, and duration per request—never tokens, "
                "passwords, or candidate transcripts."
            ),
        ),
    ],
)

_FASTAPI = _build(
    "fastapi",
    "technical",
    _ROLES_BE,
    [
        (
            "fa-di-system",
            "`Depends()` & Overrides",
            "easy",
            "intern",
            (
                "Explain FastAPI's `Depends()` dependency injection graph and how it enables "
                "clean offline testing."
            ),
            "Per-request DAG caching & generator cleanup",
            "DB session commit/rollback lifecycle",
            "`app.dependency_overrides` for tests",
            "Instantiating DB sessions inside module globals",
            "Mixing business services with HTTP `Request` directly",
            "Explain `use_cache=False` vs default caching in one request.",
            "Show testing `get_ai_gateway` cleanly.",
            (
                "`Depends()` resolves auth, settings, DB sessions, and gateways cleanly per "
                "request and swaps fakes cleanly in tests."
            ),
            (
                "Inject `get_current_user` and `get_db_session` in thin controllers while "
                "testing offline via `dependency_overrides`."
            ),
        ),
        (
            "fa-sync-vs-async",
            "`def` vs `async def` Routes",
            "medium",
            "entry",
            (
                "How does FastAPI execute a regular `def` endpoint differently from an `async "
                "def` endpoint?"
            ),
            "`def` runs in AnyIO worker threadpool",
            "`async def` runs directly on main asyncio event loop",
            "Thread exhaustion vs loop blocking",
            "Thinking `def` blocks the main asyncio loop",
            "Calling synchronous `requests.get()` or `time.sleep()` inside `async def`",
            "What is the default AnyIO threadpool size limit (~40)?",
            "How run PyMuPDF safely from `async def`?",
            (
                "FastAPI protects the event loop by running sync `def` handlers on a "
                "threadpool, while `async def` must never block."
            ),
            (
                "In CareerPilot AI, run async SQLAlchemy on `async def` and offload heavy "
                "blocking CPU work with `asyncio.to_thread`."
            ),
        ),
        (
            "fa-pydantic-boundaries",
            "Pydantic v2 Validation & `Annotated`",
            "easy",
            "fresher",
            (
                "Contrast `Body`, `Query`, and `Path` Pydantic validation in FastAPI, and "
                "explain `Annotated[..., Depends()]`."
            ),
            "Automatic JSON parsing & RFC 422 errors",
            "Explicit `min_length`/`ge`/`max_length` caps",
            "IDE/mypy clean `Annotated`",
            "Returning ORM objects cleanly without `from_attributes=True` DTOs",
            "Exposing internal sensitive DB columns blindly",
            "Why wrap returned ORM records in explicit `...Out` Pydantic schemas?",
            "Mention B008 ruff rule for `Query()`.",
            (
                "`response_model` validates and filters outgoing fields strictly so secrets or "
                "hidden test cases never leak."
            ),
            (
                "Always return typed `*Out` DTOs rather than exposing ORM models containing "
                "passwords, hashes, or hidden rubrics."
            ),
        ),
        (
            "fa-lifespan-startup",
            "Lifespan & Connection Pools",
            "medium",
            "mid",
            (
                "Why prefer FastAPI `lifespan` async context managers over deprecated "
                "`on_event('startup')` for pools and seeders?"
            ),
            "Paired startup + clean shutdown teardown",
            "Prevents leaked DB/Redis clients",
            "Idempotent startup seeding",
            "Ignoring shutdown cleanup leaving open asyncpg/httpx pools",
            "Running unguarded concurrent inserts per request",
            "What happens in multi-worker uvicorn startup seeding?",
            "Why guard seeders with locks or savepoints?",
            (
                "`lifespan` ensures DB/HTTP pools initialize once and close gracefully on "
                "SIGTERM, avoiding resource leaks."
            ),
            (
                "Combine `lifespan` pre-seeding with savepoint `IntegrityError` safety for "
                "concurrent workers."
            ),
        ),
        (
            "fa-websockets-auth",
            "WebSockets & JWT Auth",
            "hard",
            "mid",
            (
                "How do you authenticate and cleanly manage WebSocket connections in FastAPI "
                "for voice/chat interviews?"
            ),
            "Authenticate on handshake before `accept()`",
            "Avoid logging query tokens in URLs when avoidable; check owner",
            "Heartbeat & clean disconnect handling",
            "Accepting `websocket.accept()` BEFORE verifying JWT & session ownership",
            "Leaving disconnected session states stuck `in_progress`",
            "How do browsers send auth on WebSocket when custom headers aren't supported?",
            "Handle `WebSocketDisconnect` safely.",
            (
                "Verify credentials and session `user_id` ownership strictly during handshake; "
                "reject unauthorized sockets cleanly (`1008`)."
            ),
            (
                "Recover interrupted sessions safely on reconnect and validate every inbound "
                "message frame against Pydantic schemas."
            ),
        ),
        (
            "fa-middleware-cors-errors",
            "CORS, RFC 7807 & Middleware",
            "medium",
            "entry",
            (
                "Explain CORS preflight (`OPTIONS`), why unhandled `500` errors can lose CORS "
                "headers, and how RFC 7807 helps clients."
            ),
            "`Access-Control-Allow-Origin` allowlist (never `*` with credentials)",
            "Global exception handlers return JSON + CORS",
            "Consistent `detail`/`trace_id` schema",
            "Setting `allow_origins=['*']` with `allow_credentials=True`",
            "Letting raw Python tracebacks leak to browsers",
            "Why expose `x-trace-id` in `expose_headers`?",
            "How map `AppError` subclasses to HTTP status codes?",
            (
                "Strict CORS allowlists protect cookies; explicit exception handlers prevent "
                "internal stack leakage and keep headers intact."
            ),
            (
                "Use `AppError` RFC 7807 handlers attaching `trace_id` so UI alerts stay "
                "readable and supportable."
            ),
        ),
        (
            "fa-background-tasks",
            "`BackgroundTasks` vs Worker Queue",
            "medium",
            "mid",
            (
                "Contrast FastAPI `BackgroundTasks` with Redis/ARQ external worker queues for "
                "heavy jobs."
            ),
            "In-process post-response vs durable persistent queue",
            "`BackgroundTasks` lost on server restart",
            "Retries & concurrency isolation",
            "Running 5-minute video/AI batch jobs in `BackgroundTasks`",
            "Assuming `BackgroundTasks` gets a separate container/memory limit",
            "Remember DB session from request closes BEFORE background task finishes!",
            "When is `BackgroundTasks` fine?",
            (
                "`BackgroundTasks` works for tiny lightweight fire-and-forget audit/cleanup; "
                "heavy/durable jobs require a worker queue."
            ),
            (
                "Never reuse the closed request `AsyncSession` inside a `BackgroundTask`; open "
                "a fresh scoped session instead."
            ),
        ),
        (
            "fa-upload-security",
            "File Upload Security",
            "medium",
            "entry",
            (
                "How do you safely accept PDF/DOCX or opt-in WebM audio uploads in FastAPI "
                "without memory exhaustion?"
            ),
            "Read bounded chunks enforcing `MAX_BYTES` early",
            "Magic-byte + MIME validation",
            "UUID storage paths (never user filename!)",
            "Trusting `file.filename` or `Content-Type` header blindly",
            "Calling `await file.read()` on unverified 500MB streams",
            "Why strip `../` path traversal risks cleanly?",
            "How ensure `voice_audio_recording` consent before writing audio?",
            (
                "Enforce byte limits during chunked reads, validate magic bytes, and store "
                "under generated UUID keys."
            ),
            (
                "Reject oversized uploads (`413`) and enforce explicit opt-in consent before "
                "storing any audio artifact."
            ),
        ),
        (
            "fa-rate-limiting",
            "Rate Limiting & Concurrency Caps",
            "medium",
            "mid",
            (
                "Design a Redis-backed sliding-window rate limiter dependency in FastAPI "
                "protecting expensive LLM endpoints."
            ),
            "Redis atomic INCR/ZSET key per `(user_id, feature)`",
            "Fail cleanly with HTTP `429` & `Retry-After`",
            "Per-user session concurrency limit",
            "Keeping counters in Python process memory (breaks with >1 worker)",
            "Applying global limits instead of per-user isolation",
            "Why rate limit `GET` vs `POST` AI turns differently?",
            "How handle Redis temporary unavailability safely?",
            (
                "Redis coordinates consistent rate limits across worker processes cleanly using "
                "`user_id`-scoped keys."
            ),
            (
                "Reuse `AIRateLimiter` with distinct feature prefixes (`ai`, `exec`, "
                "`interview_turn`, `audio`)."
            ),
        ),
        (
            "fa-openapi-versioning",
            "OpenAPI Contracts & Layering",
            "easy",
            "fresher",
            (
                "Why should FastAPI routers stay thin controllers delegating to services and "
                "repositories?"
            ),
            "Decouples HTTP transport from domain logic",
            "Zero SQL inside route functions",
            "Clean unit testing without ASGI",
            "Writing raw SQLAlchemy queries inside `@router.post` functions",
            "Importing `fastapi.HTTPException` deep inside domain logic",
            (
                "Trace CareerPilot's dependency rule (`schemas -> models -> repositories -> "
                "services -> api/v1`)."
            ),
            "How keep Swagger accurate?",
            (
                "Thin controllers validate DTOs and invoke services; repositories own "
                "`user_id`-scoped queries (`zero IDOR`)."
            ),
            (
                "Domain services raise pure `AppError` exceptions so WebSocket and REST "
                "controllers share one core `InterviewEngine`."
            ),
        ),
    ],
)

_REACT_NEXT_NODE_FASTAPI = _PYTHON + _JAVA + _JS + _TS + _REACT + _NEXTJS + _NODE + _FASTAPI
PART1_QUESTIONS: tuple[QuestionSeed, ...] = _REACT_NEXT_NODE_FASTAPI
