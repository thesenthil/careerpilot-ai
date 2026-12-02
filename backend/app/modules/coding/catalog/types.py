"""Shared catalog structures, 21 topic definitions, and 6-language starter templates."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TopicSeedSpec:
    slug: str
    name: str
    category: str
    sort_order: int
    description: str


@dataclass(frozen=True)
class TestCaseSeed:
    input_data: str
    expected_output: str
    is_hidden: bool = True
    is_edge_case: bool = False
    explanation: str = ""


@dataclass(frozen=True)
class ProblemSeedSpec:
    slug: str
    title: str
    difficulty: str
    primary_topic_slug: str
    topic_tags: tuple[str, ...]
    statement_md: str
    input_format_md: str
    output_format_md: str
    constraints_md: str
    expected_time_complexity: str
    expected_space_complexity: str
    hints: tuple[str, str, str, str, str]
    editorial_md: str
    python_solution: str
    test_cases: tuple[TestCaseSeed, ...]
    output_compare_mode: str = "normalized_whitespace"
    float_tolerance: float = 1e-6
    custom_starters: dict[str, str] = field(default_factory=dict)


TOPIC_SPECS: tuple[TopicSeedSpec, ...] = (
    TopicSeedSpec(
        "arrays", "Arrays", "data_structures", 1, "Contiguous sequence transforms & scans"
    ),
    TopicSeedSpec(
        "strings", "Strings", "data_structures", 2, "Text parsing, frequency, and pattern logic"
    ),
    TopicSeedSpec(
        "hash_maps", "Hash Maps", "data_structures", 3, "O(1) average lookup sets and dictionaries"
    ),
    TopicSeedSpec(
        "sorting", "Sorting", "algorithms", 4, "Ordering keys, intervals, and custom comparators"
    ),
    TopicSeedSpec(
        "searching", "Searching", "algorithms", 5, "Binary search on indices and answer spaces"
    ),
    TopicSeedSpec(
        "two_pointers", "Two Pointers", "algorithms", 6, "Converging and directional index pairs"
    ),
    TopicSeedSpec(
        "sliding_window",
        "Sliding Window",
        "algorithms",
        7,
        "Dynamic and fixed contiguous subarrays",
    ),
    TopicSeedSpec(
        "prefix_sums", "Prefix Sums", "algorithms", 8, "Cumulative sums & difference arrays"
    ),
    TopicSeedSpec(
        "linked_lists",
        "Linked Lists",
        "data_structures",
        9,
        "Sequential node chains & pointer rewiring",
    ),
    TopicSeedSpec(
        "stacks", "Stacks", "data_structures", 10, "LIFO parsing, expressions, and monotonic spans"
    ),
    TopicSeedSpec(
        "queues", "Queues", "data_structures", 11, "FIFO buffers, deques, and scheduling"
    ),
    TopicSeedSpec(
        "recursion", "Recursion", "algorithms", 12, "Divide-and-conquer & inductive decomposition"
    ),
    TopicSeedSpec(
        "backtracking", "Backtracking", "algorithms", 13, "Bounded state-space pruning & search"
    ),
    TopicSeedSpec(
        "trees", "Trees", "data_structures", 14, "Hierarchical traversals, paths & subtrees"
    ),
    TopicSeedSpec(
        "bst",
        "Binary Search Trees",
        "data_structures",
        15,
        "Ordered tree invariants & range queries",
    ),
    TopicSeedSpec(
        "heaps",
        "Heaps & Priority Queues",
        "data_structures",
        16,
        "Top-K ordering & streaming extrema",
    ),
    TopicSeedSpec(
        "graphs", "Graphs", "data_structures", 17, "BFS, DFS, shortest paths & connectivity"
    ),
    TopicSeedSpec(
        "greedy", "Greedy Algorithms", "algorithms", 18, "Exchange-argument optimal local choices"
    ),
    TopicSeedSpec(
        "dp", "Dynamic Programming", "algorithms", 19, "Optimal substructure & state transitions"
    ),
    TopicSeedSpec(
        "bit_manipulation",
        "Bit Manipulation",
        "math_bits",
        20,
        "Bitwise masks, parity & XOR properties",
    ),
    TopicSeedSpec(
        "math",
        "Mathematical Reasoning",
        "math_bits",
        21,
        "Modular arithmetic, primes & combinatorics",
    ),
)


def build_starters(title: str, io_note: str) -> dict[str, str]:
    """Build clean runnable stdin/stdout scaffolds for all 6 configured runtimes."""
    py = (
        f"# CareerPilot AI — {title}\n"
        f"# {io_note}\n"
        "import sys\n\n"
        "def solve() -> None:\n"
        "    data = sys.stdin.read().strip().splitlines()\n"
        "    if not data:\n"
        "        return\n"
        "    # TODO: Implement solution and print result\n"
        "    pass\n\n"
        "if __name__ == '__main__':\n"
        "    solve()\n"
    )
    js = (
        f"// CareerPilot AI — {title}\n"
        f"// {io_note}\n"
        "'use strict';\n"
        "const fs = require('fs');\n"
        "const raw = fs.readFileSync(0, 'utf8').trim();\n"
        "if (raw.length > 0) {\n"
        "  const lines = raw.split(/\\r?\\n/);\n"
        "  // TODO: Implement solution and console.log(result)\n"
        "  void lines;\n"
        "}\n"
    )
    ts = (
        f"// CareerPilot AI — {title}\n"
        f"// {io_note}\n"
        "import * as fs from 'fs';\n"
        "const raw: string = fs.readFileSync(0, 'utf8').trim();\n"
        "if (raw.length > 0) {\n"
        "  const lines: string[] = raw.split(/\\r?\\n/);\n"
        "  // TODO: Implement solution and console.log(result)\n"
        "  void lines;\n"
        "}\n"
    )
    java = (
        f"// CareerPilot AI — {title}\n"
        f"// {io_note}\n"
        "import java.io.*;\n"
        "import java.util.*;\n\n"
        "public class Main {\n"
        "    public static void main(String[] args) throws Exception {\n"
        "        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));\n"
        "        // TODO: Read stdin and System.out.println(result)\n"
        "    }\n"
        "}\n"
    )
    c_code = (
        f"/* CareerPilot AI — {title} | {io_note} */\n"
        "#include <stdio.h>\n"
        "#include <stdlib.h>\n\n"
        "int main(void) {\n"
        "    /* TODO: Read stdin via scanf/fgets and printf result */\n"
        "    return 0;\n"
        "}\n"
    )
    cpp = (
        f"// CareerPilot AI — {title} | {io_note}\n"
        "#include <bits/stdc++.h>\n"
        "using namespace std;\n\n"
        "int main() {\n"
        "    ios::sync_with_stdio(false);\n"
        "    cin.tie(nullptr);\n"
        "    // TODO: Read stdin and cout result\n"
        "    return 0;\n"
        "}\n"
    )
    return {
        "python": py,
        "javascript": js,
        "typescript": ts,
        "java": java,
        "c": c_code,
        "cpp": cpp,
    }
