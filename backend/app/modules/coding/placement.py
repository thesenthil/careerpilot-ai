"""Campus Placement Tracks, Output/Pseudocode Practice & Target Role Presets."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.modules.coding.models import CodingActivityEvent, PracticeQuestion, PracticeTrack
from app.modules.coding.schemas import (
    PlacementEvaluateOut,
    PlacementEvaluateRequest,
    PlacementQuestionResultOut,
    PracticeQuestionOut,
    PracticeTrackDetailOut,
    PracticeTrackOut,
)

_NON_AFFILIATION_DISCLAIMER = (
    "Original educational practice content modeled after general engineering interview themes. "
    "CareerPilot AI has no affiliation with any employer and uses no official proprietary test items."  # noqa: E501
)


@dataclass(frozen=True)
class QuestionSeed:
    topic: str
    question_type: str
    difficulty: str
    prompt_md: str
    code_snippet: str
    options: tuple[str, str, str, str]
    correct_index: int
    explanation_md: str


@dataclass(frozen=True)
class TrackSeed:
    slug: str
    title: str
    track_type: str
    description: str
    questions: tuple[QuestionSeed, ...]


PLACEMENT_TRACK_SEEDS: tuple[TrackSeed, ...] = (
    TrackSeed(
        slug="tcs-nqt-prep",
        title="TCS NQT Style — Aptitude, Logic & Coding",
        track_type="campus_placement",
        description="Quantitative aptitude, algorithmic tracing, and core programming foundations.",
        questions=(
            QuestionSeed(
                topic="aptitude",
                question_type="mcq",
                difficulty="easy",
                prompt_md=(
                    'An algorithm takes 4 ms for n = 100. Assuming O(n^2) time, how long for n '
                    '= 300?'
                ),
                code_snippet="",
                options=("12 ms", "24 ms", "36 ms", "48 ms"),
                correct_index=2,
                explanation_md=(
                    'Quadratically scaling 3x input increases runtime by 3^2 = 9x (4 * 9 = 36 '
                    'ms).'
                ),
            ),
            QuestionSeed(
                topic="output_prediction",
                question_type="output_prediction",
                difficulty="easy",
                prompt_md="What does this C-style loop print?",
                code_snippet="int x = 1;\nfor (int i = 1; i <= 4; i++) x += i;\nprintf(\"%d\", x);",
                options=("10", "11", "15", "9"),
                correct_index=1,
                explanation_md="Starts at 1 and adds 1+2+3+4 = 10, yielding 11.",
            ),
            QuestionSeed(
                topic="strings",
                question_type="mcq",
                difficulty="medium",
                prompt_md="Minimum character insertions to turn 'abcda' into a palindrome?",
                code_snippet="",
                options=("1", "2", "3", "0"),
                correct_index=1,
                explanation_md="LPS('abcda') = 3 ('aba'/'aca'/'ada'); min insertions = 5 - 3 = 2.",
            ),
            QuestionSeed(
                topic="aptitude",
                question_type="mcq",
                difficulty="medium",
                prompt_md="How many unique permutations exist for the characters of 'LEVEL'?",
                code_snippet="",
                options=("120", "60", "30", "24"),
                correct_index=2,
                explanation_md="5! / (2! * 2!) = 120 / 4 = 30.",
            ),
        ),
    ),
    TrackSeed(
        slug="infosys-sp-style",
        title="Infosys SP / DSE Style — Problem Solving",
        track_type="campus_placement",
        description="Greedy optimization, prefix reasoning, and medium algorithmic puzzles.",
        questions=(
            QuestionSeed(
                topic="greedy",
                question_type="mcq",
                difficulty="medium",
                prompt_md="Which sorting key proves optimal for interval scheduling maximization?",
                code_snippet="",
                options=(
                    'Shortest duration',
                    'Earliest start time',
                    'Earliest finish time',
                    'Latest start',
                ),
                correct_index=2,
                explanation_md=(
                    'Picking the earliest finishing interval maximizes remaining timeline.'
                ),
            ),
            QuestionSeed(
                topic="arrays",
                question_type="output_prediction",
                difficulty="medium",
                prompt_md="What is the output of this Python snippet?",
                code_snippet=(
                    "nums = [2, 4, 6]\n"
                    "res = [x * i for i, x in enumerate(nums)]\n"
                    "print(sum(res))"
                ),
                options=("12", "16", "20", "24"),
                correct_index=1,
                explanation_md="0*2 + 1*4 + 2*6 = 0 + 4 + 12 = 16.",
            ),
            QuestionSeed(
                topic="dp",
                question_type="mcq",
                difficulty="medium",
                prompt_md="Count ways to climb 5 stairs taking 1 or 2 steps at a time:",
                code_snippet="",
                options=("5", "8", "13", "10"),
                correct_index=1,
                explanation_md="Fibonacci sequence: f(1)=1, f(2)=2, f(3)=3, f(4)=5, f(5)=8.",
            ),
            QuestionSeed(
                topic="graphs",
                question_type="mcq",
                difficulty="hard",
                prompt_md=(
                    'Time complexity of Dijkstra using a binary min-heap on V vertices, E '
                    'edges:'
                ),
                code_snippet="",
                options=("O(V^2 log E)", "O((V + E) log V)", "O(V * E)", "O(V log V)"),
                correct_index=1,
                explanation_md=(
                    'Each edge triggers at most one heap push/decrease-key costing O(log V).'
                ),
            ),
        ),
    ),
    TrackSeed(
        slug="wipro-nlth-style",
        title="Wipro NLTH Style — Core Programming & Debugging",
        track_type="campus_placement",
        description="Control flow, recursion base cases, pointers, and modular arithmetic.",
        questions=(
            QuestionSeed(
                topic="bit_manipulation",
                question_type="output_prediction",
                difficulty="easy",
                prompt_md="What is printed by the bitwise expression?",
                code_snippet="int a = 12, b = 10;\nprintf(\"%d\", (a & b) + (a ^ b));",
                options=("14", "22", "16", "20"),
                correct_index=0,
                explanation_md="12 & 10 = 8; 12 ^ 10 = 6; 8 + 6 = 14 (equals a | b).",
            ),
            QuestionSeed(
                topic="recursion",
                question_type="output_prediction",
                difficulty="easy",
                prompt_md="Trace `f(4)` cleanly:",
                code_snippet=(
                    "def f(n):\n"
                    "    if n <= 1: return 1\n"
                    "    return n * f(n - 2)\n"
                    "print(f(4))"
                ),
                options=("24", "8", "12", "6"),
                correct_index=1,
                explanation_md="f(4) = 4 * f(2) = 4 * (2 * f(0)) = 4 * 2 * 1 = 8.",
            ),
            QuestionSeed(
                topic="complexity",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Average lookup complexity of a well-distributed open hash table:",
                code_snippet="",
                options=("O(log n)", "O(1)", "O(n)", "O(n log n)"),
                correct_index=1,
                explanation_md="Direct bucket hashing achieves O(1) expected lookup time.",
            ),
            QuestionSeed(
                topic="sorting",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'Which comparison sort is stable in standard implementations AND guarantees '
                    'O(n log n) worst case?'
                ),
                code_snippet="",
                options=("Quick Sort", "Heap Sort", "Merge Sort", "Selection Sort"),
                correct_index=2,
                explanation_md="Merge Sort is stable and strictly O(n log n) in worst case.",
            ),
        ),
    ),
    TrackSeed(
        slug="accenture-prep",
        title="Accenture Cognitive & Pseudocode Assessment",
        track_type="campus_placement",
        description="Pseudocode execution traces, boolean gates, and array manipulation logic.",
        questions=(
            QuestionSeed(
                topic="pseudocode",
                question_type="pseudocode",
                difficulty="easy",
                prompt_md="What value does `acc` hold at the end?",
                code_snippet=(
                    "Set a=4, b=7, acc=0\n"
                    "For i from 1 to 3:\n"
                    "  If (a + i) mod 2 == 0: acc = acc + b\n"
                    "  Else: acc = acc + 2\n"
                    "End For"
                ),
                options=("11", "16", "9", "21"),
                correct_index=0,
                explanation_md="i=1 (5 odd->+2=2), i=2 (6 even->+7=9), i=3 (7 odd->+2=11).",
            ),
            QuestionSeed(
                topic="pseudocode",
                question_type="pseudocode",
                difficulty="medium",
                prompt_md="Trace the XOR swap outcome:",
                code_snippet="x = 9, y = 5\nx = x ^ y\ny = x ^ y\nx = x ^ y\nPrint x, y",
                options=("9 5", "5 9", "4 5", "5 4"),
                correct_index=1,
                explanation_md="Three XOR instructions cleanly swap x and y in-place -> 5 9.",
            ),
            QuestionSeed(
                topic="stacks",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Evaluate postfix expression: `5 3 2 * + 4 -`",
                code_snippet="",
                options=("7", "12", "11", "9"),
                correct_index=0,
                explanation_md="3*2=6, 5+6=11, 11-4=7.",
            ),
            QuestionSeed(
                topic="trees",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Maximum nodes possible in a binary tree of height h (root at level 1):",
                code_snippet="",
                options=("2^h", "2^h - 1", "2^(h-1)", "h^2"),
                correct_index=1,
                explanation_md="Full binary tree sum 1 + 2 + ... + 2^(h-1) = 2^h - 1.",
            ),
        ),
    ),
    TrackSeed(
        slug="cognizant-genc-style",
        title="Cognizant GenC Style — SQL & Programming Basics",
        track_type="campus_placement",
        description="SQL joins, OOP semantics, and structured exception reasoning.",
        questions=(
            QuestionSeed(
                topic="sql",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Which SQL clause filters aggregated groups AFTER `GROUP BY`?",
                code_snippet="",
                options=("WHERE", "HAVING", "FILTER BY", "ORDER BY"),
                correct_index=1,
                explanation_md=(
                    'WHERE filters rows pre-grouping; HAVING filters aggregate groups post- '
                    'grouping.'
                ),
            ),
            QuestionSeed(
                topic="oop",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Method overriding in Java/C++ achieves which form of polymorphism?",
                code_snippet="",
                options=(
                    'Compile-time',
                    'Runtime dynamic dispatch',
                    'Static binding',
                    'Macro expansion',
                ),
                correct_index=1,
                explanation_md=(
                    'Virtual method tables resolve overridden implementations at runtime.'
                ),
            ),
            QuestionSeed(
                topic="sql",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'Difference between `RANK()` and `DENSE_RANK()` on ties `[100, 100, 90]`:'
                ),
                code_snippet="",
                options=(
                    "RANK gives 1,1,3; DENSE_RANK gives 1,1,2",
                    "RANK gives 1,2,3; DENSE_RANK gives 1,1,3",
                    "Both return 1,1,2",
                    "RANK fails without PARTITION BY",
                ),
                correct_index=0,
                explanation_md=(
                    'RANK leaves gaps after ties whereas DENSE_RANK assigns consecutive '
                    'integers.'
                ),
            ),
            QuestionSeed(
                topic="dbms",
                question_type="mcq",
                difficulty="medium",
                prompt_md="Which ACID property guarantees committed updates survive power loss?",
                code_snippet="",
                options=("Atomicity", "Consistency", "Isolation", "Durability"),
                correct_index=3,
                explanation_md=(
                    'Durability ensures committed write-ahead log records persist across '
                    'crashes.'
                ),
            ),
        ),
    ),
    TrackSeed(
        slug="capgemini-prep",
        title="Capgemini Pseudocode & Logic Track",
        track_type="campus_placement",
        description="Bitwise operators, nested trace evaluation, and loop invariants.",
        questions=(
            QuestionSeed(
                topic="pseudocode",
                question_type="pseudocode",
                difficulty="medium",
                prompt_md="What value is output by this pseudocode?",
                code_snippet=(
                    "Integer p=2, q=5, r=9\n"
                    "if ((p ^ q) < r) then\n"
                    "  p = (p + q) & r\n"
                    "end if\n"
                    "Print p + q"
                ),
                options=("7", "6", "12", "5"),
                correct_index=1,
                explanation_md="2^5=7 < 9 is true -> p=(7 & 9)=1 -> p+q = 1+5 = 6.",
            ),
            QuestionSeed(
                topic="recursion",
                question_type="output_prediction",
                difficulty="medium",
                prompt_md="How many times is `'hi'` printed by `g(3)`?",
                code_snippet=(
                    "void g(int n) {\n"
                    "  if (n <= 0) return;\n"
                    "  printf(\"hi\");\n"
                    "  g(n - 1);\n"
                    "  g(n - 1);\n"
                    "}"
                ),
                options=("3", "6", "7", "8"),
                correct_index=2,
                explanation_md=(
                    'Binary recursion tree with n=3 levels has 2^3 - 1 = 7 calls printing.'
                ),
            ),
            QuestionSeed(
                topic="linked_lists",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Space complexity of Floyd's Tortoise & Hare cycle detection algorithm:",
                code_snippet="",
                options=("O(n)", "O(log n)", "O(1)", "O(n^2)"),
                correct_index=2,
                explanation_md="Uses two constant pointer references regardless of list length.",
            ),
        ),
    ),
    TrackSeed(
        slug="product-sde1",
        title="Product Company SDE-1 — DSA, Systems & Complexity",
        track_type="role_track",
        description=(
            'Amortized analysis, monotonic stacks, sliding window invariants & graph '
            'traversal.'
        ),
        questions=(
            QuestionSeed(
                topic="stacks",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'Amortized time per element pushed onto a monotonic stack in Next Greater '
                    'Element:'
                ),
                code_snippet="",
                options=("O(n)", "O(log n)", "O(1)", "O(n log n)"),
                correct_index=2,
                explanation_md=(
                    'Each element is pushed once and popped at most once -> O(1) amortized.'
                ),
            ),
            QuestionSeed(
                topic="heaps",
                question_type="mcq",
                difficulty="medium",
                prompt_md="Best structure for streaming Median Maintenance in O(log n) per insert:",
                code_snippet="",
                options=(
                    'Single sorted array',
                    'Two heaps (max-heap + min-heap)',
                    'Hash map',
                    'Trie',
                ),
                correct_index=1,
                explanation_md=(
                    'Balancing lower half max-heap & upper half min-heap gives O(1) median '
                    'peek.'
                ),
            ),
            QuestionSeed(
                topic="tries",
                question_type="mcq",
                difficulty="medium",
                prompt_md="Memory factor making Compressed Radix Trees outperform naive Tries:",
                code_snippet="",
                options=(
                    'Avoids hashing keys',
                    'Merges single-child prefix chains',
                    'Supports range DP',
                    'Drops pointers',
                ),
                correct_index=1,
                explanation_md=(
                    'Path compression collapses linear single-branch chains into single edges.'
                ),
            ),
            QuestionSeed(
                topic="graphs",
                question_type="mcq",
                difficulty="hard",
                prompt_md="When does Kahn's topological sort algorithm detect a directed cycle?",
                code_snippet="",
                options=(
                    'When DFS depth > V',
                    'Processed vertex count < V',
                    'Negative edge found',
                    'Queue exceeds E',
                ),
                correct_index=1,
                explanation_md=(
                    'Cyclic nodes never reach indegree 0, leaving fewer than V processed '
                    'vertices.'
                ),
            ),
        ),
    ),
    TrackSeed(
        slug="dsa-fundamentals",
        title="Core DSA 21-Topic Assessment Readiness",
        track_type="foundation",
        description="Checks conceptual mastery across sorting, trees, DP, and bit tricks.",
        questions=(
            QuestionSeed(
                topic="bst",
                question_type="mcq",
                difficulty="easy",
                prompt_md=(
                    'Which traversal of a Binary Search Tree emits keys in sorted non- '
                    'decreasing order?'
                ),
                code_snippet="",
                options=("Preorder", "Inorder", "Postorder", "Level-order"),
                correct_index=1,
                explanation_md=(
                    'Left subtree <= Root <= Right subtree defines Inorder sorted output.'
                ),
            ),
            QuestionSeed(
                topic="bit_manipulation",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Expression `n > 0 and (n & (n - 1)) == 0` tests whether `n` is:",
                code_snippet="",
                options=("Prime", "Even", "Power of two", "Perfect square"),
                correct_index=2,
                explanation_md=(
                    'n & (n - 1) clears the lowest set bit; zero result implies single 1 bit.'
                ),
            ),
            QuestionSeed(
                topic="dp",
                question_type="mcq",
                difficulty="medium",
                prompt_md="Two properties a problem MUST exhibit to be solved cleanly by DP:",
                code_snippet="",
                options=(
                    "Greedy choice & sorting",
                    "Optimal substructure & overlapping subproblems",
                    "Bipartiteness & DAG",
                    "Balanced partitioning",
                ),
                correct_index=1,
                explanation_md=(
                    'Overlapping subproblems motivate memoization/tabulation over divide-and- '
                    'conquer.'
                ),
            ),
        ),
    ),
    TrackSeed(
        slug="sql-database-track",
        title="SQL, Indexing & Query Planning Track",
        track_type="foundation",
        description="B-Tree indexes, normalization, isolation levels, and execution order.",
        questions=(
            QuestionSeed(
                topic="sql",
                question_type="mcq",
                difficulty="medium",
                prompt_md="Logical SQL query clause execution order starts at:",
                code_snippet="",
                options=(
                    'SELECT -> FROM',
                    'FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY',
                    'WHERE -> SELECT -> FROM',
                    'GROUP BY -> FROM',
                ),
                correct_index=1,
                explanation_md=(
                    'SQL engines conceptually join tables and filter rows before grouping and '
                    'projecting.'
                ),
            ),
            QuestionSeed(
                topic="dbms",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'Given composite B-Tree index `(department_id, salary)`, which predicate '
                    'uses index prefix?'
                ),
                code_snippet="",
                options=(
                    'WHERE salary > 50000',
                    'WHERE department_id = 3',
                    "WHERE LOWER(name) = 'a'",
                    'WHERE salary BETWEEN 10 AND 20',
                ),
                correct_index=1,
                explanation_md=(
                    'B-Tree composite indexes satisfy queries anchored on leftmost leading '
                    'columns.'
                ),
            ),
            QuestionSeed(
                topic="dbms",
                question_type="mcq",
                difficulty="hard",
                prompt_md=(
                    'Which SQL anomaly is prevented by `REPEATABLE READ` (MVCC snapshot) in '
                    'PostgreSQL?'
                ),
                code_snippet="",
                options=(
                    'Dirty reads only',
                    'Non-repeatable reads & phantom reads',
                    'Zero deadlocks',
                    'Schema locks',
                ),
                correct_index=1,
                explanation_md=(
                    "PostgreSQL's snapshot isolation prevents non-repeatable and phantom reads."
                ),
            ),
        ),
    ),
    TrackSeed(
        slug="cs-fundamentals",
        title="OS, DBMS & Computer Networks Core",
        track_type="foundation",
        description="Processes vs threads, virtual memory, TCP handshake, and HTTP semantics.",
        questions=(
            QuestionSeed(
                topic="os",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Threads inside the same process share which resource directly?",
                code_snippet="",
                options=("Call stack", "CPU registers", "Virtual heap address space", "Thread ID"),
                correct_index=2,
                explanation_md=(
                    'Each thread keeps its own stack & registers while sharing heap & code '
                    'segments.'
                ),
            ),
            QuestionSeed(
                topic="networks",
                question_type="mcq",
                difficulty="easy",
                prompt_md="Correct sequence of the 3-way TCP connection handshake:",
                code_snippet="",
                options=(
                    'SYN -> ACK -> SYN-ACK',
                    'SYN -> SYN-ACK -> ACK',
                    'ACK -> SYN -> FIN',
                    'HELLO -> SYN -> ACK',
                ),
                correct_index=1,
                explanation_md=(
                    'Client sends SYN, server replies SYN-ACK, client completes with ACK.'
                ),
            ),
            QuestionSeed(
                topic="networks",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'Which HTTP status code properly indicates unauthorized/missing credentials '
                    'vs forbidden permissions?'
                ),
                code_snippet="",
                options=(
                    '401 for unauthenticated; 403 for lack of permission',
                    '403 for missing token; 404 for RBAC',
                    '400 vs 422',
                    '502 vs 503',
                ),
                correct_index=0,
                explanation_md=(
                    'RFC 9110 defines 401 Unauthorized (auth missing/invalid) and 403 Forbidden '
                    '(authenticated but disallowed).'
                ),
            ),
        ),
    ),
    TrackSeed(
        slug="output-prediction",
        title="Code Output Prediction Drill",
        track_type="skill_drill",
        description=(
            'Sharpen dry-run tracing across Python aliasing, scoping, and short- '
            'circuiting.'
        ),
        questions=(
            QuestionSeed(
                topic="output_prediction",
                question_type="output_prediction",
                difficulty="easy",
                prompt_md="What does this Python snippet output?",
                code_snippet="a = [1, 2, 3]\nb = a\nb.append(4)\nprint(len(a), a is b)",
                options=("3 False", "4 True", "4 False", "3 True"),
                correct_index=1,
                explanation_md=(
                    'Assigning `b = a` binds both names to the identical mutable list object.'
                ),
            ),
            QuestionSeed(
                topic="output_prediction",
                question_type="output_prediction",
                difficulty="medium",
                prompt_md="What value prints from mutable default list caching?",
                code_snippet=(
                    "def add(x, buf=[]):\n"
                    "    buf.append(x)\n"
                    "    return len(buf)\n"
                    "print(add(10), add(20))"
                ),
                options=("1 1", "1 2", "2 2", "TypeError"),
                correct_index=1,
                explanation_md=(
                    'Default list arg is evaluated once at `def` time -> lengths 1 then 2.'
                ),
            ),
            QuestionSeed(
                topic="output_prediction",
                question_type="output_prediction",
                difficulty="medium",
                prompt_md="What prints under slice shallow copying?",
                code_snippet=(
                    "arr = [10, 20, 30, 40]\n"
                    "sub = arr[1:3]\n"
                    "sub[0] = 99\n"
                    "print(arr[1], sub[0])"
                ),
                options=("99 99", "20 99", "20 20", "99 20"),
                correct_index=1,
                explanation_md=(
                    'Slicing creates a new shallow list `sub`; modifying `sub[0]` leaves '
                    '`arr[1]` unchanged.'
                ),
            ),
        ),
    ),
    TrackSeed(
        slug="pseudo-debugging",
        title="Pseudocode & Edge-Case Bug Spotting",
        track_type="skill_drill",
        description="Spot off-by-one bugs, integer overflows, and broken binary search invariants.",
        questions=(
            QuestionSeed(
                topic="binary_search",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'Why can `mid = (low + high) / 2` fail in 32-bit C++/Java for huge array '
                    'indices?'
                ),
                code_snippet="int mid = (low + high) / 2;",
                options=(
                    "Division truncation drops odd elements",
                    "low + high can exceed INT_MAX (2^31 - 1) causing overflow",
                    "Negative indices always crash",
                    "Loop skips mid == 0",
                ),
                correct_index=1,
                explanation_md=(
                    'Use `low + (high - low) / 2` to prevent signed 32-bit addition overflow.'
                ),
            ),
            QuestionSeed(
                topic="two_pointers",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'In fast/slow pointer cycle detection, what bug occurs if checking '
                    '`fast.next != null` BEFORE `fast != null`?'
                ),
                code_snippet="while (fast.next != null && fast != null)",
                options=(
                    "Always infinite loops",
                    "Dereferencing `fast.next` throws NullPointerException on even-length non-cyclic lists",  # noqa: E501
                    "Misses 1-node lists",
                    "Skips cycle entry",
                ),
                correct_index=1,
                explanation_md=(
                    'When `fast = fast.next.next` lands on `null`, reading `fast.next` first '
                    'crashes.'
                ),
            ),
            QuestionSeed(
                topic="dp",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'In 0/1 Knapsack compressed to 1D `dp[w]`, why MUST capacity `w` iterate '
                    'backwards?'
                ),
                code_snippet="",
                options=(
                    "Faster CPU cache prefetch",
                    "Prevents reusing the same item multiple times in one iteration (unbounded vs 0/1)",  # noqa: E501
                    "Maintains lexicographic items",
                    "Handles negative weights",
                ),
                correct_index=1,
                explanation_md=(
                    'Forward order uses updated `dp[w - weight]` from the current item, making '
                    'it unbounded.'
                ),
            ),
        ),
    ),
    TrackSeed(
        slug="role-presets",
        title="Role-Tailored Prep Blueprint (SWE / Backend / Data / Full-Stack)",
        track_type="role_preset",
        description=(
            "Cross-track readiness questions mapping Backend SWE, Full-Stack, and Data/ML roles "
            "across DSA, SQL, concurrency, and API security."
        ),
        questions=(
            QuestionSeed(
                topic="backend_swe",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'Primary defense against IDOR (Insecure Direct Object Reference) in REST '
                    'endpoints:'
                ),
                code_snippet="",
                options=(
                    "Use UUIDs instead of integers",
                    "Scope every DB query explicitly with `owner_user_id == authenticated_user.id`",
                    "Base64 encode URL IDs",
                    "Check Referer header",
                ),
                correct_index=1,
                explanation_md=(
                    'Authorization must be enforced server-side per resource owner in every '
                    'query.'
                ),
            ),
            QuestionSeed(
                topic="data_ml",
                question_type="mcq",
                difficulty="medium",
                prompt_md=(
                    'Best way to prevent data leakage when normalizing features before ML '
                    'evaluation:'
                ),
                code_snippet="",
                options=(
                    "Normalize entire dataset before splitting",
                    "Fit scaler exclusively on training split and transform validation/test splits",
                    "Drop outliers globally",
                    "Shuffle labels",
                ),
                correct_index=1,
                explanation_md=(
                    'Computing mean/std across the test fold leaks target distribution '
                    'statistics.'
                ),
            ),
            QuestionSeed(
                topic="fullstack",
                question_type="mcq",
                difficulty="easy",
                prompt_md=(
                    'Why must AI/execution rate limiters run backend-side rather than solely in '
                    'React UI?'
                ),
                code_snippet="",
                options=(
                    "React state cannot store numbers",
                    "Clients can bypass UI disabled buttons via direct HTTP requests",
                    "CSS breaks rate counters",
                    "Vite bundles block timers",
                ),
                correct_index=1,
                explanation_md=(
                    'Security and quota enforcement live server-side (e.g. Redis token '
                    'buckets).'
                ),
            ),
        ),
    ),
)


async def ensure_placement_tracks_seeded(session: AsyncSession) -> None:
    """Idempotently populate all 13 campus placement, drill & role preset tracks."""
    existing = set((await session.scalars(select(PracticeTrack.slug))).all())
    added = 0
    for seed in PLACEMENT_TRACK_SEEDS:
        if seed.slug in existing:
            continue
        track = PracticeTrack(
            slug=seed.slug,
            title=seed.title,
            track_type=seed.track_type,
            description=seed.description,
            disclaimer=_NON_AFFILIATION_DISCLAIMER,
            question_count=len(seed.questions),
        )
        for q in seed.questions:
            track.questions.append(
                PracticeQuestion(
                    topic=q.topic,
                    question_type=q.question_type,
                    difficulty=q.difficulty,
                    prompt_md=q.prompt_md,
                    code_snippet=q.code_snippet,
                    options_json=list(q.options),
                    correct_index=q.correct_index,
                    explanation_md=q.explanation_md,
                )
            )
        session.add(track)
        added += 1
    if added > 0:
        await session.flush()


class PlacementService:
    """Manages campus placement tracks, role presets, and MCQ/pseudocode evaluation."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tracks(self) -> list[PracticeTrackOut]:
        await ensure_placement_tracks_seeded(self._session)
        rows = list(
            (await self._session.scalars(select(PracticeTrack).order_by(PracticeTrack.title.asc()))).all()  # noqa: E501
        )
        return [
            PracticeTrackOut(
                id=t.id,
                slug=t.slug,
                title=t.title,
                track_type=t.track_type,
                description=t.description,
                disclaimer=t.disclaimer,
                question_count=t.question_count,
            )
            for t in rows
        ]

    async def get_track_detail(self, *, track_slug: str) -> PracticeTrackDetailOut:
        await ensure_placement_tracks_seeded(self._session)
        track = await self._session.scalar(
            select(PracticeTrack)
            .where(PracticeTrack.slug == track_slug.strip().lower())
            .options(selectinload(PracticeTrack.questions))
        )
        if track is None:
            raise NotFoundError("Practice track not found.")
        return PracticeTrackDetailOut(
            id=track.id,
            slug=track.slug,
            title=track.title,
            track_type=track.track_type,
            description=track.description,
            disclaimer=track.disclaimer,
            question_count=len(track.questions),
            questions=[
                PracticeQuestionOut(
                    id=q.id,
                    topic=q.topic,
                    question_type=q.question_type,
                    difficulty=q.difficulty,
                    prompt_md=q.prompt_md,
                    code_snippet=q.code_snippet,
                    options=list(q.options_json or []),
                )
                for q in track.questions
            ],
        )

    async def evaluate_track(
        self,
        *,
        user_id: uuid.UUID,
        track_slug: str,
        payload: PlacementEvaluateRequest,
    ) -> PlacementEvaluateOut:
        await ensure_placement_tracks_seeded(self._session)
        track = await self._session.scalar(
            select(PracticeTrack)
            .where(PracticeTrack.slug == track_slug.strip().lower())
            .options(selectinload(PracticeTrack.questions))
        )
        if track is None:
            raise NotFoundError("Practice track not found.")

        q_map = {q.id: q for q in track.questions}
        results: list[PlacementQuestionResultOut] = []
        correct_count = 0
        for item in payload.answers:
            q = q_map.get(item.question_id)
            if q is None:
                raise NotFoundError("Question does not belong to this practice track.")
            is_correct = item.selected_index == q.correct_index
            if is_correct:
                correct_count += 1
            results.append(
                PlacementQuestionResultOut(
                    question_id=q.id,
                    correct=is_correct,
                    selected_index=item.selected_index,
                    correct_index=q.correct_index,
                    explanation_md=q.explanation_md,
                )
            )
        total = len(results)
        score = round((correct_count / total) * 100.0, 1) if total > 0 else 0.0
        self._session.add(
            CodingActivityEvent(
                user_id=user_id,
                event_type="placement_quiz_evaluated",
                topic_slug=track.slug[:60],
                language="mcq",
                metadata_json={"score_pct": score, "correct": correct_count, "total": total},
            )
        )
        await self._session.flush()
        return PlacementEvaluateOut(
            track_slug=track.slug,
            total_answered=total,
            correct_count=correct_count,
            score_pct=score,
            results=results,
        )
