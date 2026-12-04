"""Phase 6D Company Prep Packs (13 verified educational guides), STAR Coa
ch & System Design Studio."""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.interviews.models import CompanyPrepPack
from app.modules.interviews.schemas import (
    StarCoachOut,
    SystemDesignCheckOut,
    SystemDesignScenarioOut,
)


@dataclass(frozen=True)
class CompanyPackSeed:
    slug: str
    company_name: str
    company_type: str
    topics: tuple[str, ...]
    format_guidance_md: str
    dsa_topics: tuple[str, ...]
    fundamentals: tuple[str, ...]
    hr_themes: tuple[str, ...]
    behavioral_themes: tuple[str, ...]
    checklist: tuple[str, ...]
    source_urls: tuple[dict[str, str], ...]


COMPANY_PACK_SEEDS: tuple[CompanyPackSeed, ...] = (
    CompanyPackSeed(
        slug="google",
        company_name="Google",
        company_type="product",
        topics=("DSA", "Graph & DP Optimization", "System Design", "Googleyness & Leadership"),
        format_guidance_md=(
            "Public hiring docs highlight structured coding evaluations in a plain editor without "
            "autocomplete, step-by-step complexity analysis, system design for L4+, and "
            "collaborative"
            "'Googleyness' behavioral discussions."
        ),
        dsa_topics=(
            "Graphs & Shortest Path",
            "Dynamic Programming",
            "Trees & Tries",
            "Sliding Window",
        ),
        fundamentals=("Big-O Rigor", "Concurrency", "Distributed Caching", "Clean Code Testing"),
        hr_themes=("Role motivation", "Comfort with ambiguity", "Ethical engineering judgment"),
        behavioral_themes=(
            "Handling emergent ambiguity",
            "Elevating team inclusivity & peer review",
            "Learning quickly from public technical setbacks",
        ),
        checklist=(
            "Explain brute-force first, derive optimal Big-O cleanly before coding.",
            "Dry-run edge cases (empty inputs, negative values, cycles) aloud.",
            "Prepare 3 STAR stories highlighting constructive disagreement under ambiguity.",
        ),
        source_urls=(
            {"label": "Google Careers Portal", "url": "https://careers.google.com/"},
            {"label": "Google How We Hire", "url": "https://careers.google.com/how-we-hire/"},
        ),
    ),
    CompanyPackSeed(
        slug="microsoft",
        company_name="Microsoft",
        company_type="product",
        topics=("DSA", "OOP & Design Patterns", "Testing & Edge Cases", "Growth Mindset"),
        format_guidance_md=(
            "Public Microsoft interviewing guidance stresses problem solving in your chosen "
            "language, clean modular code with unit/edge-case tests, system scalability, and "
            "growth mindset / cross-team collaboration."
        ),
        dsa_topics=("Trees & BST", "Arrays & Strings", "Linked Lists & Stacks", "BFS/DFS"),
        fundamentals=("OOP Principles", "OS Threads & Locks", "REST APIs", "Unit Testing"),
        hr_themes=("Growth mindset", "Customer impact focus", "Long-term learning habits"),
        behavioral_themes=(
            "Adapting after critical feedback",
            "Mentoring peers or unblocking collaborators",
            "Turning ambiguous product goals into reliable releases",
        ),
        checklist=(
            "Write readable helper functions and proactively discuss test coverage.",
            "Review OOP SOLID patterns cleanly for practical class design prompts.",
            "Prepare examples demonstrating continuous improvement after mistakes.",
        ),
        source_urls=(
            {"label": "Microsoft Careers", "url": "https://careers.microsoft.com/"},
            {
                "label": "Microsoft Interview Tips",
                "url": "https://careers.microsoft.com/v2/global/en/interview-tips.html",
            },
        ),
    ),
    CompanyPackSeed(
        slug="amazon",
        company_name="Amazon",
        company_type="product",
        topics=(
            "Leadership Principles (STAR)",
            "DSA",
            "Low-Level Object Design",
            "Distributed Scale",
        ),
        format_guidance_md=(
            "Amazon public interviewing guides highlight structured STAR behavioral "
            "answers anchored"
            "in Leadership Principles (Ownership, Customer Obsession, Dive Deep, Bias for Action) "
            "paired with maintainable code and scalable system design."
        ),
        dsa_topics=("Hash Maps", "Heaps / Top-K", "Trees & Graph BFS", "Intervals & Greedy"),
        fundamentals=(
            "Low-Level OOP Design",
            "Availability & Retries",
            "Databases",
            "Observability",
        ),
        hr_themes=("Customer obsession", "Bias for action vs risk", "Ownership at scale"),
        behavioral_themes=(
            "Diving deep to trace root causes using data",
            "Delivering results despite constrained scope/deadlines",
            "Respectfully disagreeing and committing cleanly",
        ),
        checklist=(
            "Use strictly 'I' (not 'we') for Action steps in STAR answers with quantified Results.",
            "Have 6+ distinct project stories ready so you don't repeat one story across rounds.",
            "Practice clean OOP LLD exercises (rate limiter, parking/locker workflow).",
        ),
        source_urls=(
            {"label": "Amazon Jobs", "url": "https://www.amazon.jobs/"},
            {
                "label": "Interviewing at Amazon",
                "url": "https://www.amazon.jobs/content/en/how-we-hire/interviewing-at-amazon",
            },
        ),
    ),
    CompanyPackSeed(
        slug="meta",
        company_name="Meta",
        company_type="product",
        topics=(
            "High-Velocity Bug-Free Coding",
            "Product Architecture",
            "System Design",
            "Collaboration",
        ),
        format_guidance_md=(
            "Public Meta recruiting prep guides describe fast-paced 45-minute coding rounds (often "
            "2 problems with zero IDE hints), structured verification via manual dry-runs, and "
            "role-aligned architecture/execution behavioral interviews."
        ),
        dsa_topics=("Arrays & Two Pointers", "Trees & LCA", "Graph Traversal", "Binary Search"),
        fundamentals=("Latency & Feed Fan-Out", "Caching", "API Pagination", "Time-Space Proofs"),
        hr_themes=("Building fast safely", "Feedback culture", "Navigating conflicting priorities"),
        behavioral_themes=(
            "Resolving technical disagreement constructively",
            "Shipping iteratively with clear post-launch metrics",
            "Learning from a flawed initial assumption",
        ),
        checklist=(
            "Practice solving two clean medium problems concisely within 35–40 minutes.",
            "Verify variable states line by line aloud on edge cases before saying 'done'.",
            "Brush up on feed fan-out, rate limiting, and real-time messaging tradeoffs.",
        ),
        source_urls=(
            {"label": "Meta Careers", "url": "https://www.metacareers.com/"},
            {"label": "Meta Hiring Process", "url": "https://www.metacareers.com/hiring-process/"},
        ),
    ),
    CompanyPackSeed(
        slug="apple",
        company_name="Apple",
        company_type="product",
        topics=(
            "Team-Specific Deep Dive",
            "Memory/Performance Craft",
            "CS Core",
            "Product Quality",
        ),
        format_guidance_md=(
            "Apple public career information emphasizes team-specific interview loops "
            "tailored directly"
            "to the hiring org, prioritizing deep fundamentals (memory, concurrency, API craft, "
            "reliability) and attention to user privacy and detail."
        ),
        dsa_topics=("Trees & Graphs", "Bit Manipulation", "Strings & Parsing", "Caching LRU/LFU"),
        fundamentals=(
            "OS Memory & Threads",
            "Networking/TLS",
            "Concurrency Locks",
            "Privacy-by-Design",
        ),
        hr_themes=("Craftsmanship & detail", "Privacy values", "Cross-discipline collaboration"),
        behavioral_themes=(
            "Defending quality standards under schedule pressure",
            "Debugging elusive hardware/runtime or race issues",
            "Collaborating smoothly with designers or firmware teams",
        ),
        checklist=(
            "Read the specific Apple team job description deeply — questions map tightly "
            "to team stack.",
            "Expect deep follow-ups on memory safety, thread synchronization, and failure modes.",
            "Prepare one proud technical detail you refined beyond baseline requirements.",
        ),
        source_urls=(
            {"label": "Apple Careers", "url": "https://www.apple.com/careers/"},
            {"label": "Work at Apple", "url": "https://www.apple.com/careers/us/"},
        ),
    ),
    CompanyPackSeed(
        slug="netflix",
        company_name="Netflix",
        company_type="product",
        topics=(
            "Netflix Culture Memo",
            "High Ownership & Context",
            "Distributed Systems",
            "Candor",
        ),
        format_guidance_md=(
            "Public Netflix Careers & Culture resources highlight autonomous judgment "
            "('context, not"
            "control'), radical candor with respect, high-bar engineering pragmatism, and "
            "resilient"
            "cloud microservice architecture."
        ),
        dsa_topics=("Applied Data Modeling", "Concurrency & Async Flows", "Streaming & Buffers"),
        fundamentals=(
            "Fault Tolerance & Fallbacks",
            "Observability",
            "CDN Edge",
            "Idempotent APIs",
        ),
        hr_themes=(
            "Culture Memo alignment",
            "Giving/receiving direct feedback",
            "Autonomous scope",
        ),
        behavioral_themes=(
            "Delivering tough feedback respectfully and directly",
            "Making pragmatic architecture calls without heavy bureaucracy",
            "Admitting mistakes publicly and fixing root systems",
        ),
        checklist=(
            "Study the public Netflix Culture Memo carefully before HR/hiring-manager screens.",
            "Prepare concrete examples of high-autonomy decision-making and candid peer feedback.",
            "Demonstrate observability, graceful degradation, and latency awareness in design.",
        ),
        source_urls=(
            {"label": "Netflix Jobs", "url": "https://jobs.netflix.com/"},
            {"label": "Netflix Culture Memo", "url": "https://jobs.netflix.com/culture"},
        ),
    ),
    CompanyPackSeed(
        slug="atlassian",
        company_name="Atlassian",
        company_type="product",
        topics=(
            "Practical Code Design",
            "Data Structures (No Trick Puzzles)",
            "Team Values",
            "System Design",
        ),
        format_guidance_md=(
            "Public Atlassian engineering interview guides emphasize collaborative, "
            "practical coding"
            "(code design, clean refactoring, modularity, rate limiters/collections) and "
            "values alignment"
            "like 'Open company, no bullshit' and 'Play as a team'."
        ),
        dsa_topics=(
            "Hash Maps & Collections",
            "Sorting/Ranking",
            "Rate Limiter / Router Design",
            "Graphs",
        ),
        fundamentals=(
            "Clean Modular Refactoring",
            "Unit Test Structure",
            "REST & Postgres Modeling",
        ),
        hr_themes=("Openness & documentation", "Team play over heroics", "Customer empathy"),
        behavioral_themes=(
            "Unblocking teammates and writing shared documentation",
            "Navigating messy cross-team technical dependencies",
            "Balancing tech debt paydown with shipping milestones",
        ),
        checklist=(
            "Write clean extensible classes/functions you can extend when follow-up rules arrive.",
            "Ask clarifying API/edge-case questions cleanly before writing helper methods.",
            "Highlight PR reviews, postmortems, and cross-team teamwork in values rounds.",
        ),
        source_urls=(
            {"label": "Atlassian Careers", "url": "https://www.atlassian.com/company/careers"},
            {
                "label": "Atlassian Early Careers Guide",
                "url": (
                    "https://www.atlassian.com/company/career"
                    "s/resources/early-careers-interview-guide"
                ),
            },
        ),
    ),
    CompanyPackSeed(
        slug="uber",
        company_name="Uber",
        company_type="product",
        topics=(
            "Real-Time Geo/Scale Systems",
            "Graphs & Priority Queues",
            "Concurrency",
            "Execution",
        ),
        format_guidance_md=(
            "Public Uber Interview Prep hub describes structured stages across problem solving "
            "(graphs, heaps, concurrency), domain architecture for high-throughput "
            "stateful systems,"
            "and hiring-manager behavioral fit."
        ),
        dsa_topics=(
            "Graphs & Dijkstra",
            "Heaps & Scheduling",
            "Tries/Geo Indexing",
            "Sliding Windows",
        ),
        fundamentals=(
            "WebSockets / Real-Time Sync",
            "DB Sharding & Locking",
            "Idempotency",
            "Queues",
        ),
        hr_themes=("Speed with reliability", "High-stakes debugging", "Data-driven tradeoffs"),
        behavioral_themes=(
            "Mitigating production outages calmly under time pressure",
            "Simplifying complex pipelines to restore reliability",
            "Iterating quickly using live product telemetry",
        ),
        checklist=(
            "Refresh priority queues, shortest path / graph traversal, and concurrent "
            "state safety.",
            "Practice architecture sizing (QPS, bandwidth, Redis cache, retry/idempotency keys).",
            "Bring crisp metrics showing impact in past internships or builds.",
        ),
        source_urls=(
            {"label": "Uber Careers", "url": "https://www.uber.com/global/en/careers/"},
            {
                "label": "Uber Interview Prep Hub",
                "url": "https://www.uber.com/us/en/careers/interview-prep/",
            },
        ),
    ),
    CompanyPackSeed(
        slug="stripe",
        company_name="Stripe",
        company_type="product",
        topics=(
            "Practical Bug Hunting",
            "HTTP/API Integration",
            "Reliability & Idempotency",
            "PR Review",
        ),
        format_guidance_md=(
            "Stripe engineering hiring is publicly noted for practical multi-file "
            "codebases, real HTTP/JSON"
            "parsing, debugging failing tests, API design craftsmanship, and careful "
            "transactional correctness."
        ),
        dsa_topics=(
            "String/Log Parsing",
            "Maps & State Reconciliation",
            "Retry & Backoff Modeling",
        ),
        fundamentals=(
            "REST Idempotency",
            "ACID & Database Locks",
            "Precision Arithmetic",
            "Security",
        ),
        hr_themes=("User/merchant reliability", "Careful edge-case craft", "Written clarity"),
        behavioral_themes=(
            "Catching subtle correctness/security bugs before production",
            "Writing clear documentation & collaborating asynchronously",
            "Improving developer ergonomics for teammates",
        ),
        checklist=(
            "Practice reading unfamiliar existing code, diagnosing test failures, and "
            "writing clean patches.",
            "Double-check floating-point vs integer cents precision and HTTP idempotency headers.",
            "Show strong test discipline and clear written explanations in every round.",
        ),
        source_urls=({"label": "Stripe Jobs", "url": "https://stripe.com/jobs"},),
    ),
    CompanyPackSeed(
        slug="razorpay",
        company_name="Razorpay",
        company_type="fintech",
        topics=(
            "Fintech Reliability & Payments",
            "SQL/ACID Transactions",
            "DSA & Machine Coding",
            "APIs",
        ),
        format_guidance_md=(
            "Public Razorpay engineering & careers information emphasizes machine coding "
            "/ modular OOP,"
            "strong SQL and transactional consistency, webhooks/idempotency for financial "
            "states, and"
            "ownership in fast-moving fintech systems."
        ),
        dsa_topics=(
            "Arrays & Hashing",
            "Graphs/Trees",
            "Machine Coding (Clean OOP State Machines)",
        ),
        fundamentals=(
            "DB Isolation & Row Locks",
            "Idempotency Keys & Webhooks",
            "Queues & DLQ",
            "Security",
        ),
        hr_themes=("Trust in financial reliability", "Ownership mindset", "Learning fintech scale"),
        behavioral_themes=(
            "Ensuring zero silent data loss or double-charging bugs",
            "Shipping cross-service API contracts cleanly",
            "Handling incident alerts calmly and improving guardrails",
        ),
        checklist=(
            "Practice clean modular machine coding (clear classes, validation, unit tests).",
            "Explain PostgreSQL `SELECT FOR UPDATE`, idempotent webhook deduplication, "
            "and retries.",
            "Prepare project defense covering auth, validation, and concurrency hazards.",
        ),
        source_urls=(
            {"label": "Razorpay Jobs", "url": "https://razorpay.com/jobs/"},
            {"label": "Razorpay Open Roles", "url": "https://boards.greenhouse.io/razorpay"},
        ),
    ),
    CompanyPackSeed(
        slug="zoho",
        company_name="Zoho",
        company_type="product",
        topics=(
            "C/Java/Python Core Coding",
            "Low-Level Logic Without Builtins",
            "OOP Apps",
            "CS Basics",
        ),
        format_guidance_md=(
            "Public campus/developer hiring info highlights multi-round progressive "
            "problem solving:"
            "aptitude & dry-run code tracing, medium string/array algorithms cleanly "
            "implemented without"
            "shortcut libraries, console-app OOP architecture, and practical HR alignment."
        ),
        dsa_topics=("Matrix & String Parsing", "Arrays & Sorting", "Recursion & OOP App Modeling"),
        fundamentals=("Memory & Loops Mastery", "Clean Modular Classes", "DBMS/SQL Joins", "OOP"),
        hr_themes=("Long-term product craft", "Self-driven fundamentals", "Humility & teamwork"),
        behavioral_themes=(
            "Debugging core logic on paper without relying on heavy frameworks",
            "Building a complete end-to-end feature independently",
            "Staying patient while iterating through detailed requirements",
        ),
        checklist=(
            "Be sharp on manual array/string/matrix logic and step-by-step trace tables.",
            "Practice designing clean multi-class console apps cleanly (state + "
            "validation + search).",
            "Review academic projects cleanly with honest explanation of every module.",
        ),
        source_urls=({"label": "Zoho Corp Careers", "url": "https://careers.zohocorp.com/"},),
    ),
    CompanyPackSeed(
        slug="tcs",
        company_name="TCS",
        company_type="enterprise_service",
        topics=(
            "Campus CS Fundamentals",
            "Foundational Coding & SQL",
            "Project Defense",
            "HR Readiness",
        ),
        format_guidance_md=(
            "Public TCS India/NQT careers information outlines structured graduate "
            "screening covering"
            "quantitative/logical aptitude, foundational programming (strings/arrays/loops), core "
            "OOP/DBMS/SQL basics, final-year project explanation, and "
            "relocation/communication clarity."
        ),
        dsa_topics=("Number/String Manipulation", "Arrays & Hashing Basics", "Sorting & Searching"),
        fundamentals=(
            "OOP Concepts with Real Examples",
            "SQL Joins & 3NF",
            "SDLC & Git Basics",
            "OS",
        ),
        hr_themes=(
            "Adaptability across projects",
            "Relocation/shift clarity",
            "Continuous upskilling",
        ),
        behavioral_themes=(
            "Collaborating reliably in college capstone teams",
            "Picking up an unfamiliar language quickly cleanly",
            "Communicating clearly with clarity and professionalism",
        ),
        checklist=(
            "Master clean foundational coding problems with boundary checks (0, empty, "
            "duplicates).",
            "Explain your final-year project clearly: problem, your exact role, DB "
            "schema, & bugs fixed.",
            "Rehearse concise 60-second self-introduction and honest willingness-to-learn answers.",
        ),
        source_urls=(
            {"label": "TCS Careers", "url": "https://www.tcs.com/careers"},
            {"label": "TCS India Careers", "url": "https://www.tcs.com/careers/india"},
        ),
    ),
    CompanyPackSeed(
        slug="infosys",
        company_name="Infosys",
        company_type="enterprise_service",
        topics=("Core Programming & Pseudocode", "DBMS & SQL", "Project Architecture", "HR Fit"),
        format_guidance_md=(
            "Public Infosys recruiting resources outline online analytical/pseudocode assessments "
            "followed by technical + HR discussions centering on one primary programming language, "
            "DBMS/SQL normalization, OOP, and project defense."
        ),
        dsa_topics=("Arrays & Strings", "Basic Recursion/Greedy", "Stack/Queue Applications"),
        fundamentals=(
            "DBMS ACID & Normalization",
            "SQL Queries",
            "OOP & Exception Handling",
            "HTTP",
        ),
        hr_themes=("Structured communication", "Learning agility", "Team collaboration"),
        behavioral_themes=(
            "Receiving mentoring feedback constructively",
            "Delivering coursework/intern tasks before tight deadlines",
            "Explaining technical modules to non-technical reviewers",
        ),
        checklist=(
            "Pick one strongest language (Python/Java) and trace loops/recursion reliably.",
            "Write SQL `JOIN`, `GROUP BY`, `HAVING`, and `DENSE_RANK` queries without hesitation.",
            "Keep 2 crisp STAR stories ready covering teamwork and overcoming a tough "
            "technical hurdle.",
        ),
        source_urls=({"label": "Infosys Careers Portal", "url": "https://career.infosys.com/"},),
    ),
)

