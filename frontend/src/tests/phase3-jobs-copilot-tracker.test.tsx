import { describe, expect, it } from "vitest";
import { APPLICATION_STATUS_META } from "@/lib/api/applications";
import { COPILOT_DOC_LABELS } from "@/lib/api/copilot";
import { WORKSPACE_NAV } from "@/lib/navigation";

describe("Phase 3 contracts and navigation", () => {
  it("exposes all six Copilot document formats and all eight application pipeline stages", () => {
    expect(COPILOT_DOC_LABELS.map((d) => d.value)).toEqual([
      "cover_letter",
      "application_email",
      "recruiter_message",
      "linkedin_outreach",
      "referral_request",
      "follow_up_email",
    ]);
    expect(APPLICATION_STATUS_META.map((s) => s.value)).toEqual([
      "saved",
      "tailoring",
      "applied",
      "assessment",
      "interview",
      "offer",
      "rejected",
      "archived",
    ]);
  });

  it("includes Application Tracker and Copilot Studio in workspace navigation", () => {
    const hrefs = WORKSPACE_NAV.map((item) => item.href);
    expect(hrefs).toContain("/applications");
    expect(hrefs).toContain("/copilot");
  });
});
