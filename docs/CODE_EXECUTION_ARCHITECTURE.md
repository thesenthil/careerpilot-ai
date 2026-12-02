# Code Execution Architecture — CareerPilot AI

> **Scope:** Phase 5 Execution Boundary (`CodeExecutionGateway`) and Isolated Practice Sandboxes.

---

## 1. Non-Negotiable Architecture Rules

1. **Strict Separation from FastAPI:** `backend/app/adapters/execution/gateway.py` encapsulates all worker communication behind the `CodeExecutionGateway` protocol.
2. **Zero Host Execution of Untrusted Code:** CareerPilot AI **never** runs submitted code using Python `exec`/`eval`, unrestricted `subprocess` calls, or shell scripts on the API host, and **never** mounts `/var/run/docker.sock` inside the API container.
3. **Truthful Runtime Reporting:** Languages (`python`, `javascript`, `typescript`, `java`, `c`, `cpp`) display `is_verified = true` **only** when a real isolated worker responds cleanly on `/about` and `/languages`. When offline/disabled, `CodeExecutionGateway` returns `HTTP 503` rather than faking execution output.
4. **Separate SQL Isolation:** Learner SQL queries never connect to CareerPilot's main PostgreSQL instance (`careerpilot`). SQL challenges execute in ephemeral per-request SQLite `:memory:` sessions guarded by `set_authorizer` (read-only `SELECT`/`WITH` allowlist) and `set_progress_handler` opcode timeouts.

---

## 2. Execution Flow

```mermaid
flowchart LR
    UI["Monaco Workspace (/coding)"] -->|JWT + x-trace-id| API["FastAPI /api/v1/coding/*"]
    API -->|Size + Rate + Queue Checks| GW["CodeExecutionGateway\n(Judge0ExecutionGateway)"]
    GW -->|Disabled / No cgroup-v1 Worker| ERR["HTTP 503 ServiceUnavailable\n(No Host Fallback)"]
    GW -->|Private Operator Network| J0["External Judge0 CE + isolate Worker\n(Linux cgroup v1 · Non-Root · No Network)"]
```

---

## 3. Environment Compatibility Assessment (Windows Docker Desktop WSL2)

- **Host Observation:** Docker Desktop on Windows runs WSL2 with **`CgroupVersion=2`** (`cgroupfs`).
- **Judge0 CE (`isolate`) Constraint:** Standard Judge0 CE relies on `isolate`, which expects Linux **cgroup v1** hierarchies (`/sys/fs/cgroup/memory/...`) and **`privileged: true`** worker containers. Under Windows WSL2 `CgroupVersion=2`, standard Judge0 CE workers fail (`Status 13: Internal Error`) unless hosted on a Linux kernel VM configured with `systemd.unified_cgroup_hierarchy=0` (or an isolated gVisor/Firecracker worker host).
- **Configured Safe Default:** `CODE_EXECUTION_ENABLED=false` and `JUDGE0_BASE_URL=` stay disabled by default on Windows dev hosts while preserving full readiness to connect an isolated Linux cgroup-v1 worker URL over private networking.