SYSTEM_DESIGN_SCENARIOS: tuple[SystemDesignScenarioOut, ...] = (
    SystemDesignScenarioOut(
        slug="url-shortener",
        title="High-Throughput URL Shortener",
        difficulty="easy",
        target_scale="10K redirects/sec, 100M stored short links, 5-year retention",
        prompt_md=(
            "Design a link-shortening service handling custom aliases, expiration, "
            "redirect latency"
            "< 20ms p95, and basic abuse prevention without open-redirect vulnerabilities."
        ),
        suggested_blocks=[
            "Client / Browser",
            "CDN / Edge",
            "API Gateway",
            "FastAPI Service",
            "Redis Cache",
            "PostgreSQL Primary",
        ],
        key_checklist=[
            "Functional & non-functional scope (read/write ratio ~100:1, 301 vs 302 semantics)",
            "Base62 encoding or counter-range allocator avoiding guessable sequential IDs",
            "Cache-Aside Redis strategy + thundering-herd TTL jitter",
            "PostgreSQL schema (PK short_code, indexed expiry) + URL validation against "
            "javascript:/SSRF",
        ],
    ),
    SystemDesignScenarioOut(
        slug="distributed-rate-limiter",
        title="Distributed API & AI Quota Limiter",
        difficulty="medium",
        target_scale="50K API checks/sec across multi-pod FastAPI cluster",
        prompt_md=(
            "Design a user-scoped rate limiter protecting LLM & speech endpoints across "
            "horizontally"
            "scaled API containers with atomic accuracy and explicit Redis failure policy."
        ),
        suggested_blocks=[
            "API Gateway",
            "FastAPI Cluster",
            "Redis Cluster (Lua Atomic)",
            "Metrics / Alerts",
        ],
        key_checklist=[
            "Clarify sliding-window vs token-bucket tradeoff cleanly",
            "Atomic Redis Lua script keyed per `(user_id, endpoint_tier)`",
            "HTTP `429` + `Retry-After` response headers cleanly documented",
            "Explicit fail-closed (costly AI) vs fail-open (read endpoints) outage policy",
        ],
    ),
    SystemDesignScenarioOut(
        slug="voice-interview-ws",
        title="Real-Time Turn-Based Voice Interview Room",
        difficulty="medium",
        target_scale="5K concurrent authenticated interview sessions",
        prompt_md=(
            "Design resilient stateful interview transport supporting WebSocket turn exchange, "
            "browser page-refresh recovery, consent-gated WebM clip storage, and zero "
            "cross-user leaks."
        ),
        suggested_blocks=[
            "Next.js Web Speech Client",
            "TLS / ALB",
            "FastAPI WebSocket Manager",
            "PostgreSQL Turns",
            "Consent-Gated Blob Store",
        ],
        key_checklist=[
            "JWT WebSocket auth + `user_id == session.user_id` check before sync",
            "Idempotent `client_turn_id` preventing duplicate submission on retries",
            "Durable turn persistence in Postgres enabling instant refresh/resume recovery",
            "Consent-gated audio blob validation (size limit, magic bytes, UUID path, purge flow)",
        ],
    ),
    SystemDesignScenarioOut(
        slug="async-resume-embedding-pipeline",
        title="Async Resume PDF & pgvector Pipeline",
        difficulty="hard",
        target_scale="1K concurrent resume uploads + semantic skill matching",
        prompt_md=(
            "Design a memory-bounded async pipeline parsing PDFs safely, generating "
            "384-dim embeddings,"
            "indexing `pgvector` HNSW, and rendering selectable-text exports reliably."
        ),
        suggested_blocks=[
            "Client Upload",
            "FastAPI Validator",
            "Redis Queue",
            "Bounded Worker Pool",
            "PostgreSQL + pgvector",
            "Object Storage",
        ],
        key_checklist=[
            "Stream chunk size limit + PDF/DOCX magic verification before worker enqueue",
            "Queue + DLQ + idempotent job keys protecting API latency & low-RAM hosts",
            "`user_id`-filtered SQL + HNSW `pgvector` pre-filtering avoiding cross-tenant leakage",
            "Explicit single-source export parity & cascade deletion across DB, vector, and blobs",
        ],
    ),
)

