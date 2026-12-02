"""Original Interview Bank Part 4: System Design, HR, Behavioral & Campus (60 questions)."""

from __future__ import annotations

from app.modules.interviews.catalog.bank_part1_languages_web import _build
from app.modules.interviews.catalog.categories_personas import QuestionSeed

_ROLES_ARCH = ("Software Engineer", "Backend Engineer", "Senior Engineer")
_ROLES_ALL = ("Software Engineer", "Backend Engineer", "Full-Stack Engineer", "Intern")
_ROLES_CAMPUS = ("Campus Intern", "Graduate Engineer", "Software Engineer")

_SYS_DESIGN = _build(
    "system_design",
    "system_design",
    _ROLES_ARCH,
    [
        (
            "sd-url-shortener",
            "Scalable URL Shortener Design",
            "easy",
            "entry",
            "Design a scalable URL shortener handling 10K redirects/sec with custom short aliases.",
            "Separate read-heavy redirect cache (Redis) from durable DB (Postgres)",
            "Base62 encoding over counter/range allocator or salted random ID + collision check",
            "Return 302 (analytics) vs 301 (CDN-cached permanent) intentionally",
            "Running sequential auto-increment exposing business volume trivially",
            "Using MD5 hashes truncated to 6 chars without collision handling",
            "Compute QPS and 5-year metadata storage size cleanly.",
            "Defend against open-redirect abuse and hot viral links cleanly.",
            "Read-heavy link redirection scales cleanly with Redis caching + read replicas while "
            "range-sharded or random Base62 IDs avoid write contention.",
            "Clarify QPS & retention, model `links(short_code PK, target_url, owner_id)`, cache "
            "hot codes in Redis + CDN edge, and rate-limit creation.",
        ),
        (
            "sd-rate-limiter",
            "Distributed API Rate Limiter",
            "medium",
            "mid",
            "Design a distributed rate limiter protecting AI endpoints across multiple API pods.",
            "Algorithms: Token Bucket (bursty) vs Sliding Window Log/Counter",
            "Atomic Redis Lua script ensures check-and-increment without races",
            "Return HTTP `429` with `Retry-After` and `X-RateLimit-*` headers",
            "Storing counters inside per-pod Python dicts (multiplies limits by pod count)",
            "Blocking requests cleanly when Redis goes down without explicit fail-mode choice",
            "Compare fail-open vs fail-closed policy for auth vs AI billing endpoints.",
            "Key cleanly by `user_id:endpoint` vs IP for shared NAT campuses.",
            "Centralizing counters in Redis via atomic scripts prevents cross-worker races while "
            "explicit fail policies balance safety vs availability.",
            "Use Redis sliding-window/token-bucket Lua scripts keyed by `user_id` + route tier, "
            "and fail closed on costly AI routes if protection requires.",
        ),
        (
            "sd-notification-system",
            "Multi-Channel Notification Delivery",
            "medium",
            "entry",
            (
                "Design an email + in-app + push reminder system for scheduled interviews and "
                "follow-ups."
            ),
            "User preference & consent check before enqueueing external sends",
            "Priority queues separate urgent OTPs from batch study reminders",
            "Idempotency keys + exponential backoff + DLQ stop duplicate/lost mail",
            "Sending SMTP/push synchronously inside the API login/save HTTP request",
            "Bombarding users repeatedly when worker retries after partial batch crash",
            "How avoid thundering herd at 9:00 AM daily digests?",
            "Track delivery telemetry cleanly without logging sensitive email body.",
            "Asynchronous topic queues with strict consent gates, per-provider rate limits, and "
            "idempotent ledger keys guarantee reliable delivery cleanly.",
            "Publish reminder events to durable queues, check user opt-in settings, shard workers "
            "by priority, and log delivery status IDs safely.",
        ),
        (
            "sd-chat-websocket",
            "Real-Time Voice/Text Interview Session Transport",
            "medium",
            "mid",
            (
                "Design stateful real-time interview sessions connecting browser clients to "
                "FastAPI workers."
            ),
            "Authenticate WebSocket handshake + verify `session.user_id == current_user.id`",
            "Persist turns idempotently in Postgres allowing mid-session refresh recovery",
            "Use Redis Pub/Sub or sticky routing when fan-out spans multiple API pods",
            "Holding unsaved session transcript purely inside process memory",
            "Allowing unauthenticated WebSocket rooms accessed purely by UUID",
            "Handle intermittent mobile Wi-Fi drops gracefully without duplicate turns.",
            "Design heartbeat pings avoiding ALB idle closure.",
            "Durable turn persistence + client message sequence IDs guarantee zero data loss on "
            "WebSocket disconnects or browser refreshes.",
            "Validate JWT during WS handshake, assign `client_turn_id` for idempotency, persist "
            "turns immediately to Postgres, and support REST fallback cleanly.",
        ),
        (
            "sd-search-autocomplete",
            "Low-Latency Question & Skill Autocomplete",
            "medium",
            "entry",
            "Design <50ms autocomplete across 100K interview topics, skills, and job titles.",
            "Prefix Trie / Postgres trigram (`pg_trgm`) / Redis sorted sets cleanly",
            "Client debouncing (200ms) + request cancellation (`AbortController`)",
            "Rank suggestions by frequency/relevance while sanitizing query strings",
            "Firing full `%term%` unindexed `ILIKE` queries on every keystroke",
            "Displaying stale out-of-order responses from slower earlier requests",
            "When does `pg_trgm` GIN index replace custom distributed Trie clusters?",
            "Handle typo tolerance cleanly via trigram similarity.",
            "Debouncing cuts load 5x while in-memory prefix caches or `pg_trgm` GIN indexes keep "
            "reads sub-20ms without premature infrastructure.",
            "Debounce input in React with `AbortController`, query trigram/cached prefix ranker, "
            "and serve top 10 normalized suggestions under 30ms.",
        ),
        (
            "sd-job-crawler-scheduler",
            "Distributed Async PDF & Embedding Pipeline",
            "medium",
            "mid",
            "Design an async job pipeline parsing resumes, exporting PDFs, and indexing memories.",
            "Enqueue lightweight job IDs into durable broker (Redis/SQS/Celery)",
            "Bound worker concurrency and memory limits preventing OOM spikes",
            "Expose job status polling/SSE cleanly with DLQ alerting",
            "Executing heavy CPU/OCR parsing directly inside synchronous FastAPI routes",
            "Sharing unvalidated raw user filenames across worker scratch paths",
            "How avoid duplicate concurrent PDF exports when user double-clicks?",
            "Isolate untrusted file parsing cleanly with resource caps.",
            "Separating job ingestion from bounded worker pools protects interactive API tail "
            "latency while status endpoints keep UX responsive.",
            "Accept upload, verify bytes + mime safely, save job `pending` in DB, process on "
            "bounded worker with retry/timeout, and publish status updates.",
        ),
        (
            "sd-news-feed-timeline",
            "Fan-Out on Write vs Read (Activity Feeds)",
            "hard",
            "senior",
            "Contrast fan-out-on-write vs fan-out-on-read for social feeds with celebrity skew.",
            "Push (fan-out-on-write) precomputes fast reads cleanly for normal users",
            "Pull (fan-out-on-read) merges on query time avoiding 10M-write storms",
            "Hybrid splits normal authors via push and high-follower celebrities via pull",
            "Fan-out-on-writing 50 million inbox rows when one celebrity posts",
            "Ignoring pagination cursor stability when new posts prepend live",
            "Design keyset cursor pagination instead of slow `OFFSET`.",
            "Cache recent celebrity posts in Redis cleanly.",
            "Hybrid push-pull balances ultra-fast user inbox reads against write amplification "
            "from skew/celebrity nodes.",
            "Push posts to followers for <10K follower accounts, merge celebrity timelines at read "
            "time, and paginate via `(created_at, id)` keysets.",
        ),
        (
            "sd-distributed-cache-patterns",
            "Caching Topologies & Thundering Herd Mitigation",
            "medium",
            "mid",
            "Contrast Cache-Aside, Write-Through, and Write-Behind plus hot-key stampede defense.",
            "Cache-Aside lets app check cache -> miss -> load DB -> backfill cleanly",
            "Mitigate stampede with singleflight/mutex lock + jittered TTLs",
            "Invalidate carefully on writes (update DB then delete cache key)",
            "Adding identical 3600s TTL to 10K catalog keys causing synchronized spikes",
            "Treating Redis cache as durable primary storage without DB persistence",
            "Why prefer deleting stale cache entries over updating cache concurrently?",
            "Protect DB against cache penetration on nonexistent IDs cleanly.",
            "Adding TTL jitter plus singleflight request coalescing protects downstream Postgres "
            "when popular keys expire under concurrent load.",
            "Use Cache-Aside for read-heavy catalogs with TTL jitter, coalesce concurrent misses "
            "per key, and invalidate cache keys deterministically after DB commit.",
        ),
        (
            "sd-metrics-timeseries",
            "Telemetry & Readiness Analytics Pipeline",
            "medium",
            "mid",
            (
                "Design scalable interview practice telemetry & readiness charts without "
                "slowing turns."
            ),
            "Buffer or emit non-blocking events decouple analytics from live turns",
            "Pre-aggregate daily/category rollups rather than scanning raw JSON",
            "Strip PII/transcripts keeping user-scoped numeric aggregates cleanly",
            "Running 6 heavy full-history joins synchronously on every turn submit",
            "Logging raw answer audio blobs inside metric event rows",
            "Contrast row-based Postgres aggregates vs materialized rollups.",
            "Keep analytics strictly user-scoped (`user_id`) and transparent.",
            "Separating turn ingestion from lightweight incremental rollups keeps readiness "
            "dashboards instant without taxing interactive interviews.",
            "Persist objective `SpeechMetric` & `AnswerEvaluation` scores on turn/session end "
            "and serve indexed SQL aggregations into Recharts widgets.",
        ),
        (
            "sd-multi-region-consistency",
            "CAP Theorem, Idempotency & Saga Patterns",
            "hard",
            "senior",
            (
                "How handle distributed multi-step workflows (e.g., audio delete + DB + vector "
                "cleanup)?"
            ),
            "Saga / Outbox pattern persists intent atomically with domain DB change",
            "Compensating steps or idempotent cleanup workers eliminate orphan blobs",
            "Explain CAP tradeoff during network partition: CP vs AP availability",
            "Running cross-service 2PC locks over unreliable WAN links",
            "Ignoring partial failure leaving unowned S3 files after DB row delete",
            "Trace transactional Outbox polling vs CDC cleanup cleanly.",
            "Design safe account deletion across Postgres, pgvector, and disk files.",
            "Transactional outbox + idempotent compensations ensure external storage and DB stay "
            "eventually consistent without fragile distributed locks.",
            "Commit DB deletion + outbox cleanup task inside one ACID transaction, then delete "
            "disk files idempotently with retries until storage confirms removal.",
        ),
    ],
)

