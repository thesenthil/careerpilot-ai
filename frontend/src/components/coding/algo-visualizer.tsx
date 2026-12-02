"use client";

import { Pause, Play, RotateCcw, SkipBack, SkipForward } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export type AlgoId =
  | "bubble"
  | "selection"
  | "insertion"
  | "merge"
  | "quick"
  | "binary_search"
  | "stack"
  | "queue"
  | "bfs"
  | "dfs"
  | "dijkstra";

interface VizStep {
  array: number[];
  activeIndices: number[];
  sortedIndices: number[];
  foundIndex?: number;
  graphActiveNode?: string;
  graphVisited?: string[];
  distances?: Record<string, string>;
  explanation: string;
  pointers: string;
}

interface AlgoMeta {
  id: AlgoId;
  label: string;
  category: string;
  timeComplexity: string;
  spaceComplexity: string;
}

export const ALGO_CATALOG: AlgoMeta[] = [
  { id: "bubble", label: "Bubble Sort", category: "Sorting", timeComplexity: "O(n²)", spaceComplexity: "O(1)" },
  { id: "selection", label: "Selection Sort", category: "Sorting", timeComplexity: "O(n²)", spaceComplexity: "O(1)" },
  { id: "insertion", label: "Insertion Sort", category: "Sorting", timeComplexity: "O(n²)", spaceComplexity: "O(1)" },
  { id: "merge", label: "Merge Sort", category: "Sorting", timeComplexity: "O(n log n)", spaceComplexity: "O(n)" },
  { id: "quick", label: "Quick Sort", category: "Sorting", timeComplexity: "O(n log n) avg", spaceComplexity: "O(log n)" },
  { id: "binary_search", label: "Binary Search", category: "Searching", timeComplexity: "O(log n)", spaceComplexity: "O(1)" },
  { id: "stack", label: "Stack (LIFO)", category: "Linear DS", timeComplexity: "O(1) push/pop", spaceComplexity: "O(n)" },
  { id: "queue", label: "Queue (FIFO)", category: "Linear DS", timeComplexity: "O(1) enqueue/dequeue", spaceComplexity: "O(n)" },
  { id: "bfs", label: "Graph BFS", category: "Graph", timeComplexity: "O(V + E)", spaceComplexity: "O(V)" },
  { id: "dfs", label: "Graph DFS", category: "Graph", timeComplexity: "O(V + E)", spaceComplexity: "O(V)" },
  { id: "dijkstra", label: "Dijkstra Shortest Path", category: "Graph", timeComplexity: "O((V + E) log V)", spaceComplexity: "O(V)" },
];

const GRAPH_NODES = [
  { id: "A", x: 60, y: 110 },
  { id: "B", x: 170, y: 45 },
  { id: "C", x: 170, y: 175 },
  { id: "D", x: 290, y: 45 },
  { id: "E", x: 290, y: 175 },
  { id: "F", x: 390, y: 110 },
];

const GRAPH_EDGES: Array<{ from: string; to: string; w: number }> = [
  { from: "A", to: "B", w: 4 },
  { from: "A", to: "C", w: 2 },
  { from: "B", to: "C", w: 1 },
  { from: "B", to: "D", w: 5 },
  { from: "C", to: "E", w: 8 },
  { from: "D", to: "E", w: 2 },
  { from: "D", to: "F", w: 3 },
  { from: "E", to: "F", w: 1 },
];

