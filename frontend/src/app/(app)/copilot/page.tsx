"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CopilotStudio } from "@/components/applications/copilot-studio";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export default function CopilotPage() {
  const [jobId, setJobId] = useState("");
  const [appId, setAppId] = useState("");
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setJobId(params.get("jobId") ?? "");
    setAppId(params.get("applicationId") ?? "");
    setReady(true);
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-semibold tracking-tight">AI Application Copilot</h1>
            <Badge tone="violet">Phase 3 · Truth-Grounded</Badge>
          </div>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Generate, edit, version, and export cover letters, application emails, and outreach
            strictly from verified evidence.
          </p>
        </div>
        <div className="flex gap-2">
          <Link href="/jobs">
            <Button size="sm" variant="outline">
              Back to Jobs
            </Button>
          </Link>
          <Link href="/applications">
            <Button size="sm" variant="secondary">
              Application Tracker
            </Button>
          </Link>
        </div>
      </div>

      {ready && <CopilotStudio initialJobId={jobId} initialApplicationId={appId} />}
    </div>
  );
}