_HR = _build(
    "hr",
    "hr",
    _ROLES_ALL,
    [
        (
            "hr-tell-me-about-yourself",
            "Structured 60-Second Self-Introduction",
            "easy",
            "fresher",
            "Answer 'Tell me about yourself' concisely for your target engineering role.",
            "Present (current projects/role) -> Past (2 proven strengths) -> Future",
            "Quantify impact cleanly and finish in 60–90 seconds",
            "Tailor highlights directly to the target team's core stack & problems",
            "Reciting entire childhood/school biography line by line",
            "Speaking >4 minutes without pausing cleanly for interviewer follow-ups",
            "Compress the same story cleanly into a crisp 30-second elevator pitch.",
            "How frame a career switch or academic background positively?",
            "Strong introductions connect proven technical ownership to why this specific role "
            "is the natural next step cleanly.",
            "Start with current focus (e.g., full-stack FastAPI/Next.js projects), cite 1–2 "
            "measurable builds, and close with why this role fits.",
        ),
        (
            "hr-why-this-role-company",
            "Motivation & Role Alignment",
            "easy",
            "fresher",
            "Why are you interested in this specific role and engineering environment?",
            "Connect product domain, engineering scale, or learning curve to skills",
            "Cite concrete product usage, architecture blogs, or team mission",
            "Show genuine curiosity about problems the team solves",
            "Giving generic flattery usable for any random company ('great culture')",
            "Focusing solely on compensation, remote perks, or brand prestige",
            "What do you ask an HR vs Engineering interviewer at the end?",
            "How tie your recent GitHub project directly to the company domain?",
            "Specific, researched connections demonstrate real motivation and preparedness far "
            "better than vague praise.",
            "Reference a real engineering/product challenge from public docs, connect your own "
            "relevant build experience, and share what you want to learn.",
        ),
        (
            "hr-strengths-growth-area",
            "Strengths & Honest Growth Areas",
            "easy",
            "entry",
            "Discuss a genuine engineering strength backed by evidence and an active growth area.",
            "Pair claimed strength directly with a specific verified outcome",
            "Pick a real non-fatal growth area + concrete active habit improving it",
            "Reflects self-awareness without robotic humblebrags",
            "Saying 'I work too hard' or 'I am a perfectionist' as fake weakness",
            "Naming a disqualifying core gap ('I hate teamwork or testing')",
            "How describe improving system-design estimation or public speaking?",
            "Give evidence proving progress on your growth area over 3 months.",
            "Authentic answers pair verified execution strengths with real habits showing steady "
            "self-directed improvement.",
            "Highlight structured debugging with measurable latency win as strength, and explain "
            "active practice steps addressing early architecture estimation.",
        ),
        (
            "hr-career-goals-3yr",
            "Short & Medium-Term Career Vision",
            "easy",
            "entry",
            "Where do you hope to grow technically over the next two to three years?",
            "Balance immediate execution mastery with realistic scope progression",
            "Show enthusiasm for mentoring, reliability ownership, or domain depth",
            "Align ambitions realistically with the role's natural trajectory",
            "Saying 'I want your VP job in 18 months' or 'No idea at all'",
            "Sounding as though this job is merely a 3-month stepping stone away",
            "Contrast individual-contributor depth vs management curiosity honestly.",
            "How adapt goals neatly between startup vs large product companies?",
            "Grounded growth goals show commitment to mastering core craft first while expanding "
            "system and mentorship impact steadily.",
            "Aim in Year 1 to ship reliable end-to-end features cleanly, and by Years 2–3 lead "
            "cross-module design reviews and mentor new interns.",
        ),
        (
            "hr-compensation-expectations",
            "Salary Expectations & Offer Clarity",
            "medium",
            "entry",
            "How respond professionally when asked early for target salary expectations?",
            "Anchor politely in researched market bands for role, level, and location",
            "Express excitement for fit while inviting sharing the budgeted range",
            "Discuss total compensation (base, bonus, equity, benefits) neutrally",
            "Giving an arbitrary unresearched number under pressure cleanly",
            "Sounding confrontational or secretive during routine screening",
            "Respond gracefully if pushed again on an automated screening form.",
            "Evaluate competing offers weighing growth/mentor quality cleanly.",
            "Collaborative framing gathers band clarity first, cites transparent market research, "
            "and keeps negotiations professional cleanly.",
            "Share enthusiasm for the role, ask for the team's budgeted range if open, or state a "
            "well-researched band reflecting role level and scope.",
        ),
        (
            "hr-relocation-notice-logistics",
            "Availability, Notice Period & Hybrid Fit",
            "easy",
            "fresher",
            "How communicate notice period, remote/hybrid preference, and start dates clearly?",
            "Be 100% accurate about exam dates, notice buyout, or relocation timelines",
            "Demonstrate planning around clean handovers in current role/university",
            "Clarify shift/timezone compatibility upfront without surprises",
            "Promising 'immediate join' when bound by a rigid 60-day notice",
            "Raising strict schedule constraints only at final offer signing",
            "Explain how you handle remote asynchronous communication cleanly.",
            "Negotiate start-date flexibility professionally.",
            "Transparent logistics early build immediate trust with recruiters and avoid painful "
            "offer-stage cancellations.",
            "State exact notice/graduation dates upfront, confirm hybrid/timezone readiness, and "
            "explain how you document clean work handovers.",
        ),
        (
            "hr-handling-rejection-gaps",
            "Career Gaps, Job Switches & Rejection",
            "medium",
            "mid",
            (
                "Explain a short gap, quick job switch, or missed target thoughtfully without "
                "bitterness."
            ),
            "State facts briefly and neutrally without badmouthing past teams",
            "Highlight deliberate upskilling, caregiving, or projects during gaps",
            "Show clear lesson learned about role fit criteria moving forward",
            "Criticizing former managers or colleagues defensively in HR screens",
            "Over-explaining sensitive personal details defensively",
            "Keep explanation under 45 seconds before pivoting forward.",
            "Describe one constructive change made after past interview rejection.",
            "Owned, concise, forward-looking explanations earn respect far better than long "
            "defensive justifications.",
            "Summarize the transition factually in two sentences, mention skills/projects kept "
            "sharp, and state clearly what alignment you now seek.",
        ),
        (
            "hr-feedback-coachability",
            "Receiving Constructive Feedback",
            "easy",
            "fresher",
            "Tell me about constructive feedback that changed how you work.",
            "Show openness without ego when code/design review challenged you",
            "Summarize concrete feedback cleanly plus why it held merit",
            "Describe durable workflow change adopted afterward",
            "Framing feedback where 'actually I was right all along'",
            "Picking trivial nitpicks rather than real collaboration/engineering habits",
            "How give candid respectful feedback in PR reviews yourself?",
            "Distinguish actionable behavioral feedback from vague criticism.",
            "Coachability signals fast onboarding velocity: strong engineers seek clarity, adapt "
            "habits, and verify impact afterward.",
            "Share feedback like rushing PR context; explain starting structured PR summaries + "
            "pre-checks and how review cycles sped up afterward.",
        ),
        (
            "hr-work-life-priorities",
            "Managing Competing Deadlines Professionally",
            "medium",
            "entry",
            "Two urgent asks hit you Friday afternoon. How prioritize and communicate clearly?",
            "Triage by user impact, dependency blockers, and true deadline flexibility",
            "Communicate tradeoffs transparently early with stakeholders",
            "Offer realistic sequencing rather than silently slipping both",
            "Saying 'yes' blindly to everything then missing Monday quietly",
            "Silently dropping lower-visibility reliability bugs permanently",
            "Write a 3-line Slack update proposing clear reprioritization.",
            "How avoid recurring last-minute fire drills structurally?",
            "Clear triage plus early proactive communication keeps stakeholders aligned without "
            "silent quality shortcuts.",
            "Confirm severity & scope of both requests, propose sequenced ETA transparently to "
            "leads, protect test gates, and post brief progress updates.",
        ),
        (
            "hr-closing-questions",
            "Smart Candidate Closing Questions",
            "easy",
            "intern",
            "What thoughtful questions should a candidate ask interviewers in the final 5 minutes?",
            "Ask about team engineering bottlenecks, 90-day success, or recent wins",
            "Show genuine engagement with what the interviewer shared earlier",
            "Tailor questions to persona (HR vs Tech Lead vs EM)",
            "Saying 'No questions, everything was covered!' at the end",
            "Asking questions easily answered on the company homepage",
            "Write two high-signal questions for an Engineering Manager vs Staff Eng.",
            "Avoid sounding rehearsed by tying to earlier round context.",
            "Sharp closing questions uncover real team health and leave an impression of peer-"
            "level engineering curiosity.",
            "Ask what distinguishes top performers in the first 90 days, current technical debt "
            "priorities, and how design/code feedback flows.",
        ),
    ],
)

