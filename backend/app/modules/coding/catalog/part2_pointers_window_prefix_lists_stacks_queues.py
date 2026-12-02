"""Original problems — Part 2: Two Pointers, Sliding Window, Prefix, Lists, Stacks, Queues (18)."""

from __future__ import annotations

from app.modules.coding.catalog.types import ProblemSeedSpec, TestCaseSeed

_TC = TestCaseSeed

PART2_PROBLEMS: tuple[ProblemSeedSpec, ...] = (
    # --- 6. TWO POINTERS ---
    ProblemSeedSpec(
        slug="sorted-unique-deduplicate",
        title="Compress Sorted Metric Stream",
        difficulty="easy",
        primary_topic_slug="two_pointers",
        topic_tags=("two_pointers", "arrays"),
        statement_md=(
            "Given a sorted non-decreasing integer array `a[0..n-1]`, retain unique values in "
            "place using two pointers. Print count `k` on line 1 and the `k` "
            "unique values on line 2."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` sorted integers.",
        output_format_md="Line 1: `k`. Line 2: `k` space-separated unique ascending values.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1) extra",
        hints=(
            "Since elements are sorted, duplicates always appear next to each other.",
            "Keep a slow write index `w` starting at 1.",
            "Advance fast index `r` across 1..n-1; copy `a[r]` when `a[r] != a[w - 1]`.",
            "Wait: n = 1 keeps count 1 and element a[0].",
            "Print w followed by the slice a[:w].",
        ),
        editorial_md="Slow-fast write pointer keeps first copy of each run cleanly in O(n).",
        python_solution=(
            "import sys\n"
            "a = list(map(int, sys.stdin.read().split()))[1:]\n"
            "w = 1\n"
            "for r in range(1, len(a)):\n"
            "    if a[r] != a[w - 1]:\n"
            "        a[w] = a[r]\n"
            "        w += 1\n"
            "print(w)\n"
            "print(' '.join(map(str, a[:w])))\n"
        ),
        test_cases=(
            _TC("5\n1 1 2 3 3", "3\n1 2 3", False, False, "Retains 3 distinct values."),
            _TC("4\n-5 -5 -5 -5", "1\n-5", False, True, "All duplicates compress to one."),
            _TC("1\n9", "1\n9", True, True),
            _TC("6\n1 2 3 4 5 6", "6\n1 2 3 4 5 6", True, False),
            _TC("5\n0 0 1 1 2", "3\n0 1 2", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="max-barrier-reservoir",
        title="Max Container Capacity Pair",
        difficulty="medium",
        primary_topic_slug="two_pointers",
        topic_tags=("two_pointers", "greedy", "arrays"),
        statement_md=(
            "Given `n` vertical barrier heights `h[0..n-1]` positioned at `x = 0..n-1`, select two "
            "barriers maximizing `(j - i) * min(h[i], h[j])`."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` non-negative integers.",
        output_format_md="Single integer maximum area.",
        constraints_md="`2 <= n <= 10^5`, `0 <= h[i] <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "Start with widest span l = 0, r = n - 1.",
            "Moving the taller boundary inward can never increase width AND is "
            "capped by the shorter.",
            "Always advance whichever boundary has smaller height.",
            "Track best = max(best, (r - l) * min(h[l], h[r])).",
            "Loop while l < r moving l += 1 if h[l] <= h[r] else r -= 1.",
        ),
        editorial_md="Greedy pointer shrinking from widest ends guarantees optimal pair in O(n).",
        python_solution=(
            "import sys\n"
            "h = list(map(int, sys.stdin.read().split()))[1:]\n"
            "l, r, best = 0, len(h) - 1, 0\n"
            "while l < r:\n"
            "    best = max(best, (r - l) * min(h[l], h[r]))\n"
            "    if h[l] <= h[r]:\n"
            "        l += 1\n"
            "    else:\n"
            "        r -= 1\n"
            "print(best)\n"
        ),
        test_cases=(
            _TC(
                "9\n1 8 6 2 5 4 8 3 7",
                "49",
                False,
                False,
                "Heights 8 (idx 1) & 7 (idx 8) give 7*7=49.",
            ),
            _TC("2\n5 5", "5", False, True, "Width 1 * height 5 = 5."),
            _TC("3\n0 2 0", "0", True, True),
            _TC("5\n4 3 2 1 4", "16", True, False),
            _TC("4\n1 2 4 3", "4", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="rain-catchment-volume",
        title="Elevation Terrace Runoff Volume",
        difficulty="hard",
        primary_topic_slug="two_pointers",
        topic_tags=("two_pointers", "prefix_sums", "stacks"),
        statement_md=(
            "Given elevation bars `h[0..n-1]` of unit width, compute how many total units of "
            "rainwater remain trapped between bars after rain."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` non-negative integers.",
        output_format_md="Total integer trapped units.",
        constraints_md="`1 <= n <= 10^5`, `0 <= h[i] <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "Water above index i depends on min(max_left[i], max_right[i]) - h[i].",
            "Two pointers l and r can maintain left_max and right_max with O(1) space.",
            "If left_max <= right_max, index l is safely bounded by left_max on both sides.",
            "Accumulate max(0, left_max - h[l]) and advance l, else handle r symmetrically.",
            "Loop while l < r updating left_max / right_max and accumulating water.",
        ),
        editorial_md="Invariant left_max <= right_max pins exact water depth at pointer l in O(1).",
        python_solution=(
            "import sys\n"
            "h = list(map(int, sys.stdin.read().split()))[1:]\n"
            "l, r, lm, rm, water = 0, len(h) - 1, 0, 0, 0\n"
            "while l < r:\n"
            "    if h[l] <= h[r]:\n"
            "        lm = max(lm, h[l])\n"
            "        water += lm - h[l]\n"
            "        l += 1\n"
            "    else:\n"
            "        rm = max(rm, h[r])\n"
            "        water += rm - h[r]\n"
            "        r -= 1\n"
            "print(water)\n"
        ),
        test_cases=(
            _TC("12\n0 1 0 2 1 0 1 3 2 1 2 1", "6", False, False, "Basins hold 1+4+1 = 6 units."),
            _TC("6\n4 2 0 3 2 5", "9", False, False, "Left wall 4 & right wall 5 hold 9 units."),
            _TC("1\n5", "0", True, True),
            _TC("4\n1 2 3 4", "0", True, True),
            _TC("3\n5 0 5", "5", True, False),
        ),
    ),
    # --- 7. SLIDING WINDOW ---
    ProblemSeedSpec(
        slug="max-fixed-window-mean-sum",
        title="Peak Fixed K-Window Throughput",
        difficulty="easy",
        primary_topic_slug="sliding_window",
        topic_tags=("sliding_window", "arrays"),
        statement_md=(
            "Given throughput values `a[0..n-1]` and window width `k`, return the maximum sum "
            "over any contiguous subarray of exact length `k`."
        ),
        input_format_md="Line 1: `n k`. Line 2: `n` integers.",
        output_format_md="Maximum window sum.",
        constraints_md="`1 <= k <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "Compute sum of first k elements initially.",
            "Slide right by adding a[i] and subtracting a[i - k].",
            "Update best with each new window sum.",
            "Watch negative values: initialize best = cur_sum rather than 0.",
            "Loop i from k to n - 1 updating cur += a[i] - a[i - k].",
        ),
        editorial_md="Maintain rolling k-element window sum in O(n) time and O(1) space.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, k = toks[0], toks[1]\n"
            "a = toks[2:2 + n]\n"
            "cur = sum(a[:k])\n"
            "best = cur\n"
            "for i in range(k, n):\n"
            "    cur += a[i] - a[i - k]\n"
            "    best = max(best, cur)\n"
            "print(best)\n"
        ),
        test_cases=(
            _TC("6 3\n2 1 5 1 3 2", "9", False, False, "Window [5, 1, 3] gives 9."),
            _TC("4 2\n-5 -2 -8 -1", "-7", False, True, "Window [-5, -2] gives -7."),
            _TC("1 1\n42", "42", True, True),
            _TC("5 5\n1 2 3 4 5", "15", True, True),
            _TC("5 2\n10 -3 4 8 -2", "12", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="longest-distinct-char-span",
        title="Longest Unique Token Span",
        difficulty="medium",
        primary_topic_slug="sliding_window",
        topic_tags=("sliding_window", "strings", "hash_maps"),
        statement_md=(
            "Given a string `s`, compute the length of the longest contiguous substring with "
            "all unique characters."
        ),
        input_format_md="Single line string `s` (may be spaces/symbols, trimmed trailing newline).",
        output_format_md="Maximum integer length.",
        constraints_md="`0 <= len(s) <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(min(n, charset))",
        hints=(
            "Expand right pointer `r` step by step tracking last seen index of each char.",
            "When `s[r]` already appeared inside `[l..r-1]`, jump `l` past its previous index.",
            "Ensure `l` only moves forward: `l = max(l, last[s[r]] + 1)`.",
            "Update `best = max(best, r - l + 1)` cleanly.",
            "Use dict `last[ch] = r` in single linear pass.",
        ),
        editorial_md="Track last seen index per character to jump left boundary in O(1) amortized.",
        python_solution=(
            "import sys\n"
            "s = sys.stdin.read().rstrip('\\r\\n')\n"
            "last, l, best = {}, 0, 0\n"
            "for r, ch in enumerate(s):\n"
            "    if ch in last and last[ch] >= l:\n"
            "        l = last[ch] + 1\n"
            "    last[ch] = r\n"
            "    best = max(best, r - l + 1)\n"
            "print(best)\n"
        ),
        test_cases=(
            _TC("abcabcbb", "3", False, False, "'abc' has length 3."),
            _TC("pwwkew", "3", False, False, "'wke' has length 3."),
            _TC("zzzz", "1", True, True),
            _TC("a", "1", True, True),
            _TC("dvdf", "3", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="min-cover-substring",
        title="Smallest Window Covering Pattern",
        difficulty="hard",
        primary_topic_slug="sliding_window",
        topic_tags=("sliding_window", "hash_maps", "strings"),
        statement_md=(
            "Given string `s` and required multiset string `t`, output the shortest contiguous "
            "substring of `s` containing every character of `t` with matching multiplicity, or "
            "`NONE` if impossible. If ties exist, return the leftmost one."
        ),
        input_format_md="Line 1: string `s`. Line 2: string `t`.",
        output_format_md="Minimum covering substring, or `NONE`.",
        constraints_md="`1 <= len(s), len(t) <= 10^5`.",
        expected_time_complexity="O(|s| + |t|)",
        expected_space_complexity="O(|charset|)",
        hints=(
            "Count required frequencies from `t` and track how many distinct "
            "targets are satisfied.",
            "Expand right pointer `r` until all required counts are met (`have == need_distinct`).",
            "Then greedily shrink left pointer `l` while coverage stays valid, "
            "updating shortest span.",
            "Strictly compare `< best_len` so ties keep the leftmost window.",
            "Maintain `need` Counter and `win` Counter with `formed` counter.",
        ),
        editorial_md="Expand until valid coverage, then contract left pointer maximally.",
        python_solution=(
            "import sys\n"
            "from collections import Counter\n"
            "lines = sys.stdin.read().splitlines()\n"
            "s, t = lines[0], lines[1]\n"
            "need = Counter(t)\n"
            "win, formed, req = {}, 0, len(need)\n"
            "l, best = 0, (len(s) + 1, 0, 0)\n"
            "for r, ch in enumerate(s):\n"
            "    win[ch] = win.get(ch, 0) + 1\n"
            "    if ch in need and win[ch] == need[ch]:\n"
            "        formed += 1\n"
            "    while formed == req:\n"
            "        if r - l + 1 < best[0]:\n"
            "            best = (r - l + 1, l, r + 1)\n"
            "        lc = s[l]\n"
            "        win[lc] -= 1\n"
            "        if lc in need and win[lc] < need[lc]:\n"
            "            formed -= 1\n"
            "        l += 1\n"
            "print(s[best[1]:best[2]] if best[0] <= len(s) else 'NONE')\n"
        ),
        test_cases=(
            _TC("ADOBECODEBANC\nABC", "BANC", False, False, "'BANC' has length 4 covering A,B,C."),
            _TC("a\naa", "NONE", False, True, "Not enough 'a' occurrences."),
            _TC("a\na", "a", True, True),
            _TC("cabwefgewcwaefgcf\ncae", "cwae", True, False),
            _TC("aaflslflsldkalskaaa\naaa", "aaa", True, True),
        ),
    ),
    # --- 8. PREFIX SUMS ---
    ProblemSeedSpec(
        slug="static-range-query-sums",
        title="Batch Prefix Telemetry Queries",
        difficulty="easy",
        primary_topic_slug="prefix_sums",
        topic_tags=("prefix_sums", "arrays"),
        statement_md=(
            "Given array `a[0..n-1]` and `q` inclusive range queries `(l, r)`, answer the sum of "
            "each slice `a[l..r]` in `O(1)` per query after preprocessing."
        ),
        input_format_md="Line 1: `n q`. Line 2: `n` integers. Next `q` lines: `l r` (0-based).",
        output_format_md="`q` integers, one range sum per line.",
        constraints_md="`1 <= n, q <= 10^5`.",
        expected_time_complexity="O(n + q)",
        expected_space_complexity="O(n)",
        hints=(
            "Precompute an array pref of length n + 1 with pref[0] = 0.",
            "Set pref[i + 1] = pref[i] + a[i].",
            "Sum of [l..r] is strictly pref[r + 1] - pref[l].",
            "Verify 0-based inclusive bounds cleanly.",
            "Build prefix array in one pass, then answer queries in O(1).",
        ),
        editorial_md="Precompute pref[i+1] = sum(a[:i+1]); query sum is pref[r+1] - pref[l].",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, q = toks[0], toks[1]\n"
            "pref = [0] * (n + 1)\n"
            "for i in range(n):\n"
            "    pref[i + 1] = pref[i] + toks[2 + i]\n"
            "idx = 2 + n\n"
            "out = []\n"
            "for _ in range(q):\n"
            "    l, r = toks[idx], toks[idx + 1]\n"
            "    idx += 2\n"
            "    out.append(str(pref[r + 1] - pref[l]))\n"
            "print('\\n'.join(out))\n"
        ),
        test_cases=(
            _TC(
                "5 2\n3 -1 4 2 5\n0 2\n1 4", "6\n10", False, False, "[3,-1,4]=6 and [-1,4,2,5]=10."
            ),
            _TC("3 1\n10 20 30\n1 1", "20", False, True, "Single index slice [1..1] equals 20."),
            _TC("1 1\n-7\n0 0", "-7", True, True),
            _TC("4 2\n1 1 1 1\n0 3\n2 3", "4\n2", True, False),
            _TC("3 2\n0 0 0\n0 2\n1 2", "0\n0", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="product-excluding-index",
        title="Leave-One-Out Product Array",
        difficulty="medium",
        primary_topic_slug="prefix_sums",
        topic_tags=("prefix_sums", "arrays"),
        statement_md=(
            "Compute an output array `ans[0..n-1]` where `ans[i]` equals the product of all "
            "elements `a[j]` for `j != i`, without using division (so zeros work cleanly)."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` integers.",
        output_format_md="`n` space-separated product values.",
        constraints_md="`2 <= n <= 10^5`, final products fit in 64-bit integer.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1) extra excluding output",
        hints=(
            "Division breaks when any element equals 0.",
            "Every ans[i] splits into prefix_product(0..i-1) * suffix_product(i+1..n-1).",
            "Fill ans[i] with running left product during forward pass.",
            "Multiply ans[i] by running right product during reverse pass.",
            "Two passes yield exact result in O(n) without division.",
        ),
        editorial_md=(
            "Forward prefix product pass + backward suffix product multiplier avoids division."
        ),
        python_solution=(
            "import sys\n"
            "a = list(map(int, sys.stdin.read().split()))[1:]\n"
            "n = len(a)\n"
            "res = [1] * n\n"
            "pref = 1\n"
            "for i in range(n):\n"
            "    res[i] = pref\n"
            "    pref *= a[i]\n"
            "suf = 1\n"
            "for i in range(n - 1, -1, -1):\n"
            "    res[i] *= suf\n"
            "    suf *= a[i]\n"
            "print(' '.join(map(str, res)))\n"
        ),
        test_cases=(
            _TC("4\n1 2 3 4", "24 12 8 6", False, False, "Products excluding each item."),
            _TC(
                "5\n-1 1 0 -3 3", "0 0 9 0 0", False, True, "Single zero makes all other indices 0."
            ),
            _TC("3\n0 0 5", "0 0 0", True, True),
            _TC("2\n7 9", "9 7", True, False),
            _TC("4\n-2 2 -2 2", "-8 8 -8 8", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="longest-subarray-sum-divisible-k",
        title="Max Balanced Window Divisible by K",
        difficulty="hard",
        primary_topic_slug="prefix_sums",
        topic_tags=("prefix_sums", "hash_maps", "math"),
        statement_md=(
            "Find the length of the longest non-empty contiguous subarray in `a[0..n-1]` whose "
            "element sum is divisible by positive integer `K`. Output `0` if none exists."
        ),
        input_format_md="Line 1: `n K`. Line 2: `n` integers.",
        output_format_md="Maximum length integer.",
        constraints_md="`1 <= n <= 10^5`, `1 <= K <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(K)",
        hints=(
            "Subarray sum (l..r) is divisible by K iff pref[r] % K == pref[l - 1] % K.",
            "In modular arithmetic across negatives, Python `x % K` already "
            "normalizes to [0..K-1].",
            "Store ONLY the earliest index where each remainder `rem` appeared.",
            "Initialize `first_seen = {0: -1}` before scanning index 0.",
            "When `rem` repeats at `i`, update `best = max(best, i - first_seen[rem])`.",
        ),
        editorial_md="Track first index per normalized prefix remainder modulo K cleanly.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, k = toks[0], toks[1]\n"
            "first, pref, best = {0: -1}, 0, 0\n"
            "for i, x in enumerate(toks[2:2 + n]):\n"
            "    pref = (pref + x) % k\n"
            "    if pref in first:\n"
            "        best = max(best, i - first[pref])\n"
            "    else:\n"
            "        first[pref] = i\n"
            "print(best)\n"
        ),
        test_cases=(
            _TC(
                "6 5\n4 5 0 -2 -3 1",
                "6",
                False,
                False,
                "Full array sums to 5 which is divisible by 5.",
            ),
            _TC(
                "4 5\n5 0 -2 -3",
                "4",
                False,
                False,
                "Prefix [5, 0, -2, -3] sums to 0 (divisible by 5).",
            ),
            _TC("2 7\n1 2", "0", True, True),
            _TC("1 4\n-8", "1", True, True),
            _TC("5 4\n3 1 4 1 3", "5", True, False),
        ),
    ),
    # --- 9. LINKED LISTS ---
    ProblemSeedSpec(
        slug="reverse-sublist-nodes",
        title="Reverse Range in Singly Linked Chain",
        difficulty="easy",
        primary_topic_slug="linked_lists",
        topic_tags=("linked_lists", "two_pointers"),
        statement_md=(
            "Given `n` integers representing a singly linked list and 1-based positions `L <= R`, "
            "build the linked nodes, reverse only nodes from position `L` to `R` inclusive, and "
            "print the resulting chain."
        ),
        input_format_md="Line 1: `n L R`. Line 2: `n` integers.",
        output_format_md="Space-separated list values after reversal.",
        constraints_md="`1 <= L <= R <= n <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1) pointer rewiring",
        hints=(
            "Use a dummy head pointing to index 1 so L = 1 works uniformly.",
            "Advance prev exactly L - 1 steps to stand just before node L.",
            "Repeatedly move cur.next to right after prev for R - L iterations.",
            "This performs clean head-insertion inside the bounded sub-chain.",
            "Print values walking from dummy.next.",
        ),
        editorial_md="Dummy node + R-L head-insertion pointer swaps reverse [L..R] in single pass.",
        python_solution=(
            "import sys\n"
            "class Node:\n"
            "    def __init__(self, v: int, nxt=None): self.v, self.next = v, nxt\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, l, r = toks[0], toks[1], toks[2]\n"
            "dummy = cur = Node(0)\n"
            "for x in toks[3:3 + n]:\n"
            "    cur.next = Node(x)\n"
            "    cur = cur.next\n"
            "prev = dummy\n"
            "for _ in range(l - 1):\n"
            "    prev = prev.next\n"
            "cur = prev.next\n"
            "for _ in range(r - l):\n"
            "    nxt = cur.next\n"
            "    cur.next = nxt.next\n"
            "    nxt.next = prev.next\n"
            "    prev.next = nxt\n"
            "out, p = [], dummy.next\n"
            "while p:\n"
            "    out.append(str(p.v))\n"
            "    p = p.next\n"
            "print(' '.join(out))\n"
        ),
        test_cases=(
            _TC("5 2 4\n1 2 3 4 5", "1 4 3 2 5", False, False, "Nodes 2..4 reverse to 4 3 2."),
            _TC("3 1 3\n10 20 30", "30 20 10", False, True, "Full reversal from head to tail."),
            _TC("1 1 1\n7", "7", True, True),
            _TC("4 3 3\n1 2 3 4", "1 2 3 4", True, True),
            _TC("5 1 2\n9 8 7 6 5", "8 9 7 6 5", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="reorder-alternating-halves",
        title="Fold List Ends Alternatingly",
        difficulty="medium",
        primary_topic_slug="linked_lists",
        topic_tags=("linked_lists", "two_pointers"),
        statement_md=(
            "Given a singly linked list `v_0, v_1, ..., v_{n-1}`, reorder nodes in-place into "
            "`v_0, v_{n-1}, v_1, v_{n-2}, ...` without allocating an array of node values."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` integers.",
        output_format_md="Space-separated values after folding.",
        constraints_md="`1 <= n <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1) extra",
        hints=(
            "Split the chain at its midpoint using slow and fast pointers.",
            "Reverse the second half in-place cleanly.",
            "Merge the first half and reversed second half by alternating pointers.",
            "Terminate first half's tail with None before reversing second half.",
            "Walk resulting head collecting values cleanly.",
        ),
        editorial_md="Middle-split -> reverse second half -> weave two halves cleanly in O(n).",
        python_solution=(
            "import sys\n"
            "class Node:\n"
            "    def __init__(self, v: int, nxt=None): self.v, self.next = v, nxt\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "head = cur = Node(0)\n"
            "for x in toks[1:]:\n"
            "    cur.next = Node(x)\n"
            "    cur = cur.next\n"
            "h = head.next\n"
            "slow = fast = h\n"
            "while fast and fast.next and fast.next.next:\n"
            "    slow = slow.next\n"
            "    fast = fast.next.next\n"
            "sec, slow.next, prev = slow.next, None, None\n"
            "while sec:\n"
            "    nxt = sec.next\n"
            "    sec.next = prev\n"
            "    prev, sec = sec, nxt\n"
            "p1, p2 = h, prev\n"
            "while p2:\n"
            "    n1, n2 = p1.next, p2.next\n"
            "    p1.next, p2.next = p2, n1\n"
            "    p1, p2 = n1, n2\n"
            "out = []\n"
            "while h:\n"
            "    out.append(str(h.v))\n"
            "    h = h.next\n"
            "print(' '.join(out))\n"
        ),
        test_cases=(
            _TC("4\n1 2 3 4", "1 4 2 3", False, False, "Interleaves [1,2] and reversed [4,3]."),
            _TC("5\n1 2 3 4 5", "1 5 2 4 3", False, False, "Middle node 3 ends last."),
            _TC("1\n9", "9", True, True),
            _TC("2\n5 8", "5 8", True, True),
            _TC("6\n10 20 30 40 50 60", "10 60 20 50 30 40", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="k-group-chain-reverse",
        title="Reverse K-Sized Linked Blocks",
        difficulty="hard",
        primary_topic_slug="linked_lists",
        topic_tags=("linked_lists", "recursion"),
        statement_md=(
            "Given a singly linked list of length `n` and group size `k`, reverse every contiguous "
            "block of `k` nodes in-place. If fewer than `k` nodes remain at the tail, keep them "
            "in their original order."
        ),
        input_format_md="Line 1: `n k`. Line 2: `n` integers.",
        output_format_md="Space-separated transformed list values.",
        constraints_md="`1 <= k <= n <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1) iterative",
        hints=(
            "Use a dummy node and track group_prev before each block of k.",
            "Probe k nodes ahead first; if fewer than k exist, stop immediately.",
            "Reverse the k links between group_prev.next and group_next.",
            "Re-link group_prev -> new_head and advance group_prev = old_head.",
            "Repeat until remaining tail length < k.",
        ),
        editorial_md="Iterative pointer reversal per verified k-node block runs in O(n) and O(1).",
        python_solution=(
            "import sys\n"
            "class Node:\n"
            "    def __init__(self, v: int, nxt=None): self.v, self.next = v, nxt\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, k = toks[0], toks[1]\n"
            "dummy = cur = Node(0)\n"
            "for x in toks[2:2 + n]:\n"
            "    cur.next = Node(x)\n"
            "    cur = cur.next\n"
            "gp = dummy\n"
            "while True:\n"
            "    kth = gp\n"
            "    for _ in range(k):\n"
            "        kth = kth.next\n"
            "        if not kth:\n"
            "            kth = None\n"
            "            break\n"
            "    if not kth:\n"
            "        break\n"
            "    gnext = kth.next\n"
            "    prev, cur = gnext, gp.next\n"
            "    while cur != gnext:\n"
            "        tmp = cur.next\n"
            "        cur.next = prev\n"
            "        prev, cur = cur, tmp\n"
            "    tail = gp.next\n"
            "    gp.next = kth\n"
            "    gp = tail\n"
            "out, p = [], dummy.next\n"
            "while p:\n"
            "    out.append(str(p.v))\n"
            "    p = p.next\n"
            "print(' '.join(out))\n"
        ),
        test_cases=(
            _TC(
                "5 2\n1 2 3 4 5", "2 1 4 3 5", False, False, "[1,2] & [3,4] reverse; tail 5 stays."
            ),
            _TC(
                "5 3\n1 2 3 4 5",
                "3 2 1 4 5",
                False,
                False,
                "Tail [4,5] has < 3 nodes so stays unchanged.",
            ),
            _TC("4 1\n1 2 3 4", "1 2 3 4", True, True),
            _TC("3 3\n7 8 9", "9 8 7", True, True),
            _TC("6 2\n1 2 3 4 5 6", "2 1 4 3 6 5", True, False),
        ),
    ),
    # --- 10. STACKS ---
    ProblemSeedSpec(
        slug="balanced-delimiter-validator",
        title="Config Delimiter Nesting Audit",
        difficulty="easy",
        primary_topic_slug="stacks",
        topic_tags=("stacks", "strings"),
        statement_md=(
            "Validate whether a bracket expression made of `(`, `)`, `[`, `]`, `{`, `}` is "
            "properly opened and closed in matching LIFO order. Output `VALID` or `INVALID`."
        ),
        input_format_md="Single line bracket string `s`.",
        output_format_md="`VALID` or `INVALID`.",
        constraints_md="`1 <= len(s) <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(n)",
        hints=(
            "Push opening brackets onto a stack.",
            "On any closing bracket, verify the stack is non-empty and top matches pair.",
            "Pop on match, return INVALID immediately on mismatch.",
            "After loop ends, stack must be completely empty.",
            "Map closing -> opening brackets cleanly in a dict.",
        ),
        editorial_md=(
            "LIFO stack checks every closing delimiter against most recent unmatched opener."
        ),
        python_solution=(
            "import sys\n"
            "s = sys.stdin.read().strip()\n"
            "pair = {')': '(', ']': '[', '}': '{'}\n"
            "st, ok = [], True\n"
            "for ch in s:\n"
            "    if ch in '([{':\n"
            "        st.append(ch)\n"
            "    elif ch in pair:\n"
            "        if not st or st.pop() != pair[ch]:\n"
            "            ok = False\n"
            "            break\n"
            "print('VALID' if ok and not st else 'INVALID')\n"
        ),
        test_cases=(
            _TC("{[()]}", "VALID", False, False, "Clean nested brackets."),
            _TC("([)]", "INVALID", False, False, "Interleaved brackets violate LIFO."),
            _TC(")", "INVALID", True, True),
            _TC("(", "INVALID", True, True),
            _TC("()[]{}", "VALID", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="daily-wait-monotonic-stack",
        title="Next Higher Metric Wait Days",
        difficulty="medium",
        primary_topic_slug="stacks",
        topic_tags=("stacks", "arrays"),
        statement_md=(
            "Given daily peak temperatures `t[0..n-1]`, for each day `i` compute how many days "
            "you must wait until a strictly warmer day `j > i` occurs, or `0` if none exists."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` integers.",
        output_format_md="Space-separated `n` integers.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(n)",
        hints=(
            "Maintain a stack of unresolved indices whose temperatures are non-increasing.",
            "When `t[i] > t[st[-1]]`, index `i` resolves all cooler unresolved days.",
            "Pop `idx = st.pop()` and set `ans[idx] = i - idx`.",
            "Push current `i` after popping strictly smaller entries.",
            "Each index enters and leaves the stack at most once -> O(n).",
        ),
        editorial_md=(
            "Decreasing monotonic index stack resolves next-greater element spans in O(n)."
        ),
        python_solution=(
            "import sys\n"
            "t = list(map(int, sys.stdin.read().split()))[1:]\n"
            "ans, st = [0] * len(t), []\n"
            "for i, x in enumerate(t):\n"
            "    while st and t[st[-1]] < x:\n"
            "        prev = st.pop()\n"
            "        ans[prev] = i - prev\n"
            "    st.append(i)\n"
            "print(' '.join(map(str, ans)))\n"
        ),
        test_cases=(
            _TC(
                "8\n73 74 75 71 69 72 76 73",
                "1 1 4 2 1 1 0 0",
                False,
                False,
                "Matches first strictly greater right neighbor.",
            ),
            _TC(
                "4\n90 80 70 60",
                "0 0 0 0",
                False,
                True,
                "Strictly descending sequence has 0 waits.",
            ),
            _TC("1\n50", "0", True, True),
            _TC("3\n30 30 31", "2 1 0", True, True),
            _TC("4\n10 20 30 40", "1 1 1 0", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="histogram-largest-rectangle",
        title="Maximal Histogram Bar Rectangle",
        difficulty="hard",
        primary_topic_slug="stacks",
        topic_tags=("stacks", "arrays"),
        statement_md=(
            "Given `n` adjacent histogram bar heights `h[0..n-1]` of unit width, find the largest "
            "rectangular area fitting cleanly inside the bars."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` non-negative integers.",
        output_format_md="Maximum integer rectangular area.",
        constraints_md="`1 <= n <= 10^5`, `0 <= h[i] <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(n)",
        hints=(
            "Each bar height h[k] can form a rectangle extending to first "
            "smaller bars on left and right.",
            "Use an increasing monotonic stack storing (start_idx, height) or indices.",
            "Append sentinel height 0 at the end to flush remaining bars cleanly.",
            "Width = i - st[-1] - 1 if st else i.",
            "Pop whenever h[i] < h[st[-1]] and compute area.",
        ),
        editorial_md=(
            "Increasing monotonic stack with trailing 0 sentinel finds nearest left/right bounds."
        ),
        python_solution=(
            "import sys\n"
            "h = list(map(int, sys.stdin.read().split()))[1:] + [0]\n"
            "st, best = [], 0\n"
            "for i, x in enumerate(h):\n"
            "    while st and h[st[-1]] > x:\n"
            "        ht = h[st.pop()]\n"
            "        w = i if not st else i - st[-1] - 1\n"
            "        best = max(best, ht * w)\n"
            "    st.append(i)\n"
            "print(best)\n"
        ),
        test_cases=(
            _TC(
                "6\n2 1 5 6 2 3",
                "10",
                False,
                False,
                "Heights 5 and 6 form width 2 * height 5 = 10.",
            ),
            _TC("2\n2 4", "4", False, False, "Single height-4 bar or 2x2 gives 4."),
            _TC("1\n0", "0", True, True),
            _TC("4\n3 3 3 3", "12", True, False),
            _TC("5\n6 2 5 4 5", "12", True, False),
        ),
    ),
    # --- 11. QUEUES ---
    ProblemSeedSpec(
        slug="recent-ping-rate-counter",
        title="Rolling 3000ms Request Counter",
        difficulty="easy",
        primary_topic_slug="queues",
        topic_tags=("queues", "sliding_window"),
        statement_md=(
            "Process `n` strictly increasing API request timestamps `t_0 < t_1 < ... < t_{n-1}` in "
            "milliseconds. For each arrival `t_i`, output how many total "
            "requests fell in inclusive "
            "window `[t_i - 3000, t_i]`."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` ascending integers.",
        output_format_md="Space-separated counts for each timestamp.",
        constraints_md="`1 <= n <= 10^5`, `0 <= t_i <= 10^9`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(n)",
        hints=(
            "Push each incoming timestamp to the back of a FIFO queue.",
            "Timestamps older than t - 3000 will never belong to future windows.",
            "Pop from the front while q[0] < t - 3000.",
            "The answer for t is simply len(q).",
            "Each timestamp is enqueued and dequeued once -> O(n).",
        ),
        editorial_md="FIFO queue evicts expired timestamps strictly below t - 3000 cleanly.",
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "ts = list(map(int, sys.stdin.read().split()))[1:]\n"
            "q, out = deque(), []\n"
            "for t in ts:\n"
            "    q.append(t)\n"
            "    while q[0] < t - 3000:\n"
            "        q.popleft()\n"
            "    out.append(str(len(q)))\n"
            "print(' '.join(out))\n"
        ),
        test_cases=(
            _TC(
                "4\n1 100 3001 3002",
                "1 2 3 3",
                False,
                False,
                "At 3002, timestamp 1 expires leaving 3.",
            ),
            _TC(
                "3\n0 3000 3001",
                "1 2 2",
                False,
                True,
                "Exact boundary t - 3000 = 0 stays included at t=3000.",
            ),
            _TC("1\n500", "1", True, True),
            _TC("4\n10 4000 8000 12000", "1 1 1 1", True, False),
            _TC("5\n1 2 3 4 5", "1 2 3 4 5", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="circular-gas-route",
        title="Circular Telemetry Relay Start",
        difficulty="medium",
        primary_topic_slug="queues",
        topic_tags=("queues", "greedy", "arrays"),
        statement_md=(
            "A circular ring of `n` relay nodes supplies `gain[i]` energy at node `i` and costs "
            "`cost[i]` to reach `(i + 1) % n`. Find the smallest starting index allowing a full "
            "clockwise loop without negative energy, or `-1` if impossible."
        ),
        input_format_md=(
            "Line 1: `n`. Line 2: `n` integers (`gain`). Line 3: `n` integers (`cost`)."
        ),
        output_format_md="Smallest valid start index, or `-1`.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "If sum(gain) < sum(cost), no full cycle can succeed.",
            "If starting at s fails at station k (tank < 0), NO station in [s..k] can pass k.",
            "Wait: why smallest start? Check sum(gain) >= sum(cost) first, then "
            "restart start = k+1.",
            "Wait: verify if unique start vs smallest start differs? Wait: reset "
            "only once forward greedily picks earliest valid wrap candidate!",
            "Check starting candidate by scanning twice or tracking net_total + current_tank.",
        ),
        editorial_md=(
            "If total net gain >= 0, resetting candidate after tank < 0 finds valid start."
        ),
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n = toks[0]\n"
            "g, c = toks[1:1 + n], toks[1 + n:1 + 2 * n]\n"
            "tot = tank = start = 0\n"
            "for i in range(n):\n"
            "    diff = g[i] - c[i]\n"
            "    tot += diff\n"
            "    tank += diff\n"
            "    if tank < 0:\n"
            "        start = i + 1\n"
            "        tank = 0\n"
            "print(start if tot >= 0 else -1)\n"
        ),
        test_cases=(
            _TC(
                "5\n1 2 3 4 5\n3 4 5 1 2",
                "3",
                False,
                False,
                "Starting at node 3 finishes loop cleanly.",
            ),
            _TC("3\n2 3 4\n3 4 3", "-1", False, False, "Total gain 9 < total cost 10."),
            _TC("1\n5\n5", "0", True, True),
            _TC("1\n2\n3", "-1", True, True),
            _TC("4\n5 1 2 3\n4 4 1 2", "2", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="sliding-window-deque-max",
        title="Monotonic Deque Window Peak",
        difficulty="hard",
        primary_topic_slug="queues",
        topic_tags=("queues", "sliding_window"),
        statement_md=(
            "Given an integer array `a[0..n-1]` and window width `k`, compute the maximum element "
            "inside every contiguous window `a[i..i+k-1]` in linear `O(n)` time."
        ),
        input_format_md="Line 1: `n k`. Line 2: `n` integers.",
        output_format_md="Space-separated `n - k + 1` maximums.",
        constraints_md="`1 <= k <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(k)",
        hints=(
            "A heap takes O(n log n); a monotonic deque solves it in O(n).",
            "Store indices in decreasing order of their array values inside a deque.",
            "Evict front index when it leaves `[i - k + 1, i]`.",
            "Evict back indices whose values are `<= a[i]` before appending `i`.",
            "Output `a[dq[0]]` once `i >= k - 1`.",
        ),
        editorial_md=(
            "Decreasing index deque guarantees window maximum stays at front in O(1) amortized."
        ),
        python_solution=(
            "import sys\n"
            "from collections import deque\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, k = toks[0], toks[1]\n"
            "a = toks[2:2 + n]\n"
            "dq, out = deque(), []\n"
            "for i, x in enumerate(a):\n"
            "    if dq and dq[0] <= i - k:\n"
            "        dq.popleft()\n"
            "    while dq and a[dq[-1]] <= x:\n"
            "        dq.pop()\n"
            "    dq.append(i)\n"
            "    if i >= k - 1:\n"
            "        out.append(str(a[dq[0]]))\n"
            "print(' '.join(out))\n"
        ),
        test_cases=(
            _TC(
                "8 3\n1 3 -1 -3 5 3 6 7",
                "3 3 5 5 6 7",
                False,
                False,
                "Maximums for each 3-element window.",
            ),
            _TC("3 1\n9 -2 4", "9 -2 4", False, True, "Window k=1 prints array unchanged."),
            _TC("4 4\n5 2 8 1", "8", True, True),
            _TC("5 2\n5 4 3 2 1", "5 4 3 2", True, False),
            _TC("1 1\n-3", "-3", True, True),
        ),
    ),
)
