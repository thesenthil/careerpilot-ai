"""Original problems — Part 3: Recursion, Backtracking, Trees, BST & Heaps (15)."""

from __future__ import annotations

from app.modules.coding.catalog.types import ProblemSeedSpec, TestCaseSeed

_TC = TestCaseSeed

PART3_PROBLEMS: tuple[ProblemSeedSpec, ...] = (
    # --- 12. RECURSION ---
    ProblemSeedSpec(
        slug="fast-modular-exponent",
        title="Binary Exponentiation Modulo M",
        difficulty="easy",
        primary_topic_slug="recursion",
        topic_tags=("recursion", "math", "bit_manipulation"),
        statement_md=(
            "Given non-negative integers `base`, `exp`, and modulus `mod >= 2`, compute "
            "`(base^exp) % mod` cleanly in `O(log exp)` using divide-and-conquer recursion."
        ),
        input_format_md="Single line: `base exp mod`.",
        output_format_md="Single integer `(base^exp) % mod`.",
        constraints_md="`0 <= base, exp <= 10^12`, `2 <= mod <= 10^9 + 7`.",
        expected_time_complexity="O(log exp)",
        expected_space_complexity="O(log exp) recursion stack",
        hints=(
            "Base case: exp == 0 returns 1 % mod.",
            "Reduce exp // 2 recursively into half = pow(base, exp // 2, mod).",
            "Square half modulo mod.",
            "If exp is odd, multiply once more by (base % mod) modulo mod.",
            "Divide exponent by 2 per recursive frame.",
        ),
        editorial_md="Repeated squaring splits exp in half recursively at each step.",
        python_solution=(
            "import sys\n"
            "b, e, m = map(int, sys.stdin.read().split())\n"
            "def mp(x: int, p: int) -> int:\n"
            "    if p == 0:\n"
            "        return 1 % m\n"
            "    h = mp(x, p // 2)\n"
            "    res = (h * h) % m\n"
            "    return (res * (x % m)) % m if p % 2 else res\n"
            "print(mp(b, e))\n"
        ),
        test_cases=(
            _TC("2 10 1000", "24", False, False, "1024 % 1000 = 24."),
            _TC("5 0 7", "1", False, True, "Any base to power 0 equals 1 mod 7."),
            _TC("0 0 5", "1", True, True),
            _TC("0 12 9", "0", True, True),
            _TC("3 1000000 1000000007", "64935414", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="kth-symbol-binary-expansion",
        title="Recursive Signal Symbol at Index K",
        difficulty="medium",
        primary_topic_slug="recursion",
        topic_tags=("recursion", "bit_manipulation"),
        statement_md=(
            "Row `1` is `'0'`. Each subsequent row `r` replaces every `'0'` with `'01'` and every "
            "`'1'` with `'10'`. Given 1-based `N` and `K`, output the `K`-th bit "
            "(`0` or `1`) in row `N`."
        ),
        input_format_md="Single line: `N K`.",
        output_format_md="`0` or `1`.",
        constraints_md="`1 <= N <= 30`, `1 <= K <= 2^(N-1)`.",
        expected_time_complexity="O(N)",
        expected_space_complexity="O(N)",
        hints=(
            "Row N has length 2^(N - 1), which is too large to materialize for N = 30.",
            "Row N's first half equals Row N - 1 verbatim; second half is bitwise complement.",
            "Let mid = 2^(N - 2).",
            "If K <= mid, recurse on (N - 1, K).",
            "Else return 1 - solve(N - 1, K - mid).",
        ),
        editorial_md=(
            "Exploit binary self-similarity: left half repeats parent, right half flips it."
        ),
        python_solution=(
            "import sys\n"
            "n, k = map(int, sys.stdin.read().split())\n"
            "def sym(r: int, idx: int) -> int:\n"
            "    if r == 1:\n"
            "        return 0\n"
            "    mid = 1 << (r - 2)\n"
            "    if idx <= mid:\n"
            "        return sym(r - 1, idx)\n"
            "    return 1 - sym(r - 1, idx - mid)\n"
            "print(sym(n, k))\n"
        ),
        test_cases=(
            _TC("4 5", "1", False, False, "Row 4 is 01101001; 5th bit is 1."),
            _TC("2 2", "1", False, True, "Row 2 is 01; 2nd bit is 1."),
            _TC("1 1", "0", True, True),
            _TC("3 3", "1", True, False),
            _TC("10 512", "1", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="parenthesization-way-evaluator",
        title="Ways to Parenthesize Arithmetic Expression",
        difficulty="hard",
        primary_topic_slug="recursion",
        topic_tags=("recursion", "dp", "strings"),
        statement_md=(
            "Given an expression containing non-negative integers separated by `+`, `-`, or `*`, "
            "print ALL possible evaluation results from valid full "
            "parenthesizations, sorted ascending "
            "(keeping duplicates) space-separated."
        ),
        input_format_md="Single line expression string (at most 10 operators).",
        output_format_md="Space-separated sorted integers.",
        constraints_md="`1 <= operator count <= 10`.",
        expected_time_complexity="O(Catalan(m) * m) with memoization",
        expected_space_complexity="O(Catalan(m))",
        hints=(
            "Every operator position can serve as the outer root operation.",
            "Recursively collect all values from left substring and right substring.",
            "Combine cartesian pairs (l, r) with +, -, or * cleanly.",
            "Base case: substring containing digits only returns [int(sub)].",
            "Memoize by substring (or slice indices) and sort final output list.",
        ),
        editorial_md="Divide-and-conquer splitting on every operator with memoization.",
        python_solution=(
            "import sys\n"
            "from functools import lru_cache\n"
            "expr = sys.stdin.read().strip()\n"
            "@lru_cache(None)\n"
            "def eval_sub(s: str) -> list[int]:\n"
            "    ans = []\n"
            "    for i, ch in enumerate(s):\n"
            "        if ch in '+-*':\n"
            "            for a in eval_sub(s[:i]):\n"
            "                for b in eval_sub(s[i + 1:]):\n"
            "                    v = a + b if ch == '+' else (a - b if ch == '-' else a * b)\n"
            "                    ans.append(v)\n"
            "    return ans if ans else [int(s)]\n"
            "print(' '.join(map(str, sorted(eval_sub(expr)))))\n"
        ),
        test_cases=(
            _TC("2-1-1", "0 2", False, False, "((2-1)-1)=0 and (2-(1-1))=2."),
            _TC(
                "2*3-4*5",
                "-34 -14 -10 -10 10",
                False,
                False,
                "Sorted results across 5 Catalan trees.",
            ),
            _TC("42", "42", True, True),
            _TC("1+2+3", "6 6", True, True),
            _TC("3*2-1", "3 5", True, False),
        ),
    ),
    # --- 13. BACKTRACKING ---
    ProblemSeedSpec(
        slug="lex-subsets-generator",
        title="Lexicographical Power Set",
        difficulty="easy",
        primary_topic_slug="backtracking",
        topic_tags=("backtracking", "recursion"),
        statement_md=(
            "Given `n` distinct integers, generate all `2^n` subsets. Print each non-empty subset "
            "as sorted space-separated numbers, with lines ordered "
            "lexicographically (and print `EMPTY` "
            "first for the empty subset)."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` distinct integers.",
        output_format_md="`2^n` lines starting with `EMPTY` then sorted subsets.",
        constraints_md="`0 <= n <= 12`.",
        expected_time_complexity="O(n * 2^n)",
        expected_space_complexity="O(n * 2^n)",
        hints=(
            "Sort the input numbers first so DFS emits subsets in lexicographical order.",
            "At recursive call dfs(start, path), record current path before recursing further.",
            "Loop i from start to n - 1, append nums[i], recurse(i + 1), and pop.",
            "Represent empty path cleanly as 'EMPTY'.",
            "Join collected lines with newlines.",
        ),
        editorial_md=(
            "Sort inputs once; pre-order DFS generates subsets in exact lexicographic order."
        ),
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n = toks[0]\n"
            "nums = sorted(toks[1:1 + n])\n"
            "out, path = [], []\n"
            "def dfs(start: int) -> None:\n"
            "    out.append(' '.join(map(str, path)) if path else 'EMPTY')\n"
            "    for i in range(start, n):\n"
            "        path.append(nums[i])\n"
            "        dfs(i + 1)\n"
            "        path.pop()\n"
            "dfs(0)\n"
            "print('\\n'.join(out))\n"
        ),
        test_cases=(
            _TC(
                "2\n3 1",
                "EMPTY\n1\n1 3\n3",
                False,
                False,
                "Ordered lexicographically after sorting [1, 3].",
            ),
            _TC("0\n", "EMPTY", False, True, "Empty input has only EMPTY subset."),
            _TC("1\n5", "EMPTY\n5", True, True),
            _TC("3\n3 2 1", "EMPTY\n1\n1 2\n1 2 3\n1 3\n2\n2 3\n3", True, False),
            _TC("2\n-2 4", "EMPTY\n-2\n-2 4\n4", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="exact-target-combination-sum",
        title="Bounded Budget Module Combinations",
        difficulty="medium",
        primary_topic_slug="backtracking",
        topic_tags=("backtracking", "arrays"),
        statement_md=(
            "Given `n` distinct positive integers `c[0..n-1]` (unlimited supply "
            "per item) and target "
            "`T`, print all unique combinations summing to `T`, ordered "
            "lexicographically, or `NONE`."
        ),
        input_format_md="Line 1: `n T`. Line 2: `n` distinct positive integers.",
        output_format_md="Sorted ascending combinations one per line, or `NONE`.",
        constraints_md="`1 <= n <= 20`, `1 <= T <= 40`.",
        expected_time_complexity="Exponential bounded by target T",
        expected_space_complexity="O(T)",
        hints=(
            "Sort candidates first so exploration stays strictly non-decreasing.",
            "Pass current index `start` so you can reuse `c[start]` without going backward.",
            "Prune immediately when `rem < c[i]` because sorted remaining items are larger.",
            "Record copy of path when `rem == 0`.",
            "Print `NONE` if no combination reaches 0.",
        ),
        editorial_md=(
            "Sorted candidate DFS starting at current index eliminates duplicate permutations."
        ),
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, t = toks[0], toks[1]\n"
            "c = sorted(toks[2:2 + n])\n"
            "res, path = [], []\n"
            "def bt(start: int, rem: int) -> None:\n"
            "    if rem == 0:\n"
            "        res.append(' '.join(map(str, path)))\n"
            "        return\n"
            "    for i in range(start, n):\n"
            "        if c[i] > rem:\n"
            "            break\n"
            "        path.append(c[i])\n"
            "        bt(i, rem - c[i])\n"
            "        path.pop()\n"
            "bt(0, t)\n"
            "print('\\n'.join(res) if res else 'NONE')\n"
        ),
        test_cases=(
            _TC("4 7\n2 3 6 7", "2 2 3\n7", False, False, "2+2+3=7 and 7=7."),
            _TC("1 5\n4", "NONE", False, True, "4 cannot form 5."),
            _TC("2 4\n2 4", "2 2\n4", True, False),
            _TC("3 8\n2 3 5", "2 2 2 2\n2 3 3\n3 5", True, False),
            _TC("1 3\n3", "3", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="n-queens-placement-count",
        title="Non-Attacking Router Matrix Count",
        difficulty="hard",
        primary_topic_slug="backtracking",
        topic_tags=("backtracking", "bit_manipulation"),
        statement_md=(
            "Count the total number of distinct arrangements to place `N` servers on an `N x N` "
            "grid such that no two share a row, column, or diagonal."
        ),
        input_format_md="Single integer `N`.",
        output_format_md="Total integer valid configurations.",
        constraints_md="`1 <= N <= 12`.",
        expected_time_complexity="O(N!)",
        expected_space_complexity="O(N)",
        hints=(
            "Place exactly one queen per row `r = 0..N-1`.",
            "Maintain three sets (or bitmasks): occupied columns, r - c "
            "diagonals, r + c anti-diagonals.",
            "Try all valid columns `c` in row `r`, recurse to `r + 1`, then backtrack.",
            "Bitmask pruning cuts constant factor sharply in O(1) bit checks.",
            "Base case r == N returns 1.",
        ),
        editorial_md=(
            "Row-by-row backtracking with diagonal bitmasks counts N-queens solutions cleanly."
        ),
        python_solution=(
            "import sys\n"
            "n = int(sys.stdin.read().strip())\n"
            "full = (1 << n) - 1\n"
            "def dfs(cols: int, d1: int, d2: int) -> int:\n"
            "    if cols == full:\n"
            "        return 1\n"
            "    avail = full & ~(cols | d1 | d2)\n"
            "    cnt = 0\n"
            "    while avail:\n"
            "        bit = avail & -avail\n"
            "        avail -= bit\n"
            "        cnt += dfs(cols | bit, (d1 | bit) << 1 & full, (d2 | bit) >> 1)\n"
            "    return cnt\n"
            "print(dfs(0, 0, 0))\n"
        ),
        test_cases=(
            _TC("4", "2", False, False, "4x4 board has 2 valid arrangements."),
            _TC("1", "1", False, True, "1x1 board has 1 arrangement."),
            _TC("2", "0", True, True),
            _TC("3", "0", True, True),
            _TC("8", "92", True, False),
        ),
    ),
    # --- 14. TREES ---
    ProblemSeedSpec(
        slug="binary-tree-level-widths",
        title="Level-Order Binary Tree Averages",
        difficulty="easy",
        primary_topic_slug="trees",
        topic_tags=("trees", "queues"),
        statement_md=(
            "Given a binary tree in level-order token format (`null` for missing nodes), compute "
            "the level-by-level sums from root downward, separated by spaces."
        ),
        input_format_md="Line 1: space-separated level-order tokens (`int` or `null`).",
        output_format_md="Space-separated integer sum per tree depth.",
        constraints_md="`1 <= nodes <= 10^4`, values fit in 32-bit int.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(n)",
        hints=(
            "Build binary tree links sequentially using a FIFO construction queue.",
            "Run BFS level by level recording len(q) nodes per depth.",
            "Sum node values across all nodes in the current depth batch.",
            "Skip null tokens cleanly without enqueueing children for missing slots.",
            "Return list of depth sums cleanly.",
        ),
        editorial_md="Construct binary tree from level tokens, then sum per depth with BFS.",
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "toks = sys.stdin.read().split()\n"
            "class TN:\n"
            "    def __init__(self, v: int): self.v, self.l, self.r = v, None, None\n"
            "root = TN(int(toks[0]))\n"
            "cq, i = deque([root]), 1\n"
            "while cq and i < len(toks):\n"
            "    node = cq.popleft()\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.l = TN(int(toks[i])); cq.append(node.l)\n"
            "    i += 1\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.r = TN(int(toks[i])); cq.append(node.r)\n"
            "    i += 1\n"
            "q, out = deque([root]), []\n"
            "while q:\n"
            "    s = 0\n"
            "    for _ in range(len(q)):\n"
            "        cur = q.popleft()\n"
            "        s += cur.v\n"
            "        if cur.l: q.append(cur.l)\n"
            "        if cur.r: q.append(cur.r)\n"
            "    out.append(str(s))\n"
            "print(' '.join(out))\n"
        ),
        test_cases=(
            _TC(
                "3 9 20 null null 15 7", "3 29 22", False, False, "Depth sums: 3, 9+20=29, 15+7=22."
            ),
            _TC("5", "5", False, True, "Single root sums to 5."),
            _TC("1 2 null 3", "1 2 3", True, True),
            _TC("10 -5 5 null null 2 8", "10 0 10", True, False),
            _TC("1 2 3 4 5 6 7", "1 5 22", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="binary-tree-diameter-edges",
        title="Longest Path Between Any Two Tree Nodes",
        difficulty="medium",
        primary_topic_slug="trees",
        topic_tags=("trees", "recursion"),
        statement_md=(
            "Given a binary tree in level-order format (`null` for missing nodes), compute its "
            "diameter measured in **number of edges** along the longest simple path between any "
            "two nodes."
        ),
        input_format_md="Single line space-separated level-order tokens.",
        output_format_md="Single integer maximum edge diameter.",
        constraints_md="`1 <= nodes <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(h)",
        hints=(
            "The longest path through a node equals left_height + right_height edges.",
            "Remember the longest path might NOT pass through the root.",
            "Write post-order DFS returning node height while updating a global max diameter.",
            "Null child has height 0; non-null child contributes height edges cleanly.",
            "depth(node) returns 1 + max(lh, rh); update best = max(best, lh + rh).",
        ),
        editorial_md="Post-order height DFS computes left + right subtree edge spans at each node.",
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "toks = sys.stdin.read().split()\n"
            "class TN:\n"
            "    def __init__(self, v: int): self.v, self.l, self.r = v, None, None\n"
            "root = TN(int(toks[0]))\n"
            "cq, i = deque([root]), 1\n"
            "while cq and i < len(toks):\n"
            "    node = cq.popleft()\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.l = TN(int(toks[i])); cq.append(node.l)\n"
            "    i += 1\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.r = TN(int(toks[i])); cq.append(node.r)\n"
            "    i += 1\n"
            "best = 0\n"
            "def height(n: TN | None) -> int:\n"
            "    global best\n"
            "    if not n:\n"
            "        return 0\n"
            "    lh, rh = height(n.l), height(n.r)\n"
            "    best = max(best, lh + rh)\n"
            "    return 1 + max(lh, rh)\n"
            "height(root)\n"
            "print(best)\n"
        ),
        test_cases=(
            _TC("1 2 3 4 5", "3", False, False, "Path 4-2-1-3 has 3 edges."),
            _TC("1", "0", False, True, "Single node has diameter 0."),
            _TC("1 2", "1", True, True),
            _TC("1 2 null 3 4 null 5", "3", True, False),
            _TC("1 2 3 4 5 null null 6", "4", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="binary-tree-max-path-sum",
        title="Maximum Weighted Tree Path",
        difficulty="hard",
        primary_topic_slug="trees",
        topic_tags=("trees", "dp", "recursion"),
        statement_md=(
            "Given a binary tree in level-order token format where node values may be negative, "
            "compute the maximum sum of ANY non-empty simple path (starting and "
            "ending at any nodes)."
        ),
        input_format_md="Single line level-order tokens (`int` or `null`).",
        output_format_md="Maximum path sum integer.",
        constraints_md="`1 <= nodes <= 10^4`, `-10^4 <= val <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(h)",
        hints=(
            "At any node u, a path bending at u takes u.val + max(0, gain(L)) + max(0, gain(R)).",
            "What u returns up to its parent can only pick ONE branch: u.val + "
            "max(0, gain(L), gain(R)).",
            "Negative subtree gains should be clamped to 0 using max(0, ...).",
            "Initialize global answer to -inf (or root.v) to support all-negative trees.",
            "Post-order DFS visits each node once in O(n).",
        ),
        editorial_md=(
            "Track global max bend sum u + L+ + R+ while returning max single-branch gain upward."
        ),
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "toks = sys.stdin.read().split()\n"
            "class TN:\n"
            "    def __init__(self, v: int): self.v, self.l, self.r = v, None, None\n"
            "root = TN(int(toks[0]))\n"
            "cq, i = deque([root]), 1\n"
            "while cq and i < len(toks):\n"
            "    node = cq.popleft()\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.l = TN(int(toks[i])); cq.append(node.l)\n"
            "    i += 1\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.r = TN(int(toks[i])); cq.append(node.r)\n"
            "    i += 1\n"
            "best = root.v\n"
            "def gain(n: TN | None) -> int:\n"
            "    global best\n"
            "    if not n:\n"
            "        return 0\n"
            "    lg, rg = max(0, gain(n.l)), max(0, gain(n.r))\n"
            "    best = max(best, n.v + lg + rg)\n"
            "    return n.v + max(lg, rg)\n"
            "gain(root)\n"
            "print(best)\n"
        ),
        test_cases=(
            _TC("-10 9 20 null null 15 7", "42", False, False, "Path 15 -> 20 -> 7 sums to 42."),
            _TC("-3", "-3", False, True, "All-negative tree selects -3."),
            _TC("1 2 3", "6", True, False),
            _TC("-2 -1 -3", "-1", True, True),
            _TC("5 4 8 11 null 13 4", "41", True, False),
        ),
    ),
    # --- 15. BINARY SEARCH TREES ---
    ProblemSeedSpec(
        slug="validate-strict-bst",
        title="Verify Strict BST Ordering Invariant",
        difficulty="easy",
        primary_topic_slug="bst",
        topic_tags=("bst", "trees", "recursion"),
        statement_md=(
            "Given a binary tree in level-order format (`null` for missing children), determine "
            "whether it satisfies strict Binary Search Tree ordering (`left < node < right` across "
            "entire subtrees). Output `VALID` or `INVALID`."
        ),
        input_format_md="Single line level-order tokens.",
        output_format_md="`VALID` or `INVALID`.",
        constraints_md="`1 <= nodes <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(h)",
        hints=(
            "Checking only immediate children fails when a deeper right-left "
            "descendant violates root.",
            "Pass permissible open bounds (lo, hi) down each recursive call.",
            "Left child narrows upper bound to node.v; right child narrows lower bound to node.v.",
            "Strict inequality: return False if not (lo < node.v < hi).",
            "Alternatively check whether inorder traversal is strictly ascending.",
        ),
        editorial_md="Propagate open interval (lo, hi) bounds top-down during DFS validation.",
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "toks = sys.stdin.read().split()\n"
            "class TN:\n"
            "    def __init__(self, v: int): self.v, self.l, self.r = v, None, None\n"
            "root = TN(int(toks[0]))\n"
            "cq, i = deque([root]), 1\n"
            "while cq and i < len(toks):\n"
            "    node = cq.popleft()\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.l = TN(int(toks[i])); cq.append(node.l)\n"
            "    i += 1\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.r = TN(int(toks[i])); cq.append(node.r)\n"
            "    i += 1\n"
            "def ok(n: TN | None, lo: float, hi: float) -> bool:\n"
            "    if not n:\n"
            "        return True\n"
            "    if not (lo < n.v < hi):\n"
            "        return False\n"
            "    return ok(n.l, lo, n.v) and ok(n.r, n.v, hi)\n"
            "print('VALID' if ok(root, float('-inf'), float('inf')) else 'INVALID')\n"
        ),
        test_cases=(
            _TC("2 1 3", "VALID", False, False, "1 < 2 < 3 satisfies strict BST bounds."),
            _TC(
                "5 1 4 null null 3 6",
                "INVALID",
                False,
                False,
                "Right child 4 < root 5 violates BST.",
            ),
            _TC("10 5 15 null null 6 20", "INVALID", True, True),
            _TC("7", "VALID", True, True),
            _TC("2 2 3", "INVALID", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="bst-kth-smallest-node",
        title="K-th Smallest Key in BST",
        difficulty="medium",
        primary_topic_slug="bst",
        topic_tags=("bst", "stacks", "trees"),
        statement_md=(
            "Given a valid BST in level-order token format on line 1 and integer `k` on line 2, "
            "find the `k`-th smallest (1-based) key inside the BST."
        ),
        input_format_md="Line 1: level-order BST tokens. Line 2: integer `k`.",
        output_format_md="The `k`-th smallest integer value.",
        constraints_md="`1 <= k <= nodes <= 10^4`.",
        expected_time_complexity="O(h + k)",
        expected_space_complexity="O(h)",
        hints=(
            "Inorder traversal visits a BST in strictly ascending order.",
            "Iterative inorder with an explicit stack lets you stop right at the k-th pop.",
            "Push left spine while cur is not None, pop top, decrement k.",
            "If k == 0 return popped value, else step cur = top.r.",
            "Avoid visiting the entire right subtree once k hits 0.",
        ),
        editorial_md="Iterative inorder stack halts immediately on the k-th smallest node visited.",
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "lines = sys.stdin.read().strip().splitlines()\n"
            "toks = lines[0].split()\n"
            "k = int(lines[1].strip())\n"
            "class TN:\n"
            "    def __init__(self, v: int): self.v, self.l, self.r = v, None, None\n"
            "root = TN(int(toks[0]))\n"
            "cq, i = deque([root]), 1\n"
            "while cq and i < len(toks):\n"
            "    node = cq.popleft()\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.l = TN(int(toks[i])); cq.append(node.l)\n"
            "    i += 1\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.r = TN(int(toks[i])); cq.append(node.r)\n"
            "    i += 1\n"
            "st, cur, ans = [], root, 0\n"
            "while st or cur:\n"
            "    while cur:\n"
            "        st.append(cur)\n"
            "        cur = cur.l\n"
            "    cur = st.pop()\n"
            "    k -= 1\n"
            "    if k == 0:\n"
            "        ans = cur.v\n"
            "        break\n"
            "    cur = cur.r\n"
            "print(ans)\n"
        ),
        test_cases=(
            _TC("3 1 4 null 2\n1", "1", False, False, "1st smallest key is 1."),
            _TC("5 3 6 2 4 null null 1\n3", "3", False, False, "Inorder: 1, 2, 3, 4, 5, 6."),
            _TC("10\n1", "10", True, True),
            _TC("4 2 6 1 3 5 7\n7", "7", True, False),
            _TC("4 2 6 1 3 5 7\n4", "4", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="bst-lowest-common-ancestor-recover",
        title="BST Lowest Common Ancestor",
        difficulty="hard",
        primary_topic_slug="bst",
        topic_tags=("bst", "trees"),
        statement_md=(
            "Given a valid BST of distinct keys in level-order format on line 1 and two existing "
            "values `p q` on line 2, find the value of their Lowest Common Ancestor (LCA)."
        ),
        input_format_md="Line 1: level-order BST tokens. Line 2: `p q`.",
        output_format_md="Single integer LCA node value.",
        constraints_md="`2 <= nodes <= 10^4`, `p` and `q` both exist in BST.",
        expected_time_complexity="O(h)",
        expected_space_complexity="O(1) iterative",
        hints=(
            "Exploit BST ordering instead of running generic binary-tree backtracking.",
            "If both p and q are smaller than cur.v, the LCA must lie in cur.left.",
            "If both p and q are greater than cur.v, the LCA must lie in cur.right.",
            "Otherwise p and q split across cur (or one equals cur), so cur IS the LCA.",
            "Walk down iteratively in O(h) time and O(1) extra space.",
        ),
        editorial_md="Descend until p and q diverge around current node or match cur.v directly.",
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "lines = sys.stdin.read().strip().splitlines()\n"
            "toks = lines[0].split()\n"
            "p, q = map(int, lines[1].split())\n"
            "class TN:\n"
            "    def __init__(self, v: int): self.v, self.l, self.r = v, None, None\n"
            "root = TN(int(toks[0]))\n"
            "cq, i = deque([root]), 1\n"
            "while cq and i < len(toks):\n"
            "    node = cq.popleft()\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.l = TN(int(toks[i])); cq.append(node.l)\n"
            "    i += 1\n"
            "    if i < len(toks) and toks[i] != 'null':\n"
            "        node.r = TN(int(toks[i])); cq.append(node.r)\n"
            "    i += 1\n"
            "cur = root\n"
            "while cur:\n"
            "    if p < cur.v and q < cur.v:\n"
            "        cur = cur.l\n"
            "    elif p > cur.v and q > cur.v:\n"
            "        cur = cur.r\n"
            "    else:\n"
            "        print(cur.v)\n"
            "        break\n"
        ),
        test_cases=(
            _TC(
                "6 2 8 0 4 7 9 null null 3 5\n2 8", "6", False, False, "2 < 6 < 8 splits at root 6."
            ),
            _TC(
                "6 2 8 0 4 7 9 null null 3 5\n2 4", "2", False, True, "Node 2 is an ancestor of 4."
            ),
            _TC("2 1\n2 1", "2", True, True),
            _TC("6 2 8 0 4 7 9\n7 9", "8", True, False),
            _TC("6 2 8 0 4 7 9 null null 3 5\n3 5", "4", True, False),
        ),
    ),
    # --- 16. HEAPS ---
    ProblemSeedSpec(
        slug="top-k-frequent-error-codes",
        title="Top K Most Frequent Metric IDs",
        difficulty="easy",
        primary_topic_slug="heaps",
        topic_tags=("heaps", "hash_maps"),
        statement_md=(
            "Given `n` integer log codes and `k`, identify the `k` most frequent distinct codes. "
            "Break frequency ties by picking the **smaller** code value first, and print final "
            "selected codes sorted ascending."
        ),
        input_format_md="Line 1: `n k`. Line 2: `n` integers.",
        output_format_md="`k` space-separated codes sorted ascending.",
        constraints_md="`1 <= k <= distinct <= n <= 10^5`.",
        expected_time_complexity="O(n log k)",
        expected_space_complexity="O(n)",
        hints=(
            "Count frequencies using a hash map first.",
            "Sort keys or maintain a size-k min-heap keyed by (freq, -code).",
            "For deterministic tie-breaking, smaller numeric code wins when freq ties.",
            "After picking top k items, sort the chosen codes ascending for display.",
            "Using heapq.nlargest(k, freq.items(), key=lambda x: (x[1], -x[0])).",
        ),
        editorial_md="Frequency map + size-k priority selection cleanly extracts top-K IDs.",
        python_solution=(
            "import sys\n"
            "import heapq\n"
            "from collections import Counter\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, k = toks[0], toks[1]\n"
            "cnt = Counter(toks[2:2 + n])\n"
            "top = heapq.nlargest(k, cnt.items(), key=lambda kv: (kv[1], -kv[0]))\n"
            "print(' '.join(map(str, sorted(kv[0] for kv in top))))\n"
        ),
        test_cases=(
            _TC("6 2\n1 1 1 2 2 3", "1 2", False, False, "1 appears 3x, 2 appears 2x."),
            _TC("4 2\n5 2 5 2", "2 5", False, True, "Both appear twice -> pick 2 and 5."),
            _TC("1 1\n99", "99", True, True),
            _TC("5 1\n10 20 10 20 30", "10", True, True),
            _TC("7 2\n4 4 7 7 7 9 9", "4 7", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="merge-k-sorted-streams",
        title="Merge K Sorted Log Streams",
        difficulty="medium",
        primary_topic_slug="heaps",
        topic_tags=("heaps", "linked_lists"),
        statement_md=(
            "Given `k` individually sorted non-decreasing integer arrays, merge "
            "them into one single "
            "sorted sequence using a size-`k` min-heap."
        ),
        input_format_md="Line 1: `k`. Next `k` lines: integer `m` followed by `m` sorted ints.",
        output_format_md="Space-separated merged sorted integers (or `EMPTY` if all zero length).",
        constraints_md="Total elements `<= 10^5`.",
        expected_time_complexity="O(N log k)",
        expected_space_complexity="O(k)",
        hints=(
            "Push only the first element `(val, list_idx, elem_idx)` from each non-empty stream.",
            "Pop the smallest triple cleanly in O(log k).",
            "Append val to output and advance elem_idx + 1 inside that stream if remaining.",
            "Keep tuple ordering exact so equal values compare stream indices safely.",
            "Handle empty streams cleanly by ignoring m == 0 lines.",
        ),
        editorial_md="K-way min-heap merge keeps heap bounded at size <= k.",
        python_solution=(
            "import sys\n"
            "import heapq\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "k, idx = toks[0], 1\n"
            "streams = []\n"
            "for _ in range(k):\n"
            "    m = toks[idx]\n"
            "    streams.append(toks[idx + 1:idx + 1 + m])\n"
            "    idx += 1 + m\n"
            "pq = [(s[0], i, 0) for i, s in enumerate(streams) if s]\n"
            "heapq.heapify(pq)\n"
            "out = []\n"
            "while pq:\n"
            "    v, si, ei = heapq.heappop(pq)\n"
            "    out.append(str(v))\n"
            "    if ei + 1 < len(streams[si]):\n"
            "        heapq.heappush(pq, (streams[si][ei + 1], si, ei + 1))\n"
            "print(' '.join(out) if out else 'EMPTY')\n"
        ),
        test_cases=(
            _TC(
                "3\n3 1 4 5\n3 1 3 4\n2 2 6",
                "1 1 2 3 4 4 5 6",
                False,
                False,
                "Merged 3 sorted streams.",
            ),
            _TC("2\n0\n2 -3 7", "-3 7", False, True, "Empty stream skipped cleanly."),
            _TC("1\n0", "EMPTY", True, True),
            _TC("2\n1 5\n1 5", "5 5", True, False),
            _TC("3\n2 10 20\n1 5\n3 1 15 25", "1 5 10 15 20 25", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="running-stream-median",
        title="Streaming Telemetry Median Tracker",
        difficulty="hard",
        primary_topic_slug="heaps",
        topic_tags=("heaps", "sorting"),
        statement_md=(
            "Process `n` incoming numbers sequentially. After each insertion, "
            "print the running median "
            "formatted to 1 decimal place (`x.0` or `x.5`) using two balanced heaps."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` integers.",
        output_format_md=(
            "`n` space-separated medians formatted cleanly to 1 decimal place (`%.1f`)."
        ),
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n log n)",
        expected_space_complexity="O(n)",
        hints=(
            "Split sorted prefix into a max-heap `lo` (lower half) and min-heap `hi` (upper half).",
            "Maintain invariant len(lo) >= len(hi) and len(lo) - len(hi) <= 1.",
            "In Python, negate numbers pushed into heapq for max-heap `lo`.",
            "Push to lo -> pop max to hi -> if len(lo) < len(hi), pop min of hi back to lo.",
            "Median is -lo[0] if len(lo) > len(hi) else (-lo[0] + hi[0]) / 2.0.",
        ),
        editorial_md="Two-heap balance invariant tracks running median in O(log n) per event.",
        python_solution=(
            "import sys\n"
            "import heapq\n"
            "arr = list(map(int, sys.stdin.read().split()))[1:]\n"
            "lo, hi, out = [], [], []\n"
            "for x in arr:\n"
            "    heapq.heappush(lo, -x)\n"
            "    heapq.heappush(hi, -heapq.heappop(lo))\n"
            "    if len(lo) < len(hi):\n"
            "        heapq.heappush(lo, -heapq.heappop(hi))\n"
            "    med = float(-lo[0]) if len(lo) > len(hi) else (-lo[0] + hi[0]) / 2.0\n"
            "    out.append(f'{med:.1f}')\n"
            "print(' '.join(out))\n"
        ),
        test_cases=(
            _TC("4\n1 2 3 4", "1.0 1.5 2.0 2.5", False, False, "Medians after each arrival."),
            _TC("3\n5 1 10", "5.0 3.0 5.0", False, False, "Middle element tracks cleanly."),
            _TC("1\n-4", "-4.0", True, True),
            _TC("4\n2 2 2 2", "2.0 2.0 2.0 2.0", True, True),
            _TC("5\n10 5 2 8 1", "10.0 7.5 5.0 6.5 5.0", True, False),
        ),
    ),
)