_BEHAVIORAL = _build(
    "behavioral",
    "behavioral",
    _ROLES_ALL,
    [
        (
            "beh-star-conflict-teammate",
            "Resolving Technical Disagreement Respectfully",
            "medium",
            "entry",
            (
                "Describe a time you disagreed strongly with a teammate or lead on a technical "
                "decision."
            ),
            "STAR: Situation -> Task -> Individual Action -> Measurable Result",
            "Focus on objective benchmarks/tradeoffs rather than personal ego",
            "Demonstrate listen-first curiosity & shared team commitment",
            "Saying 'They didn't know better so I overrode them'",
            "Describing 'we' throughout without clarifying your specific Action",
            "What if your preferred approach was NOT chosen? How commit cleanly?",
            "How prevent similar design stalls earlier next time?",
            "Constructive disagreement isolates criteria first, gathers quick evidence cleanly, "
            "and commits wholeheartedly once aligned.",
            "Frame Situation/Task briefly, detail building a tiny benchmark prototype to compare "
            "latency objectively, and share outcome + mutual lesson.",
        ),
        (
            "beh-star-mistake-ownership",
            "Owning a Production Bug or Mistake",
            "medium",
            "entry",
            (
                "Tell me about a mistake or bug you caused and what systemic guard you added "
                "afterward."
            ),
            "Own responsibility directly without blaming QA, tools, or juniors",
            "Mitigate customer impact first -> root cause -> systemic fix",
            "Add permanent automation (test/lint/alert) preventing repeat failure",
            "Claiming 'I haven't made any real mistakes yet'",
            "Fixing symptom hastily without improving guardrails afterward",
            "Differentiate personal vigilance vs structural guardrails cleanly.",
            "How share a postmortem calmly without shaming anyone?",
            "High-ownership engineers stabilize impact quickly, state facts cleanly, and convert "
            "bugs into automated regression shields.",
            (
                "Explain deploying a missing migration index or broken validation, rolling back "
                "cleanlywithin minutes, adding CI integration test, and confirming zero "
                "recurrence."
            ),
        ),
        (
            "beh-star-ambiguity",
            "Delivering Under Ambiguous Requirements",
            "medium",
            "mid",
            (
                "Tell me about building a feature when requirements were incomplete or shifting "
                "rapidly."
            ),
            "Clarify core user problem & explicit non-goals upfront",
            "Slice an early testable MVP prototype to gather fast real feedback",
            "Document assumptions explicitly preventing silent rework later",
            "Waiting passively for days without asking clarifying questions",
            "Over-engineering speculative abstractions before validating core use",
            "Show how an early mockup/API contract saved engineering weeks.",
            "Balance speed vs clean tech-debt cleanup afterward.",
            "Reducing ambiguity means tightening feedback loops: define non-goals, validate thin "
            "slices early, and keep architecture modular.",
            (
                "Describe interviewing stakeholders briefly, shipping a 1-week scoped v1 behind a "
                "flag,iterating from usage data, and meeting launch goals."
            ),
        ),
        (
            "beh-star-tight-deadline",
            "Scope Tradeoffs Under Tight Deadlines",
            "easy",
            "fresher",
            (
                "Describe delivering a project under a tight deadline without wrecking code "
                "reliability."
            ),
            "Cut non-essential scope thoughtfully while preserving security/tests",
            "Communicate clear milestone risks before crunch becomes a surprise",
            "Track any deliberate tech shortcuts cleanly as follow-up tickets",
            "Deleting tests, security checks, or linters to finish 'faster'",
            "Pulling silent all-nighters masking broken team estimates",
            "What can safely defer vs what is non-negotiable under rush?",
            "Explain measuring post-launch debt paydown cleanly.",
            "Smart urgency trims nice-to-have UI polish cleanly while keeping auth, data safety, "
            "and test automation strictly intact.",
            "Negotiated deferring secondary filters to Phase 2, kept core schema & tests strict, "
            "hit launch safely on schedule, and shipped extras next sprint.",
        ),
        (
            "beh-star-helping-teammate",
            "Unblocking & Mentoring Peers",
            "easy",
            "fresher",
            "Share an example of helping a struggling teammate or onboarding someone effectively.",
            "Teach mental models & debugging habits rather than just pasting fixes",
            "Respect teammate autonomy while lowering friction via clean docs",
            "Show measurable improvement in their subsequent velocity/confidence",
            "Simply rewriting their entire PR silently without explaining why",
            "Coming across patronizing instead of collaborative",
            "How spot early silent struggles in remote/async teammates?",
            "Describe pairing cleanly vs documenting reusable team runbooks.",
            "Great peers multiply team capability through patience, shared mental models, and "
            "reusable checklists rather than hero fixes.",
            (
                "Paired to trace failing Docker DB config together, wrote a 5-step setup doc "
                "afterward,and saw next onboarding finish in half the time."
            ),
        ),
        (
            "beh-star-initiative",
            "Proactive Improvement Beyond Assigned Ticket",
            "medium",
            "mid",
            "Tell me about noticing a recurring team pain point nobody asked you to fix.",
            "Quantify baseline cost of the friction (slow CI, repeated bugs)",
            "Propose low-risk incremental improvement gaining team buy-in",
            "Measure real before/after savings honestly after shipping",
            "Refactoring an entire codebase unannounced causing giant merge conflicts",
            "Building a clever internal tool nobody adopted or maintained",
            "How secure buy-in before investing significant effort?",
            "Avoid 'resume-driven engineering' on unsolicited tools.",
            "Impactful initiative targets real team friction cheaply, proves value via clear "
            "before/after metrics, and stays maintainable.",
            "Measured 12-min CI bottleneck, split lint/unit caching in a 40-line PR reducing "
            "feedback loops by 50%, saving team hours weekly.",
        ),
        (
            "beh-star-hard-feedback-given",
            "Giving Candid Yet Respectful Feedback",
            "hard",
            "senior",
            "Describe giving difficult technical or behavioral feedback to a peer or collaborator.",
            "Focus strictly on specific observable work/behavior, never character",
            "Deliver privately, kindly, and promptly with constructive examples",
            "Confirm mutual understanding and agree on concrete next steps",
            "Leaving sarcastic public PR comments in team channels",
            "Delaying urgent feedback until end-of-semester evaluation",
            "Phrase a tough PR/reliability critique using SBI (Situation-Behavior-Impact).",
            "How react if the person pushes back initially?",
            "Respectful candor protects quality while preserving psychological safety by centering "
            "concrete examples and shared engineering goals.",
            "Scheduled quick private sync, shared concrete impact of unreviewed hotfixes, aligned "
            "on checklist pairing, and restored green releases.",
        ),
        (
            "beh-star-learning-fast",
            "Mastering an Unfamiliar Stack Quickly",
            "easy",
            "intern",
            "Tell me about learning an unfamiliar technology rapidly to deliver a real feature.",
            "Focus on structured mental model first (official docs, minimal repro)",
            "Verify understanding via small isolated tests before full integration",
            "Document pitfalls so future learners benefit cleanly",
            "Copy-pasting uninspected snippets until linter stops complaining",
            "Skipping fundamentals debugging blindly for hours",
            "How validate AI-assisted explanations while learning a new stack?",
            "Describe key difference vs a stack you already knew well.",
            "Fast learners map new abstractions back to fundamentals, test small hypotheses early, "
            "and verify AI/docs claims against real behavior.",
            "Learned FastAPI async SQLAlchemy over 3 days via docs + tiny sandbox tests, isolated "
            "session lifecycle rules cleanly, and shipped feature error-free.",
        ),
        (
            "beh-star-data-decision",
            "Using Metrics/Evidence to Change Direction",
            "medium",
            "mid",
            (
                "Share a time telemetry, user behavior, or test metrics disproved your initial "
                "hypothesis."
            ),
            "State initial assumption clearly plus why it seemed reasonable",
            "Explain concrete evidence/metric showing actual bottleneck",
            "Pivot cleanly without sunk-cost attachment",
            "Defending sunk work despite telemetry proving users ignored it",
            "Cherry-picking one supportive comment over representative metrics",
            "How instrument features cleanly upfront to learn fast?",
            "Balance quantitative metrics with qualitative user friction notes.",
            "Detaching ego from code lets evidence guide iterations cleanly toward genuine user "
            "outcomes.",
            "Expected custom templates to drive reuse, analytics showed step-1 upload drop-off, "
            "refocused sprint on upload clarity lifting completion cleanly.",
        ),
        (
            "beh-star-cross-functional",
            "Collaborating Across Non-Technical Stakeholders",
            "medium",
            "entry",
            "Describe translating complex engineering constraints cleanly to non-technical leads.",
            "Frame technical debt/risks in user outcomes, timelines, or cost terms",
            "Present 2–3 clear options with explicit tradeoffs instead of flat 'no'",
            "Confirm alignment in plain written follow-ups",
            "Using obscure jargon ('OOMKilled cgroup WAL') to dodge questions",
            "Hiding implementation risk until deadline week",
            "Explain database migration lock risk simply to a PM.",
            "Design clean visual tradeoff options quickly.",
            "Translating architecture constraints into clear user risk and sequenced options turns "
            "conflict into joint decision-making cleanly.",
            "Compared quick risky hack vs safe phased migration in clear time/reliability options "
            "to PM, earning clean budget for safe rollout.",
        ),
    ],
)

