# Sandbox Threat Model & Isolation Controls — CareerPilot AI

---

## 1. Threat Assumptions
All user-submitted source code, custom `stdin`, and learner SQL statements are treated as **potentially hostile**. Ordinary Docker containers alone are never treated as a full kernel isolation boundary.

---

## 2. Threat & Mitigation Matrix

| Attack Vector | Control Enforced | Boundary Layer |
|---|---|---|
| **Infinite Loops / CPU Exhaustion** | Hard `cpu_time_limit_s` (`2.0s` default) + `wall_time_limit_s` (`5.0s`) + `max_processes_and_or_threads` (`16`) + asyncio timeout | `CodeExecutionGateway` + Worker |
| **Memory Bomb (`malloc` / list growth)** | `memory_limit_kb` (`262144 KB` = `256 MB`, capped `<= 512 MB`) + Signal/Stderr OOM classification | `CodeExecutionGateway` + Worker |
| **Fork Bombs / Spawn Spikes** | `max_processes_and_or_threads` enforced cleanly at submission payload; zero host subprocess execution | `CodeExecutionGateway` + `isolate` |
| **Network Exfiltration / SSRF from User Code** | `enable_network = False` forced on every worker job; worker never exposed publicly | Isolated Worker Sandbox |
| **Host Filesystem & Secret Leakage** | Temp `sandbox` box per job, `max_file_size = 1024 KB`, zero env-var/API-key propagation (`GEMINI_API_KEY`, `DATABASE_URL`, `REDIS_URL`, `JUDGE0_API_KEY` never enter worker env), secret scrubbing via `redact_secrets` | FastAPI Boundary + Worker |
| **Output Flooding (Stdout / Stderr)** | Byte-capped truncation (`execution_max_stdout_bytes = 65536`) flagging `output_limit_exceeded` | `CodeExecutionGateway` |
| **Queue & Concurrency DoS** | Per-user sliding-window limiter (`20/min` `cp:exec_rl`), pending queue cap (`8`), conservative semaphore (`2`) | Redis / In-Memory Limiter |
| **Hidden Test & Reference Solution Disclosure** | `ProblemTestCase.is_hidden` and `ProblemReferenceSolution` stripped from standard API serializers; AI prompts exclude hidden tests | Pydantic DTOs + Repository |
| **Learner SQL Injection into Production DB** | Isolated ephemeral per-request `:memory:` SQLite session; `set_authorizer` blocks `INSERT`/`UPDATE`/`DELETE`/`DROP`/`ALTER`/`ATTACH`/`PRAGMA`/`sqlite_master`; `set_progress_handler` aborts long scans cleanly | `sql_engine.py` |
| **Mock-Assessment Timer / AI Manipulation** | Authoritative server `expires_at` deadlines & backend `allow_ai_hints` lock rejecting mid-assessment hint requests (`HTTP 403`) | Assessment Service |

---

## 3. Known Remaining Limitations
1. Windows Docker Desktop (`CgroupVersion=2` WSL2) cannot host stock Judge0 `isolate` without a separate Linux cgroup-v1 VM/host or dedicated Firecracker/gVisor microVM pool.
2. When `CODE_EXECUTION_ENABLED=false`, live execution requests return HTTP `503 Service Unavailable` transparently so mocked/fake verdicts are never presented as real code execution.
3. Learner SQL execution runs against isolated in-memory SQLite 3.50.4 syntax (supporting CTEs, `JOIN`s, aggregations, and SQL standard window functions), not multi-tenant PostgreSQL roles.
