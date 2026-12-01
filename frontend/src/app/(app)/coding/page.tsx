"use client";

import { Code2 } from "lucide-react";
import { ModulePlaceholder } from "@/components/layout/module-placeholder";

export default function CodingPage() {
  return (
    <ModulePlaceholder
      moduleNumber={8}
      title="Coding Interview Preparation"
      phase="Phase 5"
      icon={Code2}
      summary="Practice DSA and algorithmic rounds in an embedded Monaco IDE with Judge0 sandboxed execution and Socratic AI mentorship."
      plannedCapabilities={[
        "Monaco multi-language code editor (Python, TS, Java, C++, Go)",
        "Judge0 isolated execution against sample and hidden test suites",
        "Progressive Socratic AI hints without prematurely spoiling solutions",
        "Post-submission Big-O time/space complexity review",
      ]}
    />
  );
}