_COMM = _build(
    "communication",
    "communication",
    _ROLES_ALL,
    [
        (
            "comm-eli5-technical",
            "Explaining Complex Tech to Non-Engineers",
            "easy",
            "fresher",
            "Explain APIs, caching, or encryption cleanly to a non-technical stakeholder in 60s.",
            "Use accurate relatable analogy without distorting security/limits",
            "Connect explanation directly to business risk, speed, or user cost",
            "Check comprehension concisely instead of lecturing",
            "Drowning listeners in acronym soup without purpose",
            "Oversimplifying analogies until false guarantees are implied",
            "Explain why API rate limiting prevents bill spikes to finance lead.",
            "Contrast technical vs executive 2-sentence summary.",
            "Precision without jargon builds cross-team credibility cleanly while staying honest "
            "about edge cases and tradeoffs.",
            "Describe cache like keeping frequently requested forms on desk instead of walking "
            "to archive every time, cutting wait times and server load.",
        ),
        (
            "comm-thinking-aloud",
            "Structured Thinking Aloud During Hard Problems",
            "easy",
            "entry",
            (
                "How communicate clearly during coding or design rounds when you hit a brief "
                "mental block?"
            ),
            "State known constraints, baseline brute-force idea, and exact blocker",
            "Narrow down hypothesis explicitly ('testing whether sorting unlocks O(N)')",
            "Invite interviewer collaboration constructively instead of silent panic",
            "Sitting completely silent for 3 minutes staring at screen",
            "Verbalizing disjointed random keywords continuously without structure",
            "Demonstrate recovering cleanly from realizing an O(N^2) mistake mid-way.",
            "Separate clarifying questions upfront from implementation monologue.",
            "Structured narration exposes sound engineering judgment cleanly even before optimal "
            "code finishes.",
            "Confirm constraints first, state O(N^2) baseline + why it exceeds bounds, trace two-"
            "pointer improvement on small example, then code cleanly.",
        ),
        (
            "comm-clarifying-questions",
            "High-Signal Clarifying Questions Upfront",
            "easy",
            "intern",
            (
                "Given 'Design a resume feedback service', ask top 5 clarifying questions in 45 "
                "seconds."
            ),
            "Clarify target users/QPS, sync vs async latency target, file types/limits",
            "Ask security/privacy constraints (consent, retention, truth rules)",
            "Confirm explicit non-goals cleanly before drawing boxes",
            "Jumping into Kubernetes clusters before knowing file size or traffic",
            "Asking 20 trivial questions wasting 10 minutes",
            "Prioritize top 3 questions if interviewer says 'you decide assumptions'.",
            "Verify edge cases cleanly (max file size, duplicate submits).",
            "Focused upfront questions prevent designing the wrong system cleanly and showcase "
            "product + reliability maturity.",
            (
                "Clarify max upload size, expected concurrent users, synchronous turnaround vs "
                "backgroundjobs, AI privacy/consent rules, and export format."
            ),
        ),
        (
            "comm-executive-summary",
            "Bottom-Line-Up-Front (BLUF) Technical Updates",
            "medium",
            "entry",
            "Write/speak a crisp BLUF incident or project status update for busy leadership.",
            "Lead immediately with status, user impact, and current ETA/decision",
            "Follow with 2–3 key bullets (root cause/mitigation/ask)",
            "Avoid long chronological detective stories before stating outcome",
            "Burying 'prod database recovered safely' at paragraph five",
            "Using ambiguous phrases ('looking into it soon') without owner/ETA",
            "Rewrite a rambling 8-line debug update into crisp 3-line BLUF.",
            "Handle honest uncertainty cleanly ('investigating X, next update 14:30 UTC').",
            "BLUF respects decision-makers' time by stating impact, action, and next milestone "
            "within the first 10 seconds.",
            "'Resolved: 429 rate bursts impacted mock voice turns for 6m (14:10–14:16 UTC). "
            "Restored burst cap cleanly; adding alert + load test by Friday.'",
        ),
        (
            "comm-tradeoff-articulation",
            "Comparing Technical Options Without Dogma",
            "medium",
            "mid",
            (
                "How articulate 'Option A vs Option B' tradeoffs persuasively in an "
                "architecture review?"
            ),
            "Evaluate along concrete axes: latency, complexity, cost, team skill",
            "State explicit recommendation + condition that would flip decision later",
            "Acknowledge genuine strengths of the rejected alternative fairly",
            "Saying 'Postgres is best because NoSQL is trash' dogmatically",
            "Refusing to commit ('it depends') without making a concrete choice",
            "Practice recommending modular monolith vs microservices for an 8-person team.",
            "State exact triggers indicating when to revisit the decision.",
            (
                "Balanced recommendation clarifies exact failure modes, acknowledges alternative "
                "costs,and defines objective inflection metrics."
            ),
            (
                "Recommend modular monolith first for fast ACID joins & low ops overhead; trigger "
                "splitonly if independent team release cadence or scaling diverges sharply."
            ),
        ),
        (
            "comm-pr-description",
            "Writing High-Signal Code Review Descriptions",
            "easy",
            "fresher",
            "What makes a pull request description easy and fast for senior engineers to review?",
            "Why (problem/link) -> What changed cleanly -> How verified (exact outputs)",
            "Highlight risky migrations, auth checks, or areas needing close review",
            "Keep PR diffs cohesive, small, and honest about known limitations",
            "Submitting 1,500-line mixed PRs titled simply 'Fixes and Phase updates'",
            "Claiming 'all tests pass' without running affected suites after final edit",
            "Summarize how to test a WebSocket auth PR cleanly.",
            "Separate mechanical formatting cleanly from business logic changes.",
            "Clear intent, risk callouts, and honest verification records turn hour-long reviews "
            "into confident 10-minute approvals.",
            (
                "State intent, list touched modules, call out IDOR/consent gates explicitly, "
                "paste reallint/test commands run, and note manual checklist items."
            ),
        ),
        (
            "comm-pushback-scope",
            "Saying 'Not Yet' Constructively to Scope Creep",
            "medium",
            "mid",
            "A stakeholder asks mid-sprint for 'one small extra AI button'. How respond clearly?",
            "Validate goal sympathetically before inspecting true hidden dependencies",
            "Expose realistic cost (schema, testing, privacy gate, sprint swap)",
            "Propose phased delivery: keep current commit green, queue cleanly next",
            "Saying blunt 'Impossible' angrily without offering options",
            "Sneaking unreviewed half-baked UI buttons into prod ('fake UI')",
            "Explain why fake/stubbed UI buttons destroy product trust.",
            "Document deferred items cleanly in backlog.",
            "Empathetic boundary-setting aligns on true engineering scope cleanly while guarding "
            "release quality and user trust.",
            "Appreciate the idea, explain required consent + API tests honestly, confirm keeping "
            "sprint ship date safe, and log prioritized ticket for next week.",
        ),
        (
            "comm-concise-verbal-pacing",
            "Handling Pauses, Questions & Concise Answers",
            "easy",
            "fresher",
            (
                "How avoid rambling in voice/video interviews and land points cleanly within 90 "
                "seconds?"
            ),
            "Headline summary first (10s) -> 2–3 structured pillars -> concrete example",
            "Pause comfortably for 1–2s to gather thoughts instead of rushing fillers",
            "Invite check-in ('Want me to dive deeper into DB indexing or caching?')",
            "Treating brief thinking silence as failure and rambling off-topic",
            "Answering a 'What is X?' prompt with a 4-minute unrelated tangent",
            "Practice trimming a 250-word technical answer cleanly to 110 sharp words.",
            "Use verbal signposts ('Two main tradeoffs here...') cleanly.",
            (
                "Headline-first answers with brief intentional pauses sound clearer, keep "
                "cognitive loadlow, and preserve two-way conversation rhythm."
            ),
            "Open with 1-sentence core takeaway, give two brief supporting mechanisms plus real "
            "code example, and ask which branch interviewer wants next.",
        ),
        (
            "comm-active-listening-pivots",
            "Responding to Interviewer Hints & Pivots",
            "medium",
            "entry",
            "The interviewer interrupts: 'What happens if Redis crashes right there?' How handle?",
            "Acknowledge question warmly cleanly without getting defensive",
            "Trace failure explicitly rather than brushing past edge cases",
            "Adapt design immediately incorporating the new constraint cleanly",
            "Talking over the interviewer to finish original memorized script",
            "Saying 'That won't happen on managed cloud' dismissively",
            "Show graceful recovery when a flaw in your own diagram is spotted.",
            "Check memory/DB fallback path cleanly on Redis failure.",
            "Interviewer probes test real-time adaptability, not perfection; treating hints as "
            "helpful checkpoints accelerates collaboration.",
            "Pause, validate the exact failure mode ('rate limit check throws connection error'), "
            "state explicit fail-closed/fallback behavior cleanly, and thank prompt.",
        ),
        (
            "comm-postmortem-writing",
            "Blameless Incident Postmortem Communication",
            "hard",
            "senior",
            (
                "Structure a blameless postmortem after an auth or AI outage affecting "
                "candidate mocks."
            ),
            "Timeline + Customer Impact + Root Cause (5 Whys) + Systemic Actions",
            "Assume people acted reasonably with available context & tooling",
            "Assign concrete dated engineering fixes (canary, test, quota alert)",
            "Blaming the engineer who clicked merge instead of missing CI guardrails",
            "Listing vague action items like 'Be more careful next time'",
            "Turn 'Developer ran bad script' into 2 strong systemic mitigations.",
            "Write transparent concise external status communication.",
            "Blameless culture uncovers hidden timing/tooling flaws honestly so systems improve "
            "instead of engineers hiding mistakes.",
            "Document exact UTC timeline, root cause across code + alerting gap, and ship "
            "automated migration checks + runbooks with assigned owners.",
        ),
    ],
)

