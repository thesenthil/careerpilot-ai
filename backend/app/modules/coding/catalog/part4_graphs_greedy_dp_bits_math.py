"""Original problems — Part 4: Graphs, Greedy, DP, Bit Manipulation & Math (15)."""

from __future__ import annotations

from app.modules.coding.catalog.types import ProblemSeedSpec, TestCaseSeed

_TC = TestCaseSeed

PART4_PROBLEMS: tuple[ProblemSeedSpec, ...] = (
    # --- 17. GRAPHS ---
    ProblemSeedSpec(
        slug="grid-cluster-island-count",
        title="Isolated Service Grid Clusters",
        difficulty="easy",
        primary_topic_slug="graphs",
        topic_tags=("graphs", "queues"),
        statement_md=(
            "Given an `R x C` binary grid (`1` = active node, `0` = offline), count how many "
            "4-directionally connected clusters of `1`s exist."
        ),
        input_format_md="Line 1: `R C`. Next `R` lines: strings of `0` and `1` of length `C`.",
        output_format_md="Single integer cluster count.",
        constraints_md="`1 <= R, C <= 300`.",
        expected_time_complexity="O(R * C)",
        expected_space_complexity="O(R * C)",
        hints=(
            "Scan every cell (r, c); whenever grid[r][c] == '1', start BFS/DFS.",
            "Mark visited cells as '0' immediately upon pushing to queue to "
            "avoid duplicate enqueues.",
            "Only explore 4 orthogonal neighbors (up, down, left, right).",
            "Increment island count once per BFS/DFS launch.",
            "Return total count after grid scan finishes.",
        ),
        editorial_md=(
            "Iterative BFS/DFS flood-fill marks each 4-connected component in linear grid time."
        ),
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "toks = sys.stdin.read().split()\n"
            "r, c = int(toks[0]), int(toks[1])\n"
            "g = [list(toks[2 + i]) for i in range(r)]\n"
            "ans = 0\n"
            "for i in range(r):\n"
            "    for j in range(c):\n"
            "        if g[i][j] == '1':\n"
            "            ans += 1\n"
            "            g[i][j] = '0'\n"
            "            q = deque([(i, j)])\n"
            "            while q:\n"
            "                x, y = q.popleft()\n"
            "                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):\n"
            "                    nx, ny = x + dx, y + dy\n"
            "                    if 0 <= nx < r and 0 <= ny < c and g[nx][ny] == '1':\n"
            "                        g[nx][ny] = '0'\n"
            "                        q.append((nx, ny))\n"
            "print(ans)\n"
        ),
        test_cases=(
            _TC(
                "4 5\n11000\n11000\n00100\n00011",
                "3",
                False,
                False,
                "Three distinct 4-connected clusters.",
            ),
            _TC("2 2\n00\n00", "0", False, True, "All zeros has 0 clusters."),
            _TC("1 1\n1", "1", True, True),
            _TC("3 3\n101\n010\n101", "5", True, True),
            _TC("2 3\n111\n101", "1", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="dag-task-prereq-order",
        title="Build Dependency Topological Check",
        difficulty="medium",
        primary_topic_slug="graphs",
        topic_tags=("graphs", "queues"),
        statement_md=(
            "Given `N` modules numbered `0..N-1` and `M` prerequisite edges `u v` (`u` must finish "
            "before `v`), check if a valid build order exists. Output `POSSIBLE` or `CYCLE`."
        ),
        input_format_md="Line 1: `N M`. Next `M` lines: `u v`.",
        output_format_md="`POSSIBLE` or `CYCLE`.",
        constraints_md="`1 <= N <= 10^5`, `0 <= M <= 2*10^5`.",
        expected_time_complexity="O(N + M)",
        expected_space_complexity="O(N + M)",
        hints=(
            "Build directed adjacency list and indegree array of size N.",
            "Enqueue all vertices with indegree == 0 using Kahn's algorithm.",
            "Pop vertex u, count processed++, decrement indegree of each neighbor v.",
            "Push v when indegree[v] hits 0.",
            "If processed == N -> POSSIBLE, else CYCLE.",
        ),
        editorial_md="Kahn's BFS indegree reduction verifies DAG feasibility in linear time.",
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, m = toks[0], toks[1]\n"
            "adj = [[] for _ in range(n)]\n"
            "indeg = [0] * n\n"
            "for i in range(m):\n"
            "    u, v = toks[2 + 2 * i], toks[3 + 2 * i]\n"
            "    adj[u].append(v)\n"
            "    indeg[v] += 1\n"
            "q = deque([i for i in range(n) if indeg[i] == 0])\n"
            "done = 0\n"
            "while q:\n"
            "    u = q.popleft()\n"
            "    done += 1\n"
            "    for v in adj[u]:\n"
            "        indeg[v] -= 1\n"
            "        if indeg[v] == 0:\n"
            "            q.append(v)\n"
            "print('POSSIBLE' if done == n else 'CYCLE')\n"
        ),
        test_cases=(
            _TC("4 3\n0 1\n1 2\n2 3", "POSSIBLE", False, False, "Valid chain 0 -> 1 -> 2 -> 3."),
            _TC("2 2\n0 1\n1 0", "CYCLE", False, True, "Mutual dependency creates cycle."),
            _TC("3 0", "POSSIBLE", True, True),
            _TC("1 1\n0 0", "CYCLE", True, True),
            _TC("5 5\n0 1\n1 2\n2 3\n3 1\n0 4", "CYCLE", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="dijkstra-shortest-hops",
        title="Weighted Cluster Routing Latency",
        difficulty="hard",
        primary_topic_slug="graphs",
        topic_tags=("graphs", "heaps", "greedy"),
        statement_md=(
            "Given a directed weighted network with `N` vertices (`1..N`), `M` "
            "edges `(u, v, w)` with "
            "`w >= 0`, and source node `S`, compute shortest distance from `S` "
            "to every vertex `1..N` "
            "(output `-1` if unreachable)."
        ),
        input_format_md="Line 1: `N M S`. Next `M` lines: `u v w`.",
        output_format_md="`N` space-separated distances for vertices `1..N`.",
        constraints_md="`1 <= N <= 5*10^4`, `0 <= w <= 10^4`.",
        expected_time_complexity="O((N + M) log N)",
        expected_space_complexity="O(N + M)",
        hints=(
            "All edge weights are non-negative, making Dijkstra's algorithm optimal.",
            "Initialize dist = [INF] * (N + 1) and dist[S] = 0.",
            "Use min-heap storing (d, u); skip stale pops when d > dist[u].",
            "Relax outgoing edges (v, w): if d + w < dist[v], update & push.",
            "Print -1 for any remaining INF entries.",
        ),
        editorial_md=(
            "Binary-heap Dijkstra with stale-entry skip finds single-source shortest paths cleanly."
        ),
        python_solution=(
            "import sys\n"
            "import heapq\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, m, s = toks[0], toks[1], toks[2]\n"
            "adj = [[] for _ in range(n + 1)]\n"
            "for i in range(m):\n"
            "    u, v, w = toks[3 + 3 * i], toks[4 + 3 * i], toks[5 + 3 * i]\n"
            "    adj[u].append((v, w))\n"
            "INF = 10**18\n"
            "dist = [INF] * (n + 1)\n"
            "dist[s] = 0\n"
            "pq = [(0, s)]\n"
            "while pq:\n"
            "    d, u = heapq.heappop(pq)\n"
            "    if d > dist[u]:\n"
            "        continue\n"
            "    for v, w in adj[u]:\n"
            "        if d + w < dist[v]:\n"
            "            dist[v] = d + w\n"
            "            heapq.heappush(pq, (dist[v], v))\n"
            "print(' '.join(str(-1 if dist[i] == INF else dist[i]) for i in range(1, n + 1)))\n"
        ),
        test_cases=(
            _TC(
                "4 4 1\n1 2 4\n1 3 1\n3 2 2\n2 4 1",
                "0 3 1 4",
                False,
                False,
                "1->3->2->4 achieves distances 0,3,1,4.",
            ),
            _TC("3 1 1\n1 2 5", "0 5 -1", False, True, "Vertex 3 is unreachable."),
            _TC("1 0 1", "0", True, True),
            _TC("3 3 2\n2 1 0\n1 3 0\n2 3 7", "0 0 0", True, True),
            _TC("4 5 1\n1 2 10\n1 3 3\n3 2 1\n2 4 2\n3 4 9", "0 4 3 6", True, False),
        ),
    ),
    # --- 18. GREEDY ---
    ProblemSeedSpec(
        slug="non-overlapping-slot-max",
        title="Max Non-Overlapping Interview Slots",
        difficulty="easy",
        primary_topic_slug="greedy",
        topic_tags=("greedy", "sorting"),
        statement_md=(
            "Given `n` half-open `[start, end)` interview intervals, select the maximum number of "
            "mutually non-overlapping interviews (touching endpoints `[a, b)` and `[b, c)` do NOT "
            "overlap)."
        ),
        input_format_md="Line 1: `n`. Next `n` lines: `start end`.",
        output_format_md="Maximum integer count of compatible interviews.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n log n)",
        expected_space_complexity="O(1) extra",
        hints=(
            "Sorting by start time fails if an early event spans the entire day.",
            "Exchange argument: pick the compatible interval that finishes earliest.",
            "Sort intervals ascending by end coordinate `e`.",
            "Track last_end; accept interval `(s, e)` whenever `s >= last_end`.",
            "Update last_end = e and increment count.",
        ),
        editorial_md="Earliest-finish-time greedy leaves maximal remaining horizon cleanly.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n = toks[0]\n"
            "pairs = [(toks[1 + 2 * i], toks[2 + 2 * i]) for i in range(n)]\n"
            "iv = sorted(pairs, key=lambda x: x[1])\n"
            "cnt, last_end = 0, -10**18\n"
            "for s, e in iv:\n"
            "    if s >= last_end:\n"
            "        cnt += 1\n"
            "        last_end = e\n"
            "print(cnt)\n"
        ),
        test_cases=(
            _TC("4\n1 3\n2 4\n3 5\n0 6", "2", False, False, "[1,3) and [3,5) do not overlap."),
            _TC("3\n1 2\n1 2\n1 2", "1", False, True, "Identical overlapping intervals choose 1."),
            _TC("1\n5 9", "1", True, True),
            _TC("3\n1 10\n2 3\n4 5", "2", True, False),
            _TC("4\n0 2\n2 4\n4 6\n6 8", "4", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="jump-reach-minimum-hops",
        title="Minimum Relay Hops Across Array",
        difficulty="medium",
        primary_topic_slug="greedy",
        topic_tags=("greedy", "arrays"),
        statement_md=(
            "Starting at index `0` of `a[0..n-1]`, each index permits jumping forward up to `a[i]` "
            "steps. Assuming index `n - 1` is reachable, find the minimum number of jumps required."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` non-negative integers.",
        output_format_md="Minimum integer jumps to reach index `n - 1`.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "Treat each jump count as exploring a BFS frontier interval [l..cur_end].",
            "Track farthest index reachable within the current jump level.",
            "When index i hits cur_end (for i < n - 1), increment jumps and set "
            "cur_end = farthest.",
            "Edge case n == 1 needs 0 jumps.",
            "Single O(n) pass finds minimum BFS depth without a queue.",
        ),
        editorial_md="Implicit greedy BFS layer boundaries find minimum jumps in O(n) & O(1).",
        python_solution=(
            "import sys\n"
            "a = list(map(int, sys.stdin.read().split()))[1:]\n"
            "jumps = cur_end = far = 0\n"
            "for i in range(len(a) - 1):\n"
            "    far = max(far, i + a[i])\n"
            "    if i == cur_end:\n"
            "        jumps += 1\n"
            "        cur_end = far\n"
            "print(jumps)\n"
        ),
        test_cases=(
            _TC("5\n2 3 1 1 4", "2", False, False, "0 -> 1 -> 4 uses 2 jumps."),
            _TC("1\n0", "0", False, True, "Already at last index."),
            _TC("2\n1 0", "1", True, True),
            _TC("5\n1 1 1 1 1", "4", True, False),
            _TC("6\n2 1 3 2 1 1", "2", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="candy-neighbor-ratings",
        title="Fair Neighbor Bonus Allocation",
        difficulty="hard",
        primary_topic_slug="greedy",
        topic_tags=("greedy", "arrays"),
        statement_md=(
            "Assign positive integer bonuses (`>= 1`) to `n` engineers with performance ratings "
            "`r[0..n-1]` so any engineer with a strictly higher rating than an adjacent neighbor "
            "receives strictly higher bonus. Minimize the total bonus sum."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` integers.",
        output_format_md="Minimum total positive integer bonus sum.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(n)",
        hints=(
            "Equal neighbors do NOT require equal bonuses, only strictly higher "
            "> neighbor gets more.",
            "Initialize bonus = [1] * n.",
            "Left-to-right pass ensures r[i] > r[i - 1] => bonus[i] = bonus[i - 1] + 1.",
            "Right-to-left pass enforces r[i] > r[i + 1] => bonus[i] = "
            "max(bonus[i], bonus[i + 1] + 1).",
            "Sum the resulting array.",
        ),
        editorial_md=(
            "Two directional greedy sweeps satisfy both left and right strict inequalities."
        ),
        python_solution=(
            "import sys\n"
            "r = list(map(int, sys.stdin.read().split()))[1:]\n"
            "n = len(r)\n"
            "b = [1] * n\n"
            "for i in range(1, n):\n"
            "    if r[i] > r[i - 1]:\n"
            "        b[i] = b[i - 1] + 1\n"
            "for i in range(n - 2, -1, -1):\n"
            "    if r[i] > r[i + 1]:\n"
            "        b[i] = max(b[i], b[i + 1] + 1)\n"
            "print(sum(b))\n"
        ),
        test_cases=(
            _TC("3\n1 0 2", "5", False, False, "Bonuses [2, 1, 2] sum to 5."),
            _TC("3\n1 2 2", "4", False, True, "Equal neighbor gets 1: [1, 2, 1] = 4."),
            _TC("1\n9", "1", True, True),
            _TC("4\n4 3 2 1", "10", True, False),
            _TC("5\n1 3 4 5 2", "11", True, False),
        ),
    ),
    # --- 19. DYNAMIC PROGRAMMING ---
    ProblemSeedSpec(
        slug="non-adjacent-house-gain",
        title="Max Non-Adjacent Sprint Points",
        difficulty="easy",
        primary_topic_slug="dp",
        topic_tags=("dp", "arrays"),
        statement_md=(
            "Given non-negative task scores `a[0..n-1]`, pick a subset maximizing total score with "
            "no two adjacent tasks selected."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` non-negative integers.",
        output_format_md="Maximum integer total score.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "At index i, either skip a[i] (keep prev1) or take a[i] + prev2.",
            "Transition: cur = max(prev1, prev2 + a[i]).",
            "Shift state (prev2, prev1) = (prev1, cur).",
            "Handle n == 1 cleanly.",
            "Space optimizes completely to two scalar variables.",
        ),
        editorial_md=(
            "Rolling 1D DP state computes optimal independent set along a path in O(1) space."
        ),
        python_solution=(
            "import sys\n"
            "a = list(map(int, sys.stdin.read().split()))[1:]\n"
            "p2 = p1 = 0\n"
            "for x in a:\n"
            "    p2, p1 = p1, max(p1, p2 + x)\n"
            "print(p1)\n"
        ),
        test_cases=(
            _TC("4\n1 2 3 1", "4", False, False, "Pick index 0 (1) and index 2 (3) = 4."),
            _TC("5\n2 7 9 3 1", "12", False, False, "Pick 2 + 9 + 1 = 12."),
            _TC("1\n8", "8", True, True),
            _TC("2\n5 9", "9", True, True),
            _TC("4\n0 0 0 0", "0", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="min-coin-budget-change",
        title="Minimum Coin Tokens for Target",
        difficulty="medium",
        primary_topic_slug="dp",
        topic_tags=("dp", "arrays"),
        statement_md=(
            "Given `n` distinct coin denominations and target integer `T`, "
            "compute the minimum total "
            "coins (infinite supply) summing to `T`, or `-1` if unreachable."
        ),
        input_format_md="Line 1: `n T`. Line 2: `n` positive integer coins.",
        output_format_md="Minimum integer coins, or `-1`.",
        constraints_md="`1 <= n <= 20`, `0 <= T <= 10^4`.",
        expected_time_complexity="O(n * T)",
        expected_space_complexity="O(T)",
        hints=(
            "Greedy fails on denominations like [1, 3, 4] targeting 6 (greedy "
            "picks 4+1+1=3 vs 3+3=2).",
            "Build dp[0..T] initialized to INF with dp[0] = 0.",
            "For each amount x in 1..T, check dp[x] = min(dp[x], dp[x - c] + 1) for c <= x.",
            "Check if dp[T] >= INF to return -1.",
            "Bottom-up unbounded knapsack takes O(n * T).",
        ),
        editorial_md="Bottom-up 1D DP computes shortest coin path across [0..T].",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, t = toks[0], toks[1]\n"
            "coins = toks[2:2 + n]\n"
            "INF = t + 1\n"
            "dp = [INF] * (t + 1)\n"
            "dp[0] = 0\n"
            "for c in coins:\n"
            "    for x in range(c, t + 1):\n"
            "        if dp[x - c] + 1 < dp[x]:\n"
            "            dp[x] = dp[x - c] + 1\n"
            "print(-1 if dp[t] > t else dp[t])\n"
        ),
        test_cases=(
            _TC("3 11\n1 2 5", "3", False, False, "5 + 5 + 1 = 11 using 3 coins."),
            _TC("1 3\n2", "-1", False, True, "Only coin 2 cannot sum to 3."),
            _TC("1 0\n5", "0", True, True),
            _TC("3 6\n1 3 4", "2", True, True),
            _TC("2 10\n3 7", "2", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="edit-distance-strings",
        title="Minimum String Edit Distance",
        difficulty="hard",
        primary_topic_slug="dp",
        topic_tags=("dp", "strings"),
        statement_md=(
            "Given strings `A` and `B`, compute the minimum number of single-character edits "
            "(insert, delete, or replace) required to transform `A` into `B`."
        ),
        input_format_md="Line 1: string `A`. Line 2: string `B`.",
        output_format_md="Minimum integer Levenshtein distance.",
        constraints_md="`0 <= len(A), len(B) <= 1000`.",
        expected_time_complexity="O(|A| * |B|)",
        expected_space_complexity="O(min(|A|, |B|))",
        hints=(
            "Let dp[i][j] be edit distance between A[:i] and B[:j].",
            "If A[i - 1] == B[j - 1], no edit needed: dp[i][j] = dp[i - 1][j - 1].",
            "Otherwise take 1 + min(delete dp[i-1][j], insert dp[i][j-1], replace dp[i-1][j-1]).",
            "Base rows: dp[0][j] = j and dp[i][0] = i.",
            "Rolling 1D row compresses space cleanly to O(|B|).",
        ),
        editorial_md=(
            "Classic Levenshtein DP with 1D rolling row in O(|A|*|B|) time and O(|B|) space."
        ),
        python_solution=(
            "import sys\n"
            "lines = sys.stdin.read().splitlines()\n"
            "a = lines[0] if len(lines) > 0 else ''\n"
            "b = lines[1] if len(lines) > 1 else ''\n"
            "m, n = len(a), len(b)\n"
            "dp = list(range(n + 1))\n"
            "for i in range(1, m + 1):\n"
            "    prev = dp[0]\n"
            "    dp[0] = i\n"
            "    for j in range(1, n + 1):\n"
            "        temp = dp[j]\n"
            "        if a[i - 1] == b[j - 1]:\n"
            "            dp[j] = prev\n"
            "        else:\n"
            "            dp[j] = 1 + min(prev, dp[j], dp[j - 1])\n"
            "        prev = temp\n"
            "print(dp[n])\n"
        ),
        test_cases=(
            _TC("horse\nros", "3", False, False, "horse -> rorse -> rose -> ros."),
            _TC("intention\nexecution", "5", False, False, "Requires 5 single-character edits."),
            _TC("abc\nabc", "0", True, True),
            _TC("a\nb", "1", True, True),
            _TC("kitten\nsitting", "3", True, False),
        ),
    ),
    # --- 20. BIT MANIPULATION ---
    ProblemSeedSpec(
        slug="single-unpaired-packet-xor",
        title="Unique Unpaired Packet Signature",
        difficulty="easy",
        primary_topic_slug="bit_manipulation",
        topic_tags=("bit_manipulation", "arrays"),
        statement_md=(
            "Every integer packet ID in `a[0..n-1]` appears exactly twice except one unique ID "
            "that appears once. Find that unique ID in `O(n)` time and `O(1)` extra memory."
        ),
        input_format_md="Line 1: `n` (odd). Line 2: `n` integers.",
        output_format_md="Single unpaired integer.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "XOR is commutative and associative: x ^ x = 0 and x ^ 0 = x.",
            "XORing all elements cancels out all pairs cleanly.",
            "Initialize acc = 0 and fold acc ^= x across the list.",
            "Negative integers also cancel cleanly under two's complement XOR.",
            "Return acc.",
        ),
        editorial_md="Bitwise XOR cancellation leaves the singleton value in O(1) space.",
        python_solution=(
            "import sys\n"
            "ans = 0\n"
            "for x in list(map(int, sys.stdin.read().split()))[1:]:\n"
            "    ans ^= x\n"
            "print(ans)\n"
        ),
        test_cases=(
            _TC("5\n4 1 2 1 2", "4", False, False, "1 and 2 cancel out, leaving 4."),
            _TC("1\n-7", "-7", False, True, "Single element returns itself."),
            _TC("3\n9 0 9", "0", True, True),
            _TC("7\n10 20 30 10 30 20 55", "55", True, False),
            _TC("5\n-3 -5 -3 -5 8", "8", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="popcount-range-array",
        title="Binary Set-Bit Counts 0..N",
        difficulty="medium",
        primary_topic_slug="bit_manipulation",
        topic_tags=("bit_manipulation", "dp"),
        statement_md=(
            "Given non-negative integer `N`, return an array `bits[0..N]` where `bits[i]` is the "
            "count of `1` bits in binary representation of `i`, computed in linear `O(N)` time."
        ),
        input_format_md="Single integer `N`.",
        output_format_md="Space-separated `N + 1` bit counts.",
        constraints_md="`0 <= N <= 10^5`.",
        expected_time_complexity="O(N)",
        expected_space_complexity="O(N)",
        hints=(
            "Notice i >> 1 removes only the least significant bit of i.",
            "The lowest bit contributes (i & 1).",
            "So bits[i] = bits[i >> 1] + (i & 1).",
            "Alternatively bits[i] = bits[i & (i - 1)] + 1 drops lowest set bit.",
            "Fill dp[0..N] in one pass.",
        ),
        editorial_md=(
            "Bit-shift DP transition bits[i] = bits[i >> 1] + (i & 1) runs in linear O(N)."
        ),
        python_solution=(
            "import sys\n"
            "n = int(sys.stdin.read().strip())\n"
            "dp = [0] * (n + 1)\n"
            "for i in range(1, n + 1):\n"
            "    dp[i] = dp[i >> 1] + (i & 1)\n"
            "print(' '.join(map(str, dp)))\n"
        ),
        test_cases=(
            _TC("5", "0 1 1 2 1 2", False, False, "Counts for 0..5 are [0,1,1,2,1,2]."),
            _TC("0", "0", False, True, "N=0 returns 0."),
            _TC("2", "0 1 1", True, True),
            _TC("8", "0 1 1 2 1 2 2 3 1", True, False),
            _TC("1", "0 1", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="two-unpaired-ids-xor",
        title="Isolate Dual Unpaired Signals",
        difficulty="hard",
        primary_topic_slug="bit_manipulation",
        topic_tags=("bit_manipulation", "arrays"),
        statement_md=(
            "In `a[0..n-1]`, every integer appears twice except TWO distinct numbers `x < y` that "
            "each appear once. Find `x` and `y` in `O(n)` time and `O(1)` extra space."
        ),
        input_format_md="Line 1: `n` (even). Line 2: `n` integers.",
        output_format_md="Space-separated `x y` with `x < y`.",
        constraints_md="`2 <= n <= 10^5`, guaranteed two distinct singletons.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "XOR of all numbers gives x ^ y != 0 because x != y.",
            "Isolate rightmost differing set bit: diff_bit = xor_all & -xor_all.",
            "Notice x and y MUST differ at diff_bit (one has 1, the other has 0).",
            "Partition all numbers by (num & diff_bit) != 0 and XOR each group separately.",
            "Print min(a, b), max(a, b).",
        ),
        editorial_md=(
            "Lowest differing set bit partitions singletons into two clean XOR groups in O(1)."
        ),
        python_solution=(
            "import sys\n"
            "arr = list(map(int, sys.stdin.read().split()))[1:]\n"
            "xor_all = 0\n"
            "for v in arr:\n"
            "    xor_all ^= v\n"
            "bit = xor_all & -xor_all\n"
            "a = b = 0\n"
            "for v in arr:\n"
            "    if v & bit:\n"
            "        a ^= v\n"
            "    else:\n"
            "        b ^= v\n"
            "print(f'{min(a, b)} {max(a, b)}')\n"
        ),
        test_cases=(
            _TC("6\n1 2 1 3 2 5", "3 5", False, False, "3 and 5 appear once."),
            _TC("2\n-1 0", "-1 0", False, True, "Negative singleton paired cleanly with 0."),
            _TC("4\n7 9 7 12", "9 12", True, False),
            _TC("6\n0 4 4 8 8 2", "0 2", True, True),
            _TC("4\n-10 -5 -10 3", "-5 3", True, False),
        ),
    ),
    # --- 21. MATHEMATICAL REASONING ---
    ProblemSeedSpec(
        slug="euclid-gcd-lcm-pair",
        title="Synchronization Cycle GCD & LCM",
        difficulty="easy",
        primary_topic_slug="math",
        topic_tags=("math", "recursion"),
        statement_md=(
            "Given two positive integers `a` and `b` representing background "
            "polling intervals, print "
            "their Greatest Common Divisor (`GCD`) and Least Common Multiple (`LCM`)."
        ),
        input_format_md="Single line: `a b`.",
        output_format_md="`gcd lcm`.",
        constraints_md="`1 <= a, b <= 10^9`.",
        expected_time_complexity="O(log min(a, b))",
        expected_space_complexity="O(1)",
        hints=(
            "Use Euclid's algorithm: gcd(a, b) = gcd(b, a % b) until b == 0.",
            "Remember lcm(a, b) = (a // gcd) * b avoids overflow in fixed-width languages.",
            "Divide BEFORE multiplying.",
            "Test edge case where a == b or a = 1.",
            "Output f'{g} {lcm}'.",
        ),
        editorial_md=(
            "Euclidean algorithm finds GCD in O(log min(a,b)); divide before multiply for LCM."
        ),
        python_solution=(
            "import sys, math\n"
            "a, b = map(int, sys.stdin.read().split())\n"
            "g = math.gcd(a, b)\n"
            "print(f'{g} {(a // g) * b}')\n"
        ),
        test_cases=(
            _TC("12 18", "6 36", False, False, "GCD(12,18)=6, LCM=36."),
            _TC("7 13", "1 91", False, True, "Coprime primes yield GCD 1 and LCM 91."),
            _TC("1 1", "1 1", True, True),
            _TC("1000000000 1000000000", "1000000000 1000000000", True, True),
            _TC("24 36", "12 72", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="sieve-prime-count",
        title="Count Primes Strictly Below N",
        difficulty="medium",
        primary_topic_slug="math",
        topic_tags=("math", "arrays"),
        statement_md=(
            "Given integer `N`, count how many prime numbers exist **strictly less than `N`** "
            "using the Sieve of Eratosthenes."
        ),
        input_format_md="Single integer `N`.",
        output_format_md="Count of primes strictly `< N`.",
        constraints_md="`0 <= N <= 5 * 10^5`.",
        expected_time_complexity="O(N log log N)",
        expected_space_complexity="O(N)",
        hints=(
            "Primes strictly less than 2 do not exist -> return 0 for N <= 2.",
            "Create boolean array is_prime[0..N-1] initialized True, with 0 and 1 False.",
            "Only loop prime candidates p up to int(N**0.5) + 1.",
            "Cross out multiples starting from p * p cleanly in step p.",
            "Sum remaining True flags.",
        ),
        editorial_md=(
            "Eratosthenes sieve crossing off multiples starting at p^2 runs in O(N log log N)."
        ),
        python_solution=(
            "import sys\n"
            "n = int(sys.stdin.read().strip())\n"
            "if n <= 2:\n"
            "    print(0)\n"
            "else:\n"
            "    sieve = bytearray([1]) * n\n"
            "    sieve[0] = sieve[1] = 0\n"
            "    for p in range(2, int(n**0.5) + 1):\n"
            "        if sieve[p]:\n"
            "            sieve[p * p:n:p] = b'\\x00' * len(range(p * p, n, p))\n"
            "    print(sum(sieve))\n"
        ),
        test_cases=(
            _TC("10", "4", False, False, "Primes < 10 are 2, 3, 5, 7."),
            _TC("2", "0", False, True, "Strictly less than 2 yields 0."),
            _TC("0", "0", True, True),
            _TC("3", "1", True, True),
            _TC("100", "25", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="lattice-binomial-mod",
        title="Grid Paths Modulo 10^9 + 7",
        difficulty="hard",
        primary_topic_slug="math",
        topic_tags=("math", "dp", "recursion"),
        statement_md=(
            "Compute the number of unique down/right paths from top-left `(0, 0)` to bottom-right "
            "`(R-1, C-1)` in an `R x C` grid, printed modulo `1,000,000,007`."
        ),
        input_format_md="Single line: `R C`.",
        output_format_md="Integer `C(R + C - 2, min(R, C) - 1) mod 1000000007`.",
        constraints_md="`1 <= R, C <= 10^5`.",
        expected_time_complexity="O(min(R, C))",
        expected_space_complexity="O(1)",
        hints=(
            "A path needs exactly (R - 1) down moves and (C - 1) right moves.",
            "Total steps n = R + C - 2; choose k = min(R - 1, C - 1) positions for one direction.",
            "Compute C(n, k) modulo prime P = 10^9 + 7 using modular multiplicative inverses.",
            "By Fermat's Little Theorem, inverse(x, P) = pow(x, P - 2, P).",
            "Maintain running num and den modulo P in O(min(R, C)).",
        ),
        editorial_md=(
            "Binomial coefficient C(R+C-2, min(R,C)-1) mod 10^9+7 with Fermat "
            "inverse runs in O(min(R,C))."
        ),
        python_solution=(
            "import sys\n"
            "r, c = map(int, sys.stdin.read().split())\n"
            "MOD = 1_000_000_007\n"
            "n, k = r + c - 2, min(r - 1, c - 1)\n"
            "num = den = 1\n"
            "for i in range(1, k + 1):\n"
            "    num = (num * (n - k + i)) % MOD\n"
            "    den = (den * i) % MOD\n"
            "print((num * pow(den, MOD - 2, MOD)) % MOD)\n"
        ),
        test_cases=(
            _TC("3 7", "28", False, False, "C(8, 2) = 28 unique paths."),
            _TC("1 10", "1", False, True, "Single row has only 1 right-only path."),
            _TC("1 1", "1", True, True),
            _TC("3 2", "3", True, False),
            _TC("100 100", "690285631", True, False),
        ),
    ),
)