function buildSteps(algo: AlgoId, rawInput: number[], target: number): VizStep[] {
  const arr = rawInput.slice(0, 12);
  const steps: VizStep[] = [];

  if (algo === "bubble") {
    const a = [...arr];
    const done: number[] = [];
    for (let i = 0; i < a.length; i++) {
      for (let j = 0; j < a.length - i - 1; j++) {
        steps.push({
          array: [...a],
          activeIndices: [j, j + 1],
          sortedIndices: [...done],
          explanation: `Compare adjacent values a[${j}]=${a[j]} and a[${j + 1}]=${a[j + 1]}.`,
          pointers: `pass=${i + 1}, j=${j}`,
        });
        if (a[j] > a[j + 1]) {
          [a[j], a[j + 1]] = [a[j + 1], a[j]];
          steps.push({
            array: [...a],
            activeIndices: [j, j + 1],
            sortedIndices: [...done],
            explanation: `Swap out-of-order pair -> [${a[j]}, ${a[j + 1]}].`,
            pointers: `swapped (${j}, ${j + 1})`,
          });
        }
      }
      done.push(a.length - i - 1);
    }
    steps.push({
      array: a,
      activeIndices: [],
      sortedIndices: a.map((_, i) => i),
      explanation: "Array fully sorted via Bubble Sort.",
      pointers: "done",
    });
    return steps;
  }

  if (algo === "selection") {
    const a = [...arr];
    const done: number[] = [];
    for (let i = 0; i < a.length; i++) {
      let minIdx = i;
      for (let j = i + 1; j < a.length; j++) {
        steps.push({
          array: [...a],
          activeIndices: [minIdx, j],
          sortedIndices: [...done],
          explanation: `Scan unsorted suffix: current min a[${minIdx}]=${a[minIdx]} vs a[${j}]=${a[j]}.`,
          pointers: `i=${i}, minIdx=${minIdx}, j=${j}`,
        });
        if (a[j] < a[minIdx]) minIdx = j;
      }
      [a[i], a[minIdx]] = [a[minIdx], a[i]];
      done.push(i);
      steps.push({
        array: [...a],
        activeIndices: [i],
        sortedIndices: [...done],
        explanation: `Placed minimum ${a[i]} into index ${i}.`,
        pointers: `locked=${i}`,
      });
    }
    return steps;
  }

  if (algo === "insertion") {
    const a = [...arr];
    for (let i = 1; i < a.length; i++) {
      const key = a[i];
      let j = i - 1;
      while (j >= 0 && a[j] > key) {
        steps.push({
          array: [...a],
          activeIndices: [j, j + 1],
          sortedIndices: Array.from({ length: i }, (_, k) => k),
          explanation: `Shift a[${j}]=${a[j]} right to make room for key=${key}.`,
          pointers: `key=${key}, j=${j}`,
        });
        a[j + 1] = a[j];
        j--;
      }
      a[j + 1] = key;
      steps.push({
        array: [...a],
        activeIndices: [j + 1],
        sortedIndices: Array.from({ length: i + 1 }, (_, k) => k),
        explanation: `Inserted key=${key} at index ${j + 1}.`,
        pointers: `i=${i}, insert=${j + 1}`,
      });
    }
    return steps.length ? steps : [{ array: a, activeIndices: [], sortedIndices: [0], explanation: "Sorted.", pointers: "" }];
  }

  if (algo === "merge") {
    const a = [...arr];
    function ms(l: number, r: number) {
      if (l >= r) return;
      const m = Math.floor((l + r) / 2);
      ms(l, m);
      ms(m + 1, r);
      const left = a.slice(l, m + 1);
      const right = a.slice(m + 1, r + 1);
      let i = 0;
      let j = 0;
      let k = l;
      while (i < left.length && j < right.length) {
        a[k++] = left[i] <= right[j] ? left[i++] : right[j++];
        steps.push({
          array: [...a],
          activeIndices: [k - 1],
          sortedIndices: [],
          explanation: `Merge sorted subarrays [${l}..${m}] and [${m + 1}..${r}] into index ${k - 1}.`,
          pointers: `l=${l}, m=${m}, r=${r}`,
        });
      }
      while (i < left.length) a[k++] = left[i++];
      while (j < right.length) a[k++] = right[j++];
      steps.push({
        array: [...a],
        activeIndices: [],
        sortedIndices: Array.from({ length: r - l + 1 }, (_, x) => l + x),
        explanation: `Subarray [${l}..${r}] merged in sorted order.`,
        pointers: `segment=[${l}..${r}]`,
      });
    }
    ms(0, a.length - 1);
    return steps.length ? steps : [{ array: a, activeIndices: [], sortedIndices: [0], explanation: "Single item.", pointers: "" }];
  }

  if (algo === "quick") {
    const a = [...arr];
    const fixed: number[] = [];
    function qs(l: number, r: number) {
      if (l > r) return;
      if (l === r) {
        fixed.push(l);
        return;
      }
      const pivot = a[r];
      let i = l;
      for (let j = l; j < r; j++) {
        steps.push({
          array: [...a],
          activeIndices: [j, r],
          sortedIndices: [...fixed],
          explanation: `Partition [${l}..${r}] around pivot=${pivot}: checking a[${j}]=${a[j]}.`,
          pointers: `pivot=${pivot}, i=${i}, j=${j}`,
        });
        if (a[j] < pivot) {
          [a[i], a[j]] = [a[j], a[i]];
          i++;
        }
      }
      [a[i], a[r]] = [a[r], a[i]];
      fixed.push(i);
      steps.push({
        array: [...a],
        activeIndices: [i],
        sortedIndices: [...fixed],
        explanation: `Pivot ${pivot} settled permanently at index ${i}.`,
        pointers: `pivotIdx=${i}`,
      });
      qs(l, i - 1);
      qs(i + 1, r);
    }
    qs(0, a.length - 1);
    steps.push({
      array: a,
      activeIndices: [],
      sortedIndices: a.map((_, idx) => idx),
      explanation: "Quick Sort partitions complete.",
      pointers: "done",
    });
    return steps;
  }

  if (algo === "binary_search") {
    const sorted = [...arr].sort((x, y) => x - y);
    let lo = 0;
    let hi = sorted.length - 1;
    while (lo <= hi) {
      const mid = lo + Math.floor((hi - lo) / 2);
      steps.push({
        array: sorted,
        activeIndices: [lo, mid, hi],
        sortedIndices: [],
        foundIndex: sorted[mid] === target ? mid : undefined,
        explanation:
          sorted[mid] === target
            ? `Found target ${target} at index ${mid}!`
            : `Check mid=${mid} (val=${sorted[mid]}) vs target=${target}.`,
        pointers: `lo=${lo}, mid=${mid}, hi=${hi}`,
      });
      if (sorted[mid] === target) return steps;
      if (sorted[mid] < target) lo = mid + 1;
      else hi = mid - 1;
    }
    steps.push({
      array: sorted,
      activeIndices: [],
      sortedIndices: [],
      explanation: `Target ${target} is not present in the sorted array (lo > hi).`,
      pointers: `lo=${lo}, hi=${hi}`,
    });
    return steps;
  }

  if (algo === "stack" || algo === "queue") {
    const cur: number[] = [];
    for (const val of arr.slice(0, 5)) {
      cur.push(val);
      steps.push({
        array: [...cur],
        activeIndices: [cur.length - 1],
        sortedIndices: [],
        explanation: `${algo === "stack" ? "Push" : "Enqueue"} ${val} into ${algo}.`,
        pointers: `size=${cur.length}`,
      });
    }
    for (let k = 0; k < 2 && cur.length > 0; k++) {
      const removed = algo === "stack" ? cur.pop() : cur.shift();
      steps.push({
        array: [...cur],
        activeIndices: cur.length ? [algo === "stack" ? cur.length - 1 : 0] : [],
        sortedIndices: [],
        explanation: `${algo === "stack" ? "Pop LIFO top" : "Dequeue FIFO front"} value ${removed}.`,
        pointers: `size=${cur.length}`,
      });
    }
    return steps;
  }

  // Graph BFS, DFS, Dijkstra on clean fixed DAG/Graph A..F
  const adj: Record<string, Array<{ to: string; w: number }>> = {};
  for (const n of GRAPH_NODES) adj[n.id] = [];
  for (const e of GRAPH_EDGES) {
    adj[e.from].push({ to: e.to, w: e.w });
    adj[e.to].push({ to: e.from, w: e.w });
  }

  if (algo === "bfs") {
    const q = ["A"];
    const vis = new Set<string>(["A"]);
    while (q.length > 0) {
      const u = q.shift()!;
      steps.push({
        array: [],
        activeIndices: [],
        sortedIndices: [],
        graphActiveNode: u,
        graphVisited: [...vis],
        explanation: `Dequeue vertex ${u}; explore neighbors [${adj[u].map((x) => x.to).join(", ")}].`,
        pointers: `queue=[${q.join(",")}]`,
      });
      for (const nb of adj[u]) {
        if (!vis.has(nb.to)) {
          vis.add(nb.to);
          q.push(nb.to);
        }
      }
    }
    return steps;
  }

  if (algo === "dfs") {
    const vis = new Set<string>();
    function dfs(u: string) {
      vis.add(u);
      steps.push({
        array: [],
        activeIndices: [],
        sortedIndices: [],
        graphActiveNode: u,
        graphVisited: [...vis],
        explanation: `Visit vertex ${u} recursively; visited count=${vis.size}.`,
        pointers: `stack_head=${u}`,
      });
      for (const nb of adj[u]) {
        if (!vis.has(nb.to)) dfs(nb.to);
      }
    }
    dfs("A");
    return steps;
  }

  // Dijkstra shortest paths from A
  const dist: Record<string, number> = { A: 0, B: 999, C: 999, D: 999, E: 999, F: 999 };
  const settled = new Set<string>();
  while (settled.size < GRAPH_NODES.length) {
    let best: string | null = null;
    for (const n of GRAPH_NODES) {
      if (!settled.has(n.id) && (best === null || dist[n.id] < dist[best])) best = n.id;
    }
    if (best === null || dist[best] >= 999) break;
    settled.add(best);
    for (const nb of adj[best]) {
      if (dist[best] + nb.w < dist[nb.to]) dist[nb.to] = dist[best] + nb.w;
    }
    steps.push({
      array: [],
      activeIndices: [],
      sortedIndices: [],
      graphActiveNode: best,
      graphVisited: [...settled],
      distances: Object.fromEntries(
        Object.entries(dist).map(([k, v]) => [k, v >= 999 ? "∞" : String(v)])
      ),
      explanation: `Settle minimum frontier vertex ${best} (dist=${dist[best]}) and relax outgoing edges.`,
      pointers: `settled=[${[...settled].join(",")}]`,
    });
  }
  return steps;
}