_PROJECT = _build(
    "project_discussion",
    "project_discussion",
    _ROLES_ALL,
    [
        (
            "proj-architecture-walkthrough",
            "End-to-End Architecture Walkthrough",
            "easy",
            "fresher",
            (
                "Walk through your flagship software project's architecture, data flow, and "
                "boundaries."
            ),
            "High-level blocks (Frontend -> API -> Services -> DB/External) cleanly",
            "Highlight key state transitions, auth boundary, and key tradeoff",
            "Own specifically what YOU built, tested, and verified personally",
            "Claiming every module of a 5-person team project as sole work",
            "Listing library names ('used Next, FastAPI, Redis') without data flow",
            "Draw/trace one full request path from button click to DB commit.",
            "Name one architectural choice you would simplify today and why.",
            "Strong project walks trace a concrete user action top-to-bottom cleanly while "
            "owning personal contributions and honest tradeoffs.",
            "Explain UI request with trace header -> FastAPI router -> user-scoped repository "
            "-> Postgres transaction -> typed schema output.",
        ),
        (
            "proj-hardest-bug-trace",
            "Hardest Bug Debugged in Your Project",
            "medium",
            "entry",
            "Describe the toughest bug you diagnosed in your project and how you verified the fix.",
            "Reproduce deterministically -> narrow hypothesis -> verify root cause",
            "Explain misleading initial symptoms vs underlying technical cause",
            "Add permanent regression test ensuring bug cannot quietly return",
            "Saying 'Restarted server / upgraded random library and it worked'",
            "Showing zero clear diagnostic steps separating client vs server",
            "Trace debugging a concurrent race condition or async DB error.",
            "Contrast symptom workaround vs true root-cause resolution.",
            "Systematic reproduction and isolation prove real debugging craft far beyond "
            "trial-and-error library edits.",
            (
                "Reproduced concurrent unique-slug collision via parallel seed test, added "
                "`asyncio.Lock` + savepoint `IntegrityError` handling, and verified cleanly under "
                "concurrent tests."
            ),
        ),
        (
            "proj-db-schema-choices",
            "Database Schema & Normalization Tradeoffs",
            "medium",
            "entry",
            (
                "Explain key tables, foreign keys, indexes, and JSON vs normalized choices in "
                "your project."
            ),
            "Normalize queried/mutable entities cleanly; use JSONB only for snapshots",
            "Index frequent `user_id` + filter + sort predicates deliberately",
            "Prevent orphan leaks via `ON DELETE CASCADE` cleanly",
            "Dumping an entire app inside one giant schemaless `data` JSON blob",
            "Forgetting foreign keys or tenant indexes cleanly until tables bloat",
            "When did you justify a `JSONType` field vs separate normalized child table?",
            "Show how Alembic handles safe zero-loss schema migrations cleanly.",
            "Balanced schema modeling keeps hot user queries indexed cleanly while reserving JSON "
            "strictly for flexible versioned snapshots or settings.",
            "Normalized `InterviewSession`, `InterviewTurn`, and `Evaluation` tables with "
            "cascading FKs & indexes, using JSON strictly for structured rubric snapshots.",
        ),
        (
            "proj-performance-bottleneck",
            "Measured Performance & Resource Optimization",
            "medium",
            "mid",
            "Share a real latency, memory, or query bottleneck you measured and improved.",
            "Baseline measurement (ms / queries / RAM) before touching code",
            "Specific root fix (N+1 join, caching, chunk streaming, worker cap)",
            "Honest post-fix measurement proving improvement cleanly",
            "Claiming 'optimized 10x faster' with zero numbers or profiling tools",
            "Micro-optimizing string formatting while doing 50 SQL queries per loop",
            "Explain how SQLAlchemy `selectinload` vs N+1 affected response time.",
            "Describe balancing RAM limits on constrained Windows/Docker hosts.",
            "Measure first, eliminate dominant I/O or memory bottleneck cleanly, and confirm "
            "real gains with repeatable benchmarks.",
            "Eliminated N+1 queries via batched joins and routed transient build/test caches off "
            "limited disk/RAM paths sequentially, stabilizing runs reliably.",
        ),
        (
            "proj-security-privacy-design",
            "Security & Privacy Controls Built Yourself",
            "medium",
            "entry",
            "What concrete security and privacy protections did you implement in your project?",
            "IDOR repository `user_id` checks + JWT expiry + Argon2id passwords",
            "Consent opt-in gates before external AI/audio storage + PII-safe logs",
            "Input limits, upload byte/magic checks, and negative security tests",
            "Saying 'Used HTTPS and framework defaults' cleanly as entire answer",
            "Skipping explicit negative tests proving unauthorized access returns 401/403/404",
            "Demonstrate one attack your own automated security test blocks.",
            "How verify zero secret leakage into client payloads or error traces?",
            "Security is verified by negative tests and repository invariants, not just trusting "
            "framework buzzwords.",
            "Enforced repository-level `user_id` scoping, explicit opt-in consent gates, delimited "
            "AI inputs, bounded uploads, and automated IDOR/401 tests.",
        ),
        (
            "proj-testing-ci-strategy",
            "Testing Strategy & Handling External APIs",
            "easy",
            "fresher",
            "How test AI/voice features reliably in CI without hitting paid live APIs or browsers?",
            "Strict gateway abstractions swapped cleanly for deterministic fakes in CI",
            "Separate unit, SQL/API integration, security, and live browser tests",
            "Run isolated verification scripts separately against live keys cleanly",
            "Calling real paid LLM endpoints inside every CI unit test run",
            "Mocking everything so deeply that real schema/SQL bugs slip past",
            "How verify Postgres JSON/pgvector parity alongside fast SQLite CI?",
            "Contrast testing WebSocket turn validation vs physical microphone hardware.",
            "Protocol gateways + test DB migrations verify domain logic deterministically every "
            "commit while targeted scripts validate real provider behavior safely.",
            "Tested engine, security, and WS flows with fake `AIGateway` in pytest/vitest, plus "
            "dedicated live Gemini verification script cleanly rolled back.",
        ),
        (
            "proj-known-limitations",
            "Honest Project Limitations & Next Iterations",
            "easy",
            "entry",
            "What are the honest current limitations of your project, and what is your v2 roadmap?",
            "Acknowledge real constraints candidly (sandbox limits, browser STT, scale)",
            "Explain sensible pragmatic workaround preserving core value now",
            "Outline concrete v2 path without rewriting working modules cleanly",
            "Pretending your student/solo project scales flawlessly to 10M users",
            "Dismissing clear hardware/browser incompatibilities silently",
            "How justify keeping a feature cleanly disabled or browser-native?",
            "Explain modular interface preserving zero-rewrite future upgrades.",
            "Engineering honesty separates pragmatic MVP boundaries from future scaling upgrades "
            "clearly without fake claims.",
            "Defer local Whisper weights on 16GB CPU-only host behind clean `SpeechToTextGateway` "
            "Protocol so GPU/cloud adapters plug in cleanly later.",
        ),
        (
            "proj-ai-grounding-guardrails",
            "Preventing AI Hallucinations in User Workflows",
            "medium",
            "mid",
            "How ensure your project's AI outputs never invent facts or hide behind fake accuracy?",
            "Single AI gateway enforcing strict Pydantic schema validation",
            "Ground prompts strictly in verified DB evidence + truth checks",
            "Deterministic fallback + clear 'AI-estimated practice' labels",
            "Displaying raw unparsed LLM markdown straight into metrics/claims",
            "Fabricating missing skills cleanly to boost ATS match artificially",
            "Walk through handling quota `429` or malformed JSON gracefully.",
            "Why display formula explanations beside readiness gauges cleanly?",
            "Strict schemas, code-side claim verification, and graceful deterministic fallbacks "
            "make AI systems trustworthy under failure cleanly.",
            "Route Gemini calls through `AIGateway`, fence untrusted resumes/answers, validate "
            "rubric JSON with Pydantic, and fall back deterministically on failure.",
        ),
        (
            "proj-schema-evolution-refactor",
            "Safe Refactoring & Zero-Loss Schema Upgrades",
            "medium",
            "mid",
            "How add new tables/columns safely to a live project without breaking existing phases?",
            "Additive Alembic migrations preserving backward data integrity cleanly",
            "Separate schema migration from multi-phase incremental commits",
            "Re-run full regression tests covering earlier working endpoints",
            "Deleting/recreating database volumes wiping dev/user records on updates",
            "Coupling new modules directly into core existing tables unnecessarily",
            "Verify reversible `downgrade()` cleanliness on migrations.",
            "How seed new reference catalogs idempotently cleanly on boot?",
            "Additive migrations, verified rollbacks, and idempotent locked seeders let large "
            "modular monoliths evolve phase-by-phase without regressions.",
            "Author reversible Alembic upgrades (`up -> down -> up`), guard startup seeders with "
            "locks + savepoints, and gate merges on full Phase 1–N regressions.",
        ),
        (
            "proj-user-feedback-ux",
            "Designing Accessible, Responsive Product UX",
            "easy",
            "fresher",
            (
                "How make a complex AI developer workspace fast, accessible, and clear on "
                "mobile + desktop?"
            ),
            "Keyboard shortcuts, ARIA labels, high-contrast dark/light tokens",
            "Honest loading/error states, reduced-motion respect, responsive stacks",
            "Zero dead/fake controls — every visible button connects cleanly",
            "Showing glossy fake 'Export PDF' or 'Live Exec' buttons doing nothing",
            "Testing solely at 1920px desktop ignoring 390px mobile overflow",
            "How design voice interview controls equally usable on keyboard/silent rooms?",
            "Avoid layout shift cleanly across async tab switches.",
            "Honest product craft ensures mobile usability, keyboard navigation, clear error "
            "recovery, and zero unimplemented UI placeholders.",
            "Pair full keyboard controls & text fallback cleanly with voice rooms, verify "
            "390x844 mobile & dark/light themes, and disable/explain deferred capabilities.",
        ),
    ],
)

