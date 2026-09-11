"use client";

import { SignInButton, useAuth, useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { Article19CommentGate } from "@/components/app/article-19-comment-gate";
import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import { createIssueComment } from "@/lib/crox-issues";
import { acknowledgeArticle19CommentRules } from "@/lib/crox-users";

export function IssueCommentComposer({ slug }: { slug: string }) {
  const { getToken, isSignedIn } = useAuth();
  const { user: croxUser, refresh } = useCurrentCroxUser();
  const { user } = useUser();
  const router = useRouter();
  const [body, setBody] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isGateOpen, setIsGateOpen] = useState(false);
  const [isAcknowledging, setIsAcknowledging] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [gateErrorMessage, setGateErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  async function submitComment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    if (!isSignedIn) {
      setErrorMessage("Sign in to add a comment.");
      return;
    }

    if (body.trim().length < 2) {
      setErrorMessage("Add a comment before submitting.");
      return;
    }

    if (!croxUser?.article_19_comment_acknowledged_at) {
      setGateErrorMessage(null);
      setIsGateOpen(true);
      return;
    }

    await postComment();
  }

  async function postComment() {
    if (!isSignedIn) {
      setErrorMessage("Sign in to add a comment.");
      return;
    }

    setIsSubmitting(true);
    try {
      await createIssueComment(slug, { body: body.trim() }, getToken);
      setBody("");
      setStatusMessage("Comment posted to the discussion.");
      router.refresh();
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Comment could not be submitted.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  async function confirmArticle19AndSubmit() {
    if (!isSignedIn) {
      setGateErrorMessage("Sign in to continue.");
      return;
    }

    setGateErrorMessage(null);
    setIsAcknowledging(true);
    try {
      await acknowledgeArticle19CommentRules(getToken);
      await refresh();
      setIsGateOpen(false);
      await postComment();
    } catch (error) {
      setGateErrorMessage(
        error instanceof Error
          ? error.message
          : "Comment acknowledgement could not be saved.",
      );
    } finally {
      setIsAcknowledging(false);
    }
  }

  if (!isSignedIn) {
    return (
      <div className="mb-4 rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm font-medium text-muted-foreground">
            Sign in to add a comment to the discussion.
          </p>
          <SignInButton mode="redirect" forceRedirectUrl={`/issues/${slug}`}>
            <Button size="sm" className="bg-brand text-primary-foreground hover:bg-brand/90">
              Sign in
            </Button>
          </SignInButton>
        </div>
      </div>
    );
  }

  return (
    <>
      <form
        onSubmit={submitComment}
        className="mb-4 rounded-xl bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8"
      >
        <div className="flex gap-3">
          <UserAvatar
            imageUrl={user?.imageUrl}
            name={user?.fullName ?? user?.firstName ?? "Croxz user"}
            size="md"
          />
          <div className="min-w-0 flex-1">
            <textarea
              value={body}
              onChange={(event) => setBody(event.target.value)}
              rows={3}
              placeholder="Add a useful comment, question, or local update"
              className="min-h-24 w-full resize-none rounded-lg bg-background/70 px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/20 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand dark:ring-white/8"
            />
            {errorMessage ? (
              <p className="mt-2 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
                {errorMessage}
              </p>
            ) : null}
            {statusMessage ? (
              <p className="mt-2 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
                {statusMessage}
              </p>
            ) : null}
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
              <p className="text-[11px] font-semibold text-muted-foreground">
                Comments are public. Use them responsibly; abuse can limit or suspend your account.
              </p>
              <Button
                type="submit"
                size="sm"
                disabled={isSubmitting || isAcknowledging}
                className="h-8 bg-brand px-3 text-xs text-primary-foreground hover:bg-brand/90"
              >
                <Icon
                  icon={
                    isSubmitting
                      ? "material-symbols:progress-activity"
                      : "material-symbols:send-rounded"
                  }
                  className={isSubmitting ? "size-3.5 animate-spin" : "size-3.5"}
                  aria-hidden="true"
                />
                {isSubmitting ? "Submitting" : "Submit for review"}
              </Button>
            </div>
          </div>
        </div>
      </form>
      <Article19CommentGate
        open={isGateOpen}
        isSaving={isAcknowledging}
        errorMessage={gateErrorMessage}
        onCancel={() => setIsGateOpen(false)}
        onConfirm={() => void confirmArticle19AndSubmit()}
      />
    </>
  );
}
