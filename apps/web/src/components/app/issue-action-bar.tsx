import { FileText, Heart, MessageCircle, Users } from "lucide-react";

import type { CivicPost, IssueRoom } from "@/lib/crox-data";

export function IssueActionBar({
  metrics,
}: {
  metrics:
    | CivicPost["metrics"]
    | Pick<IssueRoom, "supporters" | "evidence" | "discussion" | "affected">;
}) {
  const values =
    "support" in metrics
      ? metrics
      : {
          support: metrics.supporters,
          evidence: String(metrics.evidence),
          comments: String(metrics.discussion),
          affected: metrics.affected,
        };

  return (
    <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs font-semibold text-muted-foreground">
      <span className="inline-flex items-center gap-1.5 hover:text-brand">
        <Heart className="size-3.5" aria-hidden="true" />
        {values.support} support
      </span>
      <span className="inline-flex items-center gap-1.5 hover:text-brand">
        <Users className="size-3.5" aria-hidden="true" />
        {values.affected} affected
      </span>
      <span className="inline-flex items-center gap-1.5 hover:text-brand">
        <FileText className="size-3.5" aria-hidden="true" />
        {values.evidence} evidence
      </span>
      <span className="inline-flex items-center gap-1.5 hover:text-brand">
        <MessageCircle className="size-3.5" aria-hidden="true" />
        {values.comments} discussion
      </span>
    </div>
  );
}