export function AlgoVisualizer() {
  const [algo, setAlgo] = useState<AlgoId>("bubble");
  const [rawText, setRawText] = useState("7, 2, 9, 4, 1, 6, 3");
  const [target, setTarget] = useState(4);
  const [stepIdx, setStepIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(550);

  const parsedArray = useMemo(() => {
    const nums = rawText
      .split(/[\s,]+/)
      .map((s) => Number(s.trim()))
      .filter((n) => Number.isFinite(n) && n >= 0 && n <= 99)
      .slice(0, 12);
    return nums.length >= 2 ? nums : [7, 2, 9, 4, 1, 6];
  }, [rawText]);

  const steps = useMemo(() => buildSteps(algo, parsedArray, target), [algo, parsedArray, target]);
  const safeIdx = Math.min(stepIdx, Math.max(0, steps.length - 1));
  const cur = steps[safeIdx];
  const meta = ALGO_CATALOG.find((a) => a.id === algo)!;
  const isGraph = algo === "bfs" || algo === "dfs" || algo === "dijkstra";

  useEffect(() => {
    if (!playing) return;
    if (safeIdx >= steps.length - 1) {
      setPlaying(false);
      return;
    }
    const timer = window.setTimeout(() => setStepIdx((i) => Math.min(steps.length - 1, i + 1)), speedMs);
    return () => window.clearTimeout(timer);
  }, [playing, safeIdx, steps.length, speedMs]);

  function handleSelectAlgo(next: AlgoId) {
    setAlgo(next);
    setStepIdx(0);
    setPlaying(false);
  }

  return (
    <Card className="space-y-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold">Deterministic Algorithm Visualizer (11 Algorithms)</h3>
          <p className="text-[11px] text-zinc-500">
            Zero-eval interactive trace viewer with step forward/back, custom bounded input, and complexity readout.
          </p>
        </div>
        <div className="flex gap-1.5">
          <Badge tone="violet">Time: {meta.timeComplexity}</Badge>
          <Badge tone="blue">Space: {meta.spaceComplexity}</Badge>
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {ALGO_CATALOG.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => handleSelectAlgo(item.id)}
            className={`rounded-full border px-2.5 py-1 text-[11px] transition ${
              algo === item.id
                ? "border-violet-500 bg-violet-600 text-white"
                : "border-zinc-200 hover:border-violet-400 dark:border-[#2A2A35]"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {!isGraph && (
        <div className="grid gap-2 md:grid-cols-3">
          <div className="md:col-span-2">
            <label className="mb-1 block text-[11px] text-zinc-500">
              Custom Array (max 12 values, 0-99)
            </label>
            <Input
              value={rawText}
              onChange={(e) => {
                setRawText(e.target.value);
                setStepIdx(0);
                setPlaying(false);
              }}
              className="font-mono text-xs"
            />
          </div>
          {algo === "binary_search" && (
            <div>
              <label className="mb-1 block text-[11px] text-zinc-500">Search Target</label>
              <Input
                type="number"
                value={target}
                onChange={(e) => {
                  setTarget(Number(e.target.value) || 0);
                  setStepIdx(0);
                  setPlaying(false);
                }}
                className="font-mono text-xs"
              />
            </div>
          )}
        </div>
      )}

      {/* Playback Controls */}
      <div className="flex flex-wrap items-center gap-2">
        <Button size="sm" variant="outline" onClick={() => setStepIdx(Math.max(0, safeIdx - 1))} disabled={safeIdx === 0}>
          <SkipBack className="h-3.5 w-3.5" /> Step Back
        </Button>
        <Button size="sm" onClick={() => setPlaying((p) => !p)}>
          {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          {playing ? "Pause" : "Play"}
        </Button>
        <Button
          size="sm"
          variant="outline"
          onClick={() => setStepIdx(Math.min(steps.length - 1, safeIdx + 1))}
          disabled={safeIdx >= steps.length - 1}
        >
          <SkipForward className="h-3.5 w-3.5" /> Step Forward
        </Button>
        <Button
          size="sm"
          variant="ghost"
          onClick={() => {
            setPlaying(false);
            setStepIdx(0);
          }}
        >
          <RotateCcw className="h-3.5 w-3.5" /> Reset
        </Button>
        <select
          aria-label="Animation speed"
          value={speedMs}
          onChange={(e) => setSpeedMs(Number(e.target.value))}
          className="rounded-lg border border-zinc-200 bg-white px-2 py-1 text-xs dark:border-[#2A2A35] dark:bg-[#111116]"
        >
          <option value={900}>0.5x Slow</option>
          <option value={550}>1x Normal</option>
          <option value={220}>2x Fast</option>
        </select>
        <span className="ml-auto font-mono text-[11px] text-zinc-500">
          Step {safeIdx + 1} / {steps.length}
        </span>
      </div>

      {/* Stage Canvas */}
      <div className="rounded-xl border border-zinc-200 bg-zinc-50 p-4 dark:border-[#2A2A35] dark:bg-[#0D0D12]">
        {!isGraph ? (
          <div className="flex h-44 items-end justify-center gap-2">
            {cur.array.map((val, idx) => {
              const isFound = cur.foundIndex === idx;
              const isActive = cur.activeIndices.includes(idx);
              const isSorted = cur.sortedIndices.includes(idx);
              const heightPct = Math.max(14, Math.min(100, Math.round((val / 25) * 100)));
              const barColor = isFound
                ? "bg-emerald-500"
                : isActive
                  ? "bg-amber-500"
                  : isSorted
                    ? "bg-violet-600"
                    : "bg-blue-500/80";
              return (
                <div key={idx} className="flex flex-1 max-w-12 flex-col items-center gap-1">
                  <span className="font-mono text-[11px] font-semibold">{val}</span>
                  <div
                    className={`w-full rounded-t-md transition-all duration-200 ${barColor}`}
                    style={{ height: `${heightPct}%` }}
                  />
                  <span className="font-mono text-[10px] text-zinc-400">[{idx}]</span>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="flex flex-col items-center gap-3 md:flex-row">
            <svg viewBox="0 0 460 220" className="h-52 w-full max-w-lg">
              {GRAPH_EDGES.map((e, idx) => {
                const n1 = GRAPH_NODES.find((n) => n.id === e.from)!;
                const n2 = GRAPH_NODES.find((n) => n.id === e.to)!;
                return (
                  <g key={idx}>
                    <line
                      x1={n1.x}
                      y1={n1.y}
                      x2={n2.x}
                      y2={n2.y}
                      className="stroke-zinc-400 dark:stroke-zinc-600"
                      strokeWidth={2}
                    />
                    {algo === "dijkstra" && (
                      <text
                        x={(n1.x + n2.x) / 2}
                        y={(n1.y + n2.y) / 2 - 4}
                        className="fill-zinc-500 text-[10px]"
                      >
                        {e.w}
                      </text>
                    )}
                  </g>
                );
              })}
              {GRAPH_NODES.map((n) => {
                const isActive = cur.graphActiveNode === n.id;
                const isVisited = cur.graphVisited?.includes(n.id);
                return (
                  <g key={n.id}>
                    <circle
                      cx={n.x}
                      cy={n.y}
                      r={20}
                      className={
                        isActive
                          ? "fill-amber-500 stroke-amber-300"
                          : isVisited
                            ? "fill-violet-600 stroke-violet-400"
                            : "fill-zinc-200 stroke-zinc-400 dark:fill-zinc-800 dark:stroke-zinc-600"
                      }
                      strokeWidth={2.5}
                    />
                    <text
                      x={n.x}
                      y={n.y + 4}
                      textAnchor="middle"
                      className={`text-xs font-bold ${isActive || isVisited ? "fill-white" : "fill-zinc-900 dark:fill-zinc-100"}`}
                    >
                      {n.id}
                    </text>
                  </g>
                );
              })}
            </svg>
            {cur.distances && (
              <div className="space-y-1 font-mono text-[11px]">
                <p className="font-semibold">Shortest Distances from A</p>
                {Object.entries(cur.distances).map(([k, v]) => (
                  <div key={k}>
                    {k}: <span className="text-violet-600 dark:text-violet-400">{v}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Explanation & Pointer State */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-zinc-200 p-2.5 dark:border-[#2A2A35]">
        <p className="font-medium text-zinc-800 dark:text-zinc-200">{cur.explanation}</p>
        {cur.pointers && <Badge tone="neutral">{cur.pointers}</Badge>}
      </div>
    </Card>
  );
}