_CAMPUS = _build(
    "campus_placement",
    "technical",
    _ROLES_CAMPUS,
    [
        (
            "camp-cs-fundamentals-triage",
            "Campus Core CS Rapid-Fire (OOP, DBMS, OS, Net)",
            "easy",
            "fresher",
            (
                "Connect what happens from clicking a link to rendering user profile (DNS -> "
                "TLS -> OS -> SQL)."
            ),
            "Browser DNS lookup -> TCP 3-way + TLS handshake -> HTTP request",
            "OS kernel routes socket -> epoll/thread wakes FastAPI async worker",
            "DB query traverses B+Tree index under MVCC snapshot isolation",
            "Giving disconnected definitions ignoring how layers work together",
            "Forgetting DNS/TLS before HTTP or DB connection pool handling",
            "Where can latency spike along this end-to-end chain cleanly?",
            "Trace process memory vs thread safety along the API step cleanly.",
            "Connecting networking, OS scheduling, and DBMS indexing into one coherent story "
            "separates real CS understanding from rote textbook memorization.",
            "Trace browser DNS cache -> TCP/TLS -> reverse proxy -> FastAPI worker -> pooled "
            "Postgres index scan -> JSON serialization -> React render.",
        ),
        (
            "camp-oop-vs-procedural",
            "OOP Pillar Application vs Buzzword Recital",
            "easy",
            "intern",
            (
                "Show real code design applying polymorphism & encapsulation rather than "
                "textbook definitions."
            ),
            "Encapsulation protects invalid state transitions cleanly inside methods",
            "Polymorphism swaps implementations cleanly behind shared interfaces",
            "Favor composition over deep fragile inheritance hierarchies",
            "Saying 'Dog extends Animal barks' when asked about real apps",
            "Making every attribute public with blind trivial getters/setters",
            "Apply polymorphism cleanly to Payment or SpeechToText gateways.",
            "When is plain functional module composition cleaner than classes?",
            "Real OOP models clear invariants and swappable contracts (like AI/STT gateways) "
            "rather than trivial textbook animal hierarchies.",
            (
                "Define a `SpeechToTextGateway` Protocol so browser metadata or future Whisper "
                "adaptersswap cleanly without altering `InterviewEngine` callers."
            ),
        ),
        (
            "camp-dsa-pattern-selection",
            "Choosing the Right DSA Pattern Under Pressure",
            "easy",
            "fresher",
            (
                "Given constraints N <= 10^5, 1s limit: what Big-O tiers pass and how pick "
                "patterns cleanly?"
            ),
            "N <= 10^5 requires O(N) or O(N log N); O(N^2) ~ 10^10 times out",
            "Sorted/monotonic target -> Two Pointers or Binary Search",
            "Lookup/frequency -> HashMap; next greater -> Monotonic Stack",
            "Starting to code brute force O(N^2) blindly without checking constraints",
            "Assuming Python `in list` inside a loop is O(1) instead of O(N)",
            "Map Sliding Window vs Prefix Sum vs DP triggers concisely.",
            "Compute Python ~10^7 ops/sec rule of thumb cleanly.",
            "Estimating complexity from input constraint bounds first avoids wasted brute-force "
            "implementations cleanly.",
            "Read N constraint first, pick O(N log N) or O(N) pattern by problem structure "
            "(hash, window, heap, graph BFS), and trace edge cases.",
        ),
        (
            "camp-sql-interview-classics",
            "Top Campus SQL Query Patterns",
            "easy",
            "fresher",
            "Write SQL logic cleanly to find the Nth highest distinct salary & handle ties.",
            "`DENSE_RANK() OVER (ORDER BY salary DESC)` handles ties cleanly",
            "Wrap window inside CTE filtering `WHERE rnk = N`",
            "Contrast `RANK`, `DENSE_RANK`, and `ROW_NUMBER` outputs cleanly",
            "Using `LIMIT 1 OFFSET N-1` failing silently when duplicate top salaries exist",
            "Calling `WHERE DENSE_RANK() = 2` directly without CTE/subquery",
            "Write top-2 earners per department cleanly using `PARTITION BY`.",
            "Explain `COALESCE` / empty-result edge case cleanly for N=2 on 1-row table.",
            "Window ranking inside a CTE handles ties cleanly and generalizes trivially from "
            "company-wide rank to per-department leaderboards.",
            "Use `WITH r AS (SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) dr FROM emp) "
            "SELECT DISTINCT salary FROM r WHERE dr = :n;`.",
        ),
        (
            "camp-db-normalization-acid",
            "1NF/2NF/3NF/BCNF & Practical Denormalization",
            "easy",
            "intern",
            "Explain 1NF through 3NF clearly with a real student-course enrollment example.",
            "1NF: atomic attributes, no repeating groups; 2NF: full PK dependency",
            "3NF: eliminate transitive non-key -> non-key dependencies",
            "Denormalize only selectively after indexing when read latency proves need",
            "Reciting '3NF eliminates transitive dependency' without example cleanly",
            "Splitting tiny lookup columns prematurely into 10 complex joins",
            "Contrast storing `user_city` derived from `zip_code` inside `orders`.",
            "Relate normalization directly to insert/update/delete anomalies.",
            "Normal forms eliminate duplicate update anomalies cleanly; selective denormalization "
            "applies strictly to immutable historical snapshots or proven read bottlenecks.",
            "Store `student(id, name)`, `course(id, title)`, and `enrollment(student_id, "
            "course_id, enrolled_at)` so course title updates once without anomalies.",
        ),
        (
            "camp-final-year-project-defense",
            "Defending Your Academic/Capstone Project",
            "easy",
            "fresher",
            (
                "How answer: 'Why didn't you just use an existing off-the-shelf tool instead of "
                "building this?'"
            ),
            "Clarify specific custom gap, privacy constraint, or learning focus cleanly",
            "Compare against existing tools fairly citing concrete differences",
            "Explain exact technical challenges you solved & validated yourself",
            "Claiming your semester project beats mature billion-dollar platforms everywhere",
            "Admitting you have never researched similar existing solutions",
            "Answer clearly: 'How did you validate accuracy without real enterprise users?'",
            "Explain division of work cleanly on 3-student group projects.",
            "Honest competitive awareness plus clear articulation of engineering constraints "
            "convinces interviewers quickly cleanly.",
            "Note existing tools lacked user-controlled truth guardrails/offline privacy, cite "
            "exact architecture choices you owned, and show measured test coverage.",
        ),
        (
            "camp-concurrency-basics",
            "Process vs Thread & Deadlock Conditions",
            "easy",
            "fresher",
            "Differentiate process vs thread cleanly and list Coffman's 4 deadlock conditions.",
            "Process owns isolated address space; threads share heap with own stacks",
            "Deadlock needs Mutual Exclusion, Hold&Wait, No Preemption, Circular Wait",
            "Break circular wait cleanly via global deterministic lock ordering",
            "Mixing up thread-local stacks vs shared process heap cleanly",
            "Assuming Python `threading` runs CPU math parallel across cores cleanly",
            "Give a concrete 2-account bank transfer deadlock & lock-order fix.",
            "Compare mutex vs semaphore vs read-write lock cleanly.",
            "Shared memory makes threads cheap to switch yet error-prone without ordered locks; "
            "consistent lock acquisition IDs prevent circular wait cleanly.",
            "Always acquire locks in canonical ascending resource ID order (`min(id), max(id)`) "
            "so circular waits become impossible structurally.",
        ),
        (
            "camp-http-rest-cookies",
            "HTTP Methods, Status Codes & Browser Flow",
            "easy",
            "intern",
            (
                "Pick status codes for bad validation, missing auth, forbidden access, and rate "
                "limits."
            ),
            "`400`/`422` validation, `401` unauthenticated, `403` unauthorized, `429` limits",
            "`GET` safe & idempotent; `PUT`/`DELETE` idempotent; `POST` non-idempotent",
            "`5xx` indicates server/upstream failure whereas `4xx` signals client fix",
            'Returning HTTP `200 OK` with `{ "error": "Failed" }` payloads',
            "Confusing `401 Unauthorized` (who are you?) with `403 Forbidden` (no permission)",
            "Contrast `PUT` full replace vs `PATCH` partial field update cleanly.",
            "Why hide cross-tenant existence sometimes with `404` instead of `403`?",
            "Accurate HTTP status semantics let frontend API clients, retries, CDNs, and security "
            "monitors behave predictably cleanly.",
            "Use `422` for Pydantic schema faults, `401` on bad/expired JWT, `403`/`404` on "
            "ownership violation, and `429` with `Retry-After` on rate limit.",
        ),
        (
            "camp-debugging-dry-run",
            "Code Tracing & Edge-Case Checklist on Paper/Editor",
            "easy",
            "fresher",
            "Walk through tracing an algorithm cleanly to catch off-by-one and empty-input bugs.",
            "Test boundary inputs deliberately: `[]`, `[x]`, duplicates, negatives",
            "Trace loop invariants and pointer termination (`<=` vs `<`) on paper",
            "Verify return types and integer overflow/null guards before saying done",
            "Declaring 'Done!' after only mentally checking the happy sample input",
            "Forgetting base cases cleanly in recursive tree/DP functions",
            "Trace binary search `(left + right) // 2` on 1-element mismatch case.",
            "Spot infinite loop condition when `mid` doesn't advance cleanly.",
            "Systematic edge-case tracing catches 90% of off-by-one interview bugs before the "
            "interviewer has to point them out cleanly.",
            "Walk `[5]` target 5 and target 2 by updating pointers row-by-row on a scratch trace "
            "table, verifying termination before finishing.",
        ),
        (
            "camp-fresher-aptitude-puzzle",
            "Structured Estimation & Analytical Framing",
            "medium",
            "fresher",
            (
                "Estimate daily audio storage needed for 10,000 voice interviews (20 min avg, "
                "64 kbps)."
            ),
            "Break assumptions cleanly: users -> duration -> bitrate -> retention",
            "Unit conversions clean: 64 kbps = 8 KB/s -> ~480 KB/min -> ~9.6 MB/session",
            "Scale honestly: 10,000 * ~10 MB ~ 100 GB/day ONLY if opt-in recording enabled",
            "Guessing random terabytes without showing units and intermediate math",
            "Forgetting compression (Opus/WebM vs uncompressed PCM WAV!) or opt-in rate",
            "Recalculate cleanly if only 15% opt in to audio storage with 30-day retention.",
            "Compare raw uncompressed WAV size vs 32–64 kbps WebM/Opus.",
            (
                "Clear unit arithmetic plus domain awareness (WebM Opus bitrate + opt-in "
                "recording rate)yields fast credible engineering estimates cleanly."
            ),
            "Compute `1200s * 8 KB/s = 9.6 MB` raw WebM per recorded mock; at 15% opt-in that is "
            "~14.4 GB/day (~432 GB over 30-day TTL).",
        ),
    ],
)

PART4_QUESTIONS: tuple[QuestionSeed, ...] = (
    _SYS_DESIGN + _HR + _BEHAVIORAL + _COMM + _PROJECT + _CAMPUS
)
