"use client";

import { BookOpen, Code2, Eye, EyeOff, Play, Search } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  interviewsApi,
  type InterviewCategory,
  type InterviewQuestionDetail,
  type InterviewQuestionSummary,
} from "@/lib/api/interviews";

interface TechnicalStudioTabProps {
  categories: InterviewCategory[];
  onLaunchTopicPractice: (categorySlug: string) => void;
}

export function TechnicalStudioTab({
  categories,
  onLaunchTopicPractice,
}: TechnicalStudioTabProps) {
  const [selectedCat, setSelectedCat] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [searchQ, setSearchQ] = useState("");
  const [hideRubrics, setHideRubrics] = useState(false);
  const [questions, setQuestions] = useState<InterviewQuestionSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [selectedDetail, setSelectedDetail] = useState<InterviewQuestionDetail | null>(null);

  const loadQuestions = useCallback(async () => {
    const res = await interviewsApi.listQuestions({
      category: selectedCat || undefined,
      difficulty: difficulty || undefined,
      q: searchQ.trim() || undefined,
      limit: 20,
      offset: 0,
    });
    setQuestions(res.items);
    setTotal(res.total);
  }, [difficulty, searchQ, selectedCat]);

  useEffect(() => {
    void loadQuestions().catch(() => undefined);
  }, [loadQuestions]);

  async function inspectQuestion(id: string) {
    const det = await interviewsApi.getQuestionDetail(id, hideRubrics);
    setSelectedDetail(det);
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-200/80 bg-white/80 p-3 dark:border-white/10 dark:bg-zinc-950/60">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <Badge tone="violet">310+ Curated Prompts · 31 Topics</Badge>
          <span className="text-zinc-500">
            Integrated with Phase 5 Coding &amp; SQL Sandbox (no unsafe host execution).
          </span>
        </div>
        <Link
          href="/coding"
          className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 px-3 py-1.5 text-xs font-medium hover:border-violet-400 dark:border-white/10"
        >
          <Code2 className="h-3.5 w-3.5 text-blue-400" />
          Open Coding &amp; SQL Sandbox
        </Link>
      </div>

      {/* Filters */}
      <div className="grid gap-2 md:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-zinc-400" />
          <Input
            className="pl-8"
            aria-label="Search interview questions"
            placeholder="Search topics, SQL, GIL, STAR..."
            value={searchQ}
            onChange={(e) => setSearchQ(e.target.value)}
          />
        </div>
        <select
          aria-label="Filter category"
          value={selectedCat}
          onChange={(e) => setSelectedCat(e.target.value)}
          className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
        >
          <option value="">All 31 Categories ({categories.reduce((a, b) => a + b.question_count, 0)})</option>
          {categories.map((c) => (
            <option key={c.slug} value={c.slug}>
              {c.name} ({c.question_count})
            </option>
          ))}
        </select>
        <select
          aria-label="Filter difficulty"
          value={difficulty}
          onChange={(e) => setDifficulty(e.target.value)}
          className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-white/10 dark:bg-[#18181f]"
        >
          <option value="">All Difficulties</option>
          <option value="easy">Easy</option>
          <option value="medium">Medium</option>
          <option value="hard">Hard</option>
        </select>
        <Button
          size="sm"
          variant="outline"
          onClick={() => {
            setHideRubrics((prev) => !prev);
            setSelectedDetail(null);
          }}
        >
          {hideRubrics ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
          {hideRubrics ? "Assessment Mask ON" : "Hide Answer Keys (Self-Test)"}
        </Button>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="space-y-2">
          <p className="text-xs text-zinc-500">
            Showing {questions.length} of {total} verified questions
          </p>
          <div className="max-h-[460px] space-y-2 overflow-y-auto pr-1">
            {questions.map((q) => (
              <button
                key={q.id}
                type="button"
                onClick={() => void inspectQuestion(q.id)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  selectedDetail?.id === q.id
                    ? "border-violet-500 bg-violet-500/10"
                    : "border-zinc-200/80 hover:border-violet-400/50 dark:border-white/10"
                }`}
              >
                <div className="mb-1 flex flex-wrap items-center gap-1.5">
                  <Badge tone="neutral">{q.category_slug}</Badge>
                  <Badge tone={q.difficulty === "hard" ? "rose" : q.difficulty === "medium" ? "amber" : "emerald"}>
                    {q.difficulty}
                  </Badge>
                  <span className="text-[11px] text-zinc-500">{q.experience_level}</span>
                </div>
                <p className="text-sm font-medium">{q.topic}</p>
                <p className="mt-1 line-clamp-2 text-xs text-zinc-500 dark:text-zinc-400">
                  {q.prompt_md}
                </p>
              </button>
            ))}
          </div>
        </div>

        <Card className="space-y-3 p-4">
          {selectedDetail ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <Badge tone="violet">{selectedDetail.category_slug}</Badge>
                  <h4 className="mt-1 text-base font-semibold">{selectedDetail.topic}</h4>
                </div>
                <Button
                  size="sm"
                  variant="primary"
                  onClick={() => onLaunchTopicPractice(selectedDetail.category_slug)}
                >
                  <Play className="h-3.5 w-3.5" />
                  Drill Category
                </Button>
              </div>
              <p className="text-sm">{selectedDetail.prompt_md}</p>

              {selectedDetail.rubrics_redacted ? (
                <Alert
                  variant="info"
                  message="Self-Test / Assessment Mask active: expected concepts, mistakes & sample answer are hidden."
                />
              ) : (
                <div className="space-y-2 text-xs">
                  <div>
                    <p className="font-semibold text-emerald-400">Expected Concepts</p>
                    <ul className="list-disc pl-4">
                      {selectedDetail.expected_concepts.map((c) => (
                        <li key={c}>{c}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <p className="font-semibold text-rose-400">Common Pitfalls</p>
                    <ul className="list-disc pl-4">
                      {selectedDetail.common_mistakes.map((m) => (
                        <li key={m}>{m}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="rounded-lg bg-zinc-50 p-2.5 dark:bg-white/5">
                    <p className="font-semibold">Educational Explanation</p>
                    <p className="mt-0.5">{selectedDetail.educational_explanation}</p>
                  </div>
                  <div className="rounded-lg border border-violet-500/20 bg-violet-500/5 p-2.5">
                    <p className="font-semibold text-violet-300">Example High-Signal Answer</p>
                    <p className="mt-0.5">{selectedDetail.example_answer}</p>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="flex h-full min-h-[240px] flex-col items-center justify-center text-center text-xs text-zinc-500">
              <BookOpen className="mb-2 h-6 w-6 opacity-60" />
              Select any question from the 310-question library to inspect pedagogy, follow-ups,
              and self-test drills.
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