_PACK_SEED_LOCK = asyncio.Lock()
_NUMBER_RE = re.compile(
    r"(\d+(?:\.\d+)?%|\d+x|\$\d+|\d+\s*(?:ms|s|sec|min|hrs|users|rps|qps))", re.I
)


async def ensure_company_packs_seeded(session: AsyncSession) -> None:
    """Idempotently seed all 13 educational company interview prep packs."""
    async with _PACK_SEED_LOCK:
        count = int((await session.scalar(select(func.count()).select_from(CompanyPrepPack))) or 0)
        if count >= len(COMPANY_PACK_SEEDS):
            return
        existing = set((await session.scalars(select(CompanyPrepPack.slug))).all())
        try:
            async with session.begin_nested():
                for pack in COMPANY_PACK_SEEDS:
                    if pack.slug in existing:
                        continue
                    session.add(
                        CompanyPrepPack(
                            slug=pack.slug,
                            company_name=pack.company_name,
                            company_type=pack.company_type,
                            topics_json=list(pack.topics),
                            format_guidance_md=pack.format_guidance_md,
                            dsa_topics_json=list(pack.dsa_topics),
                            fundamentals_json=list(pack.fundamentals),
                            hr_themes_json=list(pack.hr_themes),
                            behavioral_themes_json=list(pack.behavioral_themes),
                            checklist_json=list(pack.checklist),
                            source_urls_json=list(pack.source_urls),
                            verified_date="2026-12-03",
                        )
                    )
                await session.flush()
        except IntegrityError:
            pass


