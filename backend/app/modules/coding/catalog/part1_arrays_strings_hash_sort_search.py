"""Original coding problems — Part 1: Arrays, Strings, Hash Maps, Sorting & Searching (15)."""

from __future__ import annotations

from app.modules.coding.catalog.types import ProblemSeedSpec, TestCaseSeed

_TC = TestCaseSeed

PART1_PROBLEMS: tuple[ProblemSeedSpec, ...] = (
    # --- 1. ARRAYS (Easy, Medium, Hard) ---
    ProblemSeedSpec(
        slug="equilibrium-energy-pivot",
        title="Equilibrium Energy Pivot",
        difficulty="easy",
        primary_topic_slug="arrays",
        topic_tags=("arrays", "prefix_sums"),
        statement_md=(
            "Given daily sensor energy deltas `a[0..n-1]`, find the smallest index `i` where "
            "the sum strictly to its left equals the sum strictly to its right. "
            "Return `-1` if none."
        ),
        input_format_md="Line 1: integer `n`. Line 2: `n` space-separated integers.",
        output_format_md="Single integer pivot index, or `-1`.",
        constraints_md="`1 <= n <= 10^5`, `-10^4 <= a[i] <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "Total array sum relates the left sum and right sum at any index.",
            "Right sum equals total_sum - left_sum - a[i].",
            "Track a running left_sum while scanning indices from 0 to n - 1.",
            "Return index i as soon as left_sum * 2 + a[i] == total_sum.",
            "Compute total = sum(nums); loop i, x in enumerate(nums), check 2*left + x == total.",
        ),
        editorial_md="Maintain running left sum in O(1) space; first match is leftmost.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "nums = toks[1:]\n"
            "tot, left, ans = sum(nums), 0, -1\n"
            "for i, v in enumerate(nums):\n"
            "    if 2 * left + v == tot:\n"
            "        ans = i\n"
            "        break\n"
            "    left += v\n"
            "print(ans)\n"
        ),
        test_cases=(
            _TC("6\n1 7 3 6 5 6", "3", False, False, "Left sum 11 equals right sum 11."),
            _TC("3\n2 1 -1", "0", False, True, "Left sum is 0 and right sum is 1+(-1)=0."),
            _TC("1\n42", "0", True, True),
            _TC("3\n1 2 3", "-1", True, False),
            _TC("5\n-1 -1 0 -1 -1", "2", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="rotate-telemetry-buffer",
        title="Rotate Telemetry Ring Buffer",
        difficulty="medium",
        primary_topic_slug="arrays",
        topic_tags=("arrays", "two_pointers"),
        statement_md=(
            "A circular telemetry log stores `n` readings. Rotate the readings right by `k` steps "
            "using reversal logic so elements wrap cleanly around the end."
        ),
        input_format_md="Line 1: `n k`. Line 2: `n` integers.",
        output_format_md="Space-separated `n` integers after right rotation.",
        constraints_md="`1 <= n <= 10^5`, `0 <= k <= 10^9`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1) extra in-place",
        hints=(
            "Rotating right by k is identical to rotating by k mod n.",
            "Three array reversals produce a cyclic shift without extra buffer.",
            "Reverse whole array, then reverse [0..k-1], then reverse [k..n-1].",
            "Remember k %= n first to handle k > n and n = 1.",
            "rev(0, n-1); rev(0, k-1); rev(k, n-1) mutates in-place in O(n) time.",
        ),
        editorial_md="Reduce k modulo n, reverse the full slice, then reverse prefix and suffix.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, k = toks[0], toks[1] % toks[0]\n"
            "a = toks[2:2 + n]\n"
            "if k:\n"
            "    a = a[-k:] + a[:-k]\n"
            "print(' '.join(map(str, a)))\n"
        ),
        test_cases=(
            _TC(
                "5 2\n10 20 30 40 50",
                "40 50 10 20 30",
                False,
                False,
                "Last 2 readings move to front.",
            ),
            _TC("4 4\n1 2 3 4", "1 2 3 4", False, True, "Full cycle k == n keeps original order."),
            _TC("1 99\n7", "7", True, True),
            _TC("6 0\n9 8 7 6 5 4", "9 8 7 6 5 4", True, True),
            _TC("3 5\n1 2 3", "2 3 1", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="circular-max-load-window",
        title="Circular Server Load Peak",
        difficulty="hard",
        primary_topic_slug="arrays",
        topic_tags=("arrays", "dp", "prefix_sums"),
        statement_md=(
            "You monitor a circular cluster log of `n` consecutive minute load "
            "adjustments `a[0..n-1]`. "
            "Find the maximum possible sum of a non-empty contiguous segment where wrapping from "
            "`n-1` back to `0` is allowed at most once."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` integers.",
        output_format_md="Maximum circular subarray sum.",
        constraints_md="`1 <= n <= 10^5`, `-10^4 <= a[i] <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1)",
        hints=(
            "A circular subarray either stays inside [0..n-1] or wraps around the boundary.",
            "Wrapping sum equals total_sum minus a non-wrapping contiguous subarray in the middle.",
            "Compute both max_kadane and min_kadane in one linear scan.",
            "Handle the all-negative edge case: if max_kadane < 0, do not pick "
            "empty middle complement.",
            "Return max_kadane if max_kadane < 0 else max(max_kadane, total - min_kadane).",
        ),
        editorial_md="Compare linear Kadane maximum against total_sum - Kadane minimum.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "nums = toks[1:]\n"
            "cur_max = best_max = cur_min = best_min = nums[0]\n"
            "tot = nums[0]\n"
            "for x in nums[1:]:\n"
            "    tot += x\n"
            "    cur_max = max(x, cur_max + x)\n"
            "    best_max = max(best_max, cur_max)\n"
            "    cur_min = min(x, cur_min + x)\n"
            "    best_min = min(best_min, cur_min)\n"
            "print(best_max if best_max < 0 else max(best_max, tot - best_min))\n"
        ),
        test_cases=(
            _TC("3\n5 -3 5", "10", False, False, "Wrapping segment [5, 5] sums to 10."),
            _TC(
                "3\n-3 -2 -3",
                "-2",
                False,
                True,
                "All negative values must select single least-negative element.",
            ),
            _TC("4\n1 -2 3 -2", "3", True, False),
            _TC("1\n-9", "-9", True, True),
            _TC("5\n4 -1 2 -1 4", "9", True, False),
        ),
    ),
    # --- 2. STRINGS ---
    ProblemSeedSpec(
        slug="clean-slug-anagram-pair",
        title="Clean Log Tag Anagram Check",
        difficulty="easy",
        primary_topic_slug="strings",
        topic_tags=("strings", "hash_maps"),
        statement_md=(
            "Given two tag strings on separate lines, ignore non-alphanumeric characters and case, "
            "and output `YES` if both cleaned strings are anagrams of each other, else `NO`."
        ),
        input_format_md="Line 1: string `s`. Line 2: string `t`.",
        output_format_md="`YES` or `NO`.",
        constraints_md="`1 <= len(s), len(t) <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(1) charset (36 chars)",
        hints=(
            "Normalize case and strip punctuation/spaces first.",
            "Anagrams have identical frequency counts for every alphanumeric symbol.",
            "Use a Counter/dictionary incrementing for s and decrementing for t.",
            "Wait: compare cleaned length first or check all counts equal zero.",
            "Filter c.lower() for c in str if c.isalnum(); return YES if Counter(a) == Counter(b).",
        ),
        editorial_md="Filter alphanumeric lowercase chars cleanly and compare frequency maps.",
        python_solution=(
            "import sys\n"
            "from collections import Counter\n"
            "lines = sys.stdin.read().splitlines()\n"
            "a = [c.lower() for c in lines[0] if c.isalnum()]\n"
            "b = [c.lower() for c in lines[1] if c.isalnum()]\n"
            "print('YES' if Counter(a) == Counter(b) else 'NO')\n"
        ),
        test_cases=(
            _TC(
                "Api-Key v2\nV2 Key Api!",
                "YES",
                False,
                False,
                "Alphanumerics match: a,i,k,p,e,y,v,2.",
            ),
            _TC("Cloud\nCoulds", "NO", False, False, "Extra 's' breaks frequency parity."),
            _TC("---\n!!!", "YES", True, True),
            _TC("A1b2\nb2A1", "YES", True, False),
            _TC("aaab\naabb", "NO", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="run-length-codec-decoder",
        title="Nested Packet Multiplier Decoder",
        difficulty="medium",
        primary_topic_slug="strings",
        topic_tags=("strings", "stacks"),
        statement_md=(
            "Decode a compressed command string containing nested segments formatted as "
            "`k[segment]` where `k` (`1 <= k <= 100`) repeats the decoded `segment` `k` times."
        ),
        input_format_md="Single line encoded string `s`.",
        output_format_md="Decoded expanded string.",
        constraints_md="Decoded length <= `10^5`.",
        expected_time_complexity="O(output_length)",
        expected_space_complexity="O(depth + output_length)",
        hints=(
            "Brackets can nest inside one another, requiring LIFO context saving.",
            "Push current string and accumulated multiplier count when seeing '['.",
            "Pop previous string and count on ']', appending current * count to previous.",
            "Accumulate multi-digit numbers cleanly: k = k * 10 + int(ch).",
            "Maintain stack of (prev_str, repeat_k) pairs.",
        ),
        editorial_md=(
            "Single-pass stack tracks outer string prefix and multiplier across '[' and ']'."
        ),
        python_solution=(
            "import sys\n"
            "s = sys.stdin.read().strip()\n"
            "st, cur, num = [], [], 0\n"
            "for ch in s:\n"
            "    if ch.isdigit():\n"
            "        num = num * 10 + int(ch)\n"
            "    elif ch == '[':\n"
            "        st.append((''.join(cur), num))\n"
            "        cur, num = [], 0\n"
            "    elif ch == ']':\n"
            "        prev, k = st.pop()\n"
            "        cur = [prev + ''.join(cur) * k]\n"
            "    else:\n"
            "        cur.append(ch)\n"
            "print(''.join(cur))\n"
        ),
        test_cases=(
            _TC("3[a]2[bc]", "aaabcbc", False, False, "Expands a three times then bc twice."),
            _TC("2[x2[y]]", "xyyxyy", False, False, "Inner y doubles to yy, outer doubles xyy."),
            _TC("10[z]", "zzzzzzzzzz", True, True),
            _TC("abc", "abc", True, True),
            _TC("1[a]3[2[b]c]", "abbcbbcbbc", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="palindromic-cuts-partition",
        title="Minimum Palindrome Frame Cuts",
        difficulty="hard",
        primary_topic_slug="strings",
        topic_tags=("strings", "dp"),
        statement_md=(
            "Partition a telemetry identifier string `s` into contiguous palindromic substrings. "
            "Return the minimum number of cuts needed so every part reads the same backward."
        ),
        input_format_md="Single line lowercase string `s`.",
        output_format_md="Minimum integer number of cuts.",
        constraints_md="`1 <= len(s) <= 1500`.",
        expected_time_complexity="O(n^2)",
        expected_space_complexity="O(n^2) or O(n)",
        hints=(
            "If s itself is already a palindrome, 0 cuts are needed.",
            "Try expanding around every palindrome center rather than re-checking substrings.",
            "Let dp[i] be minimum cuts for prefix s[0..i]. Initialize dp[i] = i.",
            "Whenever s[l..r] is palindrome, dp[r] = min(dp[r], 0 if l == 0 else dp[l-1] + 1).",
            "Expand both odd (i, i) and even (i, i+1) centers updating dp[r] cleanly in O(n^2).",
        ),
        editorial_md="Center-expansion updates min-cut DP in O(n^2) time and O(n) space.",
        python_solution=(
            "import sys\n"
            "s = sys.stdin.read().strip()\n"
            "n = len(s)\n"
            "dp = list(range(n))\n"
            "for mid in range(n):\n"
            "    for l, r in ((mid, mid), (mid, mid + 1)):\n"
            "        while l >= 0 and r < n and s[l] == s[r]:\n"
            "            dp[r] = 0 if l == 0 else min(dp[r], dp[l - 1] + 1)\n"
            "            l -= 1\n"
            "            r += 1\n"
            "print(dp[-1])\n"
        ),
        test_cases=(
            _TC("aab", "1", False, False, "Split into 'aa' and 'b' using 1 cut."),
            _TC("racecar", "0", False, True, "Already palindromic: 0 cuts."),
            _TC("a", "0", True, True),
            _TC("abcd", "3", True, False),
            _TC("ababbbabbababa", "3", True, False),
        ),
    ),
    # --- 3. HASH MAPS ---
    ProblemSeedSpec(
        slug="complement-latency-pair",
        title="Target Latency Pair Lookup",
        difficulty="easy",
        primary_topic_slug="hash_maps",
        topic_tags=("hash_maps", "arrays"),
        statement_md=(
            "Given `n` request durations `d[0..n-1]` and target sum `T`, find distinct indices "
            "`i < j` such that `d[i] + d[j] == T`. Output the lexicographically smallest `(i, j)` "
            "or `-1 -1` if impossible."
        ),
        input_format_md="Line 1: `n T`. Line 2: `n` integers.",
        output_format_md="Two space-separated indices `i j` (smallest pair) or `-1 -1`.",
        constraints_md="`2 <= n <= 10^5`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(n)",
        hints=(
            "For each element at index j, we only need to check if T - d[j] appeared earlier.",
            "Store value -> earliest index in a hash map to guarantee smallest indices.",
            "Wait: checking best pair across full array avoids missing an "
            "earlier i when multiple pairs exist.",
            "Keep seen[val] = earliest index; update best = min(best, (seen[need], j)).",
            "Track best = None; store first occurrence via seen.setdefault(x, j).",
        ),
        editorial_md="Store earliest occurrence per value; track minimum (i, j) pair cleanly.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, t = toks[0], toks[1]\n"
            "arr = toks[2:2 + n]\n"
            "seen, best = {}, None\n"
            "for j, x in enumerate(arr):\n"
            "    need = t - x\n"
            "    if need in seen:\n"
            "        cand = (seen[need], j)\n"
            "        if best is None or cand < best:\n"
            "            best = cand\n"
            "    seen.setdefault(x, j)\n"
            "print(f'{best[0]} {best[1]}' if best else '-1 -1')\n"
        ),
        test_cases=(
            _TC("4 9\n2 7 11 15", "0 1", False, False, "arr[0] + arr[1] = 2 + 7 = 9."),
            _TC(
                "4 6\n3 2 4 3",
                "0 3",
                False,
                True,
                "Pairs (0,3) -> (3,3) and (1,2) -> (2,4); (0,3) has smaller first index.",
            ),
            _TC("3 10\n1 2 3", "-1 -1", True, True),
            _TC("4 0\n-3 4 3 90", "0 2", True, False),
            _TC("2 6\n3 3", "0 1", True, True),
        ),
    ),
    ProblemSeedSpec(
        slug="group-signature-keys",
        title="Canonical Signature Buckets",
        difficulty="medium",
        primary_topic_slug="hash_maps",
        topic_tags=("hash_maps", "strings", "sorting"),
        statement_md=(
            "Group `n` API parameter names into equivalence classes where two names share a bucket "
            "if they use identical lowercase letters with identical counts. "
            "Print each bucket sorted "
            "alphabetically on its own line, ordered by each bucket's smallest element."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` space-separated lowercase words.",
        output_format_md="One sorted bucket per line, ordered by first word.",
        constraints_md="`1 <= n <= 10^4`, word length `<= 40`.",
        expected_time_complexity="O(n * k log k)",
        expected_space_complexity="O(n * k)",
        hints=(
            "Sort characters of each word (or build a 26-int count tuple) as a hashable signature.",
            "Map signature -> list of words.",
            "Sort words inside each group, then sort groups by group[0].",
            "Deduplication is NOT requested; preserve duplicates if present in input.",
            "Defaultdict(list) keyed by tuple(sorted(w)), sort groups and lines.",
        ),
        editorial_md="Canonical sorted-character key groups equivalent tokens in O(n * k log k).",
        python_solution=(
            "import sys\n"
            "from collections import defaultdict\n"
            "toks = sys.stdin.read().split()\n"
            "words = toks[1:]\n"
            "groups = defaultdict(list)\n"
            "for w in words:\n"
            "    groups[''.join(sorted(w))].append(w)\n"
            "rows = sorted([sorted(g) for g in groups.values()], key=lambda r: r[0])\n"
            "print('\\n'.join(' '.join(r) for r in rows))\n"
        ),
        test_cases=(
            _TC(
                "5\ncode doec rat tar art",
                "art rat tar\ncode doec",
                False,
                False,
                "'art' sorts before 'code'.",
            ),
            _TC("2\na b", "a\nb", False, False, "Distinct letters form separate buckets."),
            _TC("1\nsolo", "solo", True, True),
            _TC("3\nab ba ab", "ab ab ba", True, True),
            _TC("4\nstop tops spot opts", "opts spot stop tops", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="subarray-sum-count-map",
        title="Exact Sum Signal Windows",
        difficulty="hard",
        primary_topic_slug="hash_maps",
        topic_tags=("hash_maps", "prefix_sums"),
        statement_md=(
            "Count the total number of contiguous subarrays inside `a[0..n-1]` (which may include "
            "negative numbers and zeros) whose sum equals exact integer `K`."
        ),
        input_format_md="Line 1: `n K`. Line 2: `n` integers.",
        output_format_md="Single integer count of matching subarrays.",
        constraints_md="`1 <= n <= 10^5`, `-10^4 <= a[i] <= 10^4`.",
        expected_time_complexity="O(n)",
        expected_space_complexity="O(n)",
        hints=(
            "Negative values break monotonic two-pointer shrinking.",
            "Express subarray sum(l..r) as prefix[r] - prefix[l - 1].",
            "At step r, count how many previous prefix sums equal current_prefix - K.",
            "Initialize freq = {0: 1} before scanning index 0 so zero-based "
            "prefixes count cleanly.",
            "ans += freq.get(pref - K, 0); freq[pref] = freq.get(pref, 0) + 1.",
        ),
        editorial_md="Prefix sum frequency map counts exact sum intervals in linear time.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, k = toks[0], toks[1]\n"
            "freq, pref, ans = {0: 1}, 0, 0\n"
            "for x in toks[2:2 + n]:\n"
            "    pref += x\n"
            "    ans += freq.get(pref - k, 0)\n"
            "    freq[pref] = freq.get(pref, 0) + 1\n"
            "print(ans)\n"
        ),
        test_cases=(
            _TC("3 2\n1 1 1", "2", False, False, "Subarrays [0..1] and [1..2] sum to 2."),
            _TC(
                "4 0\n1 -1 1 -1",
                "4",
                False,
                False,
                "[1,-1], [-1,1], [1,-1], and full array all sum to 0.",
            ),
            _TC("1 0\n0", "1", True, True),
            _TC("3 5\n1 2 3", "1", True, False),
            _TC("4 3\n3 0 0 0", "4", True, True),
        ),
    ),
    # --- 4. SORTING ---
    ProblemSeedSpec(
        slug="merge-maintenance-windows",
        title="Merge Overlapping Maintenance Windows",
        difficulty="easy",
        primary_topic_slug="sorting",
        topic_tags=("sorting", "intervals", "arrays"),
        statement_md=(
            "Given `n` inclusive downtime windows `[s_i, e_i]`, merge all overlapping or touching "
            "windows (`next.start <= cur.end`) and output the merged windows sorted by start time."
        ),
        input_format_md="Line 1: `n`. Next `n` lines: `start end`.",
        output_format_md="Merged intervals, one `start end` per line.",
        constraints_md="`1 <= n <= 10^4`, `0 <= s_i <= e_i <= 10^9`.",
        expected_time_complexity="O(n log n)",
        expected_space_complexity="O(n)",
        hints=(
            "Sorting intervals by start time puts potential overlaps adjacent.",
            "Compare each start against the end of the last merged interval.",
            "If s <= merged[-1][1], extend merged[-1][1] = max(merged[-1][1], e).",
            "Otherwise append a new interval [s, e].",
            "Sort by (s, e) then merge sequentially in O(n).",
        ),
        editorial_md="Sort by start coordinate, then coalesce overlapping intervals in one scan.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n = toks[0]\n"
            "iv = sorted((toks[1 + 2 * i], toks[2 + 2 * i]) for i in range(n))\n"
            "res = []\n"
            "for s, e in iv:\n"
            "    if not res or s > res[-1][1]:\n"
            "        res.append([s, e])\n"
            "    else:\n"
            "        res[-1][1] = max(res[-1][1], e)\n"
            "print('\\n'.join(f'{a} {b}' for a, b in res))\n"
        ),
        test_cases=(
            _TC(
                "4\n1 3\n2 6\n8 10\n15 18",
                "1 6\n8 10\n15 18",
                False,
                False,
                "[1,3] & [2,6] merge to [1,6].",
            ),
            _TC("2\n1 4\n4 5", "1 5", False, True, "Touching endpoint 4 merges into [1,5]."),
            _TC("1\n5 5", "5 5", True, True),
            _TC("3\n6 8\n1 9\n2 4", "1 9", True, False),
            _TC("2\n10 12\n1 3", "1 3\n10 12", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="largest-concatenated-badge",
        title="Largest Concatenated Release ID",
        difficulty="medium",
        primary_topic_slug="sorting",
        topic_tags=("sorting", "strings", "greedy"),
        statement_md=(
            "Given `n` non-negative integers representing build numbers, arrange "
            "them into an order "
            "such that concatenating their decimal digits produces the largest possible integer."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` non-negative integers.",
        output_format_md="Largest decimal string without leading zeros (unless `" + "0" + "`).",
        constraints_md="`1 <= n <= 10^4`, `0 <= a[i] <= 10^9`.",
        expected_time_complexity="O(n log n * k)",
        expected_space_complexity="O(n * k)",
        hints=(
            "Numeric value alone is wrong: 9 comes before 34 because '934' > '349'.",
            "Define pairwise comparison between strings a and b using (a + b) vs (b + a).",
            "Prove transitivity holds on concatenated decimal strings.",
            "Handle the all-zeros edge case (e.g. '0 0' -> '0', not '00').",
            "Use functools.cmp_to_key comparing b+a vs a+b, then return '0' if res[0] == '0'.",
        ),
        editorial_md="Custom comparator orders strings a before b iff a+b > b+a; strip zero edge.",
        python_solution=(
            "import sys\n"
            "from functools import cmp_to_key\n"
            "toks = sys.stdin.read().split()[1:]\n"
            "def cmp(a: str, b: str) -> int:\n"
            "    return -1 if a + b > b + a else (1 if a + b < b + a else 0)\n"
            "res = ''.join(sorted(toks, key=cmp_to_key(cmp)))\n"
            "print('0' if res.startswith('0') else res)\n"
        ),
        test_cases=(
            _TC("5\n3 30 34 5 9", "9534330", False, False, "9 > 5 > 34 > 3 > 30 produces 9534330."),
            _TC("2\n0 0", "0", False, True, "Multiple zeros collapse to single 0."),
            _TC("2\n10 2", "210", True, False),
            _TC("1\n0", "0", True, True),
            _TC("3\n121 12 9", "912121", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="count-out-of-order-inversions",
        title="Deployment Order Inversions",
        difficulty="hard",
        primary_topic_slug="sorting",
        topic_tags=("sorting", "recursion"),
        statement_md=(
            "Given an array `a[0..n-1]` of integer timestamps, count the number of inversion pairs "
            "`(i, j)` with `i < j` and `a[i] > a[j]`."
        ),
        input_format_md="Line 1: `n`. Line 2: `n` integers.",
        output_format_md="Total inversion count.",
        constraints_md="`1 <= n <= 10^5`, `-10^9 <= a[i] <= 10^9`.",
        expected_time_complexity="O(n log n)",
        expected_space_complexity="O(n)",
        hints=(
            "Brute force O(n^2) exceeds limits for n = 10^5.",
            "Split the array into left and right sorted halves via merge sort.",
            "Whenever right[j] < left[i], every remaining element left[i..mid] exceeds right[j].",
            "Add (len(left) - i) to the total count during each right-take step.",
            "Implement iterative/recursive merge sort returning (sorted_arr, inversion_count).",
        ),
        editorial_md=(
            "Augment merge sort to sum len(left) - i whenever an element from right is merged."
        ),
        python_solution=(
            "import sys\n"
            "arr = list(map(int, sys.stdin.read().split()))[1:]\n"
            "def ms(a: list[int]) -> tuple[list[int], int]:\n"
            "    if len(a) <= 1:\n"
            "        return a, 0\n"
            "    mid = len(a) // 2\n"
            "    l, cl = ms(a[:mid])\n"
            "    r, cr = ms(a[mid:])\n"
            "    merged, i, j, cnt = [], 0, 0, cl + cr\n"
            "    while i < len(l) and j < len(r):\n"
            "        if l[i] <= r[j]:\n"
            "            merged.append(l[i])\n"
            "            i += 1\n"
            "        else:\n"
            "            merged.append(r[j])\n"
            "            cnt += len(l) - i\n"
            "            j += 1\n"
            "    merged.extend(l[i:])\n"
            "    merged.extend(r[j:])\n"
            "    return merged, cnt\n"
            "print(ms(arr)[1])\n"
        ),
        test_cases=(
            _TC("5\n2 4 1 3 5", "3", False, False, "Inversions: (2,1), (4,1), (4,3)."),
            _TC("4\n4 3 2 1", "6", False, True, "Reverse sorted has n*(n-1)/2 = 6 inversions."),
            _TC("4\n1 2 2 3", "0", True, True),
            _TC("1\n99", "0", True, True),
            _TC("5\n5 1 4 2 3", "6", True, False),
        ),
    ),
    # --- 5. SEARCHING ---
    ProblemSeedSpec(
        slug="lower-upper-bound-locator",
        title="First & Last Target Occurrence",
        difficulty="easy",
        primary_topic_slug="searching",
        topic_tags=("searching", "arrays"),
        statement_md=(
            "Given a sorted non-decreasing integer array `a[0..n-1]` and query value `T`, output "
            "the 0-based first and last index of `T` separated by a space, or `-1 -1` if absent."
        ),
        input_format_md="Line 1: `n T`. Line 2: `n` sorted integers.",
        output_format_md="Two integers `first last`, or `-1 -1`.",
        constraints_md="`1 <= n <= 10^5`.",
        expected_time_complexity="O(log n)",
        expected_space_complexity="O(1)",
        hints=(
            "Run two separate binary searches rather than scanning linearly around a hit.",
            "Lower bound finds smallest idx with a[idx] >= T.",
            "Upper bound - 1 finds largest idx with a[idx] <= T.",
            "Verify a[first] == T before printing.",
            "Use bisect_left(a, T) and bisect_right(a, T) - 1 cleanly.",
        ),
        editorial_md="Two binary searches isolate left boundary and right boundary in O(log n).",
        python_solution=(
            "import sys\n"
            "from bisect import bisect_left, bisect_right\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, t = toks[0], toks[1]\n"
            "a = toks[2:2 + n]\n"
            "l = bisect_left(a, t)\n"
            "r = bisect_right(a, t) - 1\n"
            "print(f'{l} {r}' if l < n and a[l] == t else '-1 -1')\n"
        ),
        test_cases=(
            _TC("6 8\n5 7 7 8 8 10", "3 4", False, False, "8 appears at indices 3 and 4."),
            _TC("6 6\n5 7 7 8 8 10", "-1 -1", False, False, "6 is missing."),
            _TC("1 5\n5", "0 0", True, True),
            _TC("4 2\n2 2 2 2", "0 3", True, True),
            _TC("5 1\n1 3 5 7 9", "0 0", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="rotated-snapshot-search",
        title="Search Rotated Ring Index",
        difficulty="medium",
        primary_topic_slug="searching",
        topic_tags=("searching", "arrays"),
        statement_md=(
            "An originally ascending array of `n` distinct integers was rotated "
            "at an unknown pivot. "
            "Find the 0-based index of target `T` in `O(log n)`, or return `-1` if missing."
        ),
        input_format_md="Line 1: `n T`. Line 2: `n` distinct integers.",
        output_format_md="Index of `T`, or `-1`.",
        constraints_md="`1 <= n <= 10^5`, all elements distinct.",
        expected_time_complexity="O(log n)",
        expected_space_complexity="O(1)",
        hints=(
            "At any midpoint mid, at least one half [lo..mid] or [mid..hi] is strictly sorted.",
            "Compare a[lo] <= a[mid] to detect which side is sorted.",
            "Check if target lies within the sorted half's endpoints [lo, mid] or [mid, hi].",
            "Discard the sorted half if T is outside it; otherwise restrict bounds into it.",
            "Loop while lo <= hi updating lo or hi by mid +/- 1.",
        ),
        editorial_md=(
            "Invariant: one half around mid is always sorted, allowing O(log n) narrowing."
        ),
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, t = toks[0], toks[1]\n"
            "a = toks[2:2 + n]\n"
            "lo, hi, ans = 0, n - 1, -1\n"
            "while lo <= hi:\n"
            "    mid = (lo + hi) // 2\n"
            "    if a[mid] == t:\n"
            "        ans = mid\n"
            "        break\n"
            "    if a[lo] <= a[mid]:\n"
            "        if a[lo] <= t < a[mid]:\n"
            "            hi = mid - 1\n"
            "        else:\n"
            "            lo = mid + 1\n"
            "    else:\n"
            "        if a[mid] < t <= a[hi]:\n"
            "            lo = mid + 1\n"
            "        else:\n"
            "            hi = mid - 1\n"
            "print(ans)\n"
        ),
        test_cases=(
            _TC("7 0\n4 5 6 7 0 1 2", "4", False, False, "0 sits at index 4."),
            _TC("7 3\n4 5 6 7 0 1 2", "-1", False, False, "3 is absent."),
            _TC("1 5\n5", "0", True, True),
            _TC("2 1\n3 1", "1", True, True),
            _TC("5 10\n2 4 6 8 10", "4", True, False),
        ),
    ),
    ProblemSeedSpec(
        slug="allocate-worker-shards-min-cap",
        title="Minimum Worker Batch Capacity",
        difficulty="hard",
        primary_topic_slug="searching",
        topic_tags=("searching", "greedy", "arrays"),
        statement_md=(
            "Given `n` sequential tasks with weights `w[0..n-1]` that must "
            "execute in order over at "
            "most `D` consecutive days, find the minimum per-day capacity needed "
            "so all tasks finish "
            "within `D` days."
        ),
        input_format_md="Line 1: `n D`. Line 2: `n` positive integer weights.",
        output_format_md="Minimum feasible daily capacity.",
        constraints_md="`1 <= D <= n <= 10^5`, `1 <= w[i] <= 10^4`.",
        expected_time_complexity="O(n log(sum(w)))",
        expected_space_complexity="O(1)",
        hints=(
            "Feasibility is monotonic: if capacity C works, any C' > C also works.",
            "Lower bound lo = max(w); upper bound hi = sum(w).",
            "Write greedy can_fit(cap) counting days needed to pack w in order.",
            "Binary search over [lo, hi] for the smallest C where can_fit(C) <= D.",
            "Mid = (lo + hi) // 2; if days <= D: hi = mid else: lo = mid + 1.",
        ),
        editorial_md="Binary search on capacity answer space [max(w), sum(w)] with greedy check.",
        python_solution=(
            "import sys\n"
            "toks = list(map(int, sys.stdin.read().split()))\n"
            "n, d = toks[0], toks[1]\n"
            "w = toks[2:2 + n]\n"
            "lo, hi = max(w), sum(w)\n"
            "def days_needed(cap: int) -> int:\n"
            "    days, cur = 1, 0\n"
            "    for x in w:\n"
            "        if cur + x > cap:\n"
            "            days += 1\n"
            "            cur = x\n"
            "        else:\n"
            "            cur += x\n"
            "    return days\n"
            "while lo < hi:\n"
            "    mid = (lo + hi) // 2\n"
            "    if days_needed(mid) <= d:\n"
            "        hi = mid\n"
            "    else:\n"
            "        lo = mid + 1\n"
            "print(lo)\n"
        ),
        test_cases=(
            _TC("5 2\n7 2 5 10 8", "18", False, False, "[7,2,5]=14 and [10,8]=18 fit in 2 days."),
            _TC(
                "10 5\n1 2 3 4 5 6 7 8 9 10",
                "15",
                False,
                False,
                "Capacity 15 splits across 5 days cleanly.",
            ),
            _TC("3 3\n4 9 2", "9", True, True),
            _TC("4 1\n3 4 5 6", "18", True, True),
            _TC("5 3\n1 4 4 2 3", "5", True, False),
        ),
    ),
)