def evaluate_star_response(
    *,
    prompt: str,
    situation: str,
    task: str,
    action: str,
    result: str,
) -> StarCoachOut:
    """Deterministic STAR structure & truth-guarded individual-ownership analyzer."""
    s_txt = situation.strip()
    t_txt = task.strip()
    a_txt = action.strip()
    r_txt = result.strip()

    s_score = 100.0 if len(s_txt.split()) >= 7 else (60.0 if s_txt else 0.0)
    t_score = 100.0 if len(t_txt.split()) >= 6 else (60.0 if t_txt else 0.0)

    a_words = a_txt.split()
    has_i = bool(re.search(r"\b(i|my|me)\b", a_txt, re.I))
    heavy_we = len(re.findall(r"\bwe\b", a_txt, re.I)) >= 2 and not has_i
    if len(a_words) >= 10 and has_i:
        a_score = 100.0
    elif len(a_words) >= 8:
        a_score = 72.0 if not heavy_we else 55.0
    elif a_txt:
        a_score = 45.0
    else:
        a_score = 0.0

    has_metric = bool(_NUMBER_RE.search(r_txt))
    if len(r_txt.split()) >= 6 and has_metric:
        r_score = 100.0
    elif len(r_txt.split()) >= 5:
        r_score = 70.0
    elif r_txt:
        r_score = 45.0
    else:
        r_score = 0.0

    overall = round(s_score * 0.15 + t_score * 0.15 + a_score * 0.40 + r_score * 0.30, 1)
    strengths: list[str] = []
    warnings: list[str] = []
    suggestions: list[str] = []

    if s_score >= 80:
        strengths.append("Situation establishes concrete context succinctly.")
    else:
        suggestions.append("Add 1–2 sentences framing the team/system constraint in Situation.")

    if t_score >= 80:
        strengths.append("Task clarifies your responsibility cleanly.")
    else:
        suggestions.append("State explicitly what goal or deadline you owned in Task.")

    if has_i and a_score >= 80:
        strengths.append("Action highlights clear first-person ('I') engineering execution.")
    elif heavy_we:
        warnings.append("Heavy use of 'we' without clear personal 'I' action.")
        suggestions.append("Replace passive 'we built' phrases with the exact steps YOU drove.")
    else:
        suggestions.append(
            "Detail concrete debugging, design, or tradeoff steps you took in Action."
        )

    if has_metric:
        strengths.append("Result includes measurable impact.")
    else:
        warnings.append(
            
                "No verified metric detected in Result (do NOT invent numbers — confirm "
                "actual outcome)."
            
        )
        suggestions.append(
            "Share an honest verified outcome (latency drop, bugs prevented, time saved)."
        )

    assembled = (
        f"[Prompt: {prompt or 'Behavioral STAR Story'}]\n"
        f"Situation: {s_txt or '[Missing]'}\n"
        f"Task: {t_txt or '[Missing]'}\n"
        f"Action: {a_txt or '[Missing]'}\n"
        f"Result: {r_txt or '[Missing]'}"
    )
    return StarCoachOut(
        overall_star_score_est=overall,
        component_scores={
            "situation": s_score,
            "task": t_score,
            "action": a_score,
            "result": r_score,
        },
        strengths=strengths,
        warnings=warnings,
        suggestions=suggestions,
        requires_metric_confirmation=not has_metric,
        polished_outline=assembled,
    )


def evaluate_system_design_submission(
    *,
    scenario_slug: str,
    components: list[str],
    connections: list[str],
    requirements_notes: str,
    capacity_notes: str,
    data_model_notes: str,
    tradeoffs_notes: str,
) -> SystemDesignCheckOut:
    """Evaluate architecture block coverage and engineering tradeoffs deterministically."""
    scenario = next((s for s in SYSTEM_DESIGN_SCENARIOS if s.slug == scenario_slug), None)
    text_blob = " ".join(
        [requirements_notes, capacity_notes, data_model_notes, tradeoffs_notes]
    ).lower()

    comp_set = {c.lower() for c in components}
    req_ok = len(requirements_notes.strip().split()) >= 10
    cap_ok = len(capacity_notes.strip().split()) >= 8 and bool(re.search(r"\d+", capacity_notes))
    data_ok = len(data_model_notes.strip().split()) >= 10
    tradeoff_ok = any(
        k in text_blob
        for k in ("cache", "retry", "failover", "queue", "limit", "index", "ttl", "shard")
    )

    block_score = min(30.0, len(comp_set) * 6.0) + min(10.0, len(connections) * 3.5)
    notes_score = (
        (15.0 if req_ok else 5.0 if requirements_notes.strip() else 0.0)
        + (15.0 if cap_ok else 5.0 if capacity_notes.strip() else 0.0)
        + (15.0 if data_ok else 5.0 if data_model_notes.strip() else 0.0)
        + (15.0 if tradeoff_ok else 5.0 if tradeoffs_notes.strip() else 0.0)
    )
    total = min(100.0, round(block_score + notes_score, 1))

    covered: list[str] = []
    missing: list[str] = []
    for label, ok in [
        ("Requirements & API scope", req_ok),
        ("Scale / capacity estimates", cap_ok),
        ("Data modeling & schema keys", data_ok),
        ("Bottleneck, caching & failure tradeoffs", tradeoff_ok),
    ]:
        (covered if ok else missing).append(label)

    if len(comp_set) < 3:
        missing.append("Add >= 3 connected architecture blocks (Client, API, Data/Cache).")

    return SystemDesignCheckOut(
        scenario_slug=scenario_slug,
        scenario_title=scenario.title if scenario else scenario_slug,
        readiness_estimate=total,
        covered_areas=covered,
        missing_areas=missing,
        block_count=len(components),
        connection_count=len(connections),
        guidance=(
            "Great foundation! Walk through single points of failure and cache invalidation next."
            if not missing
            else f"Next refine: {'; '.join(missing[:3])}."
        ),
    )
