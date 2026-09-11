"use client";

import { SignInButton, useAuth, useUser } from "@clerk/nextjs";
import { AlertTriangle, FileText, Heart, MessageCircle, Users } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { Article19CommentGate } from "@/components/app/article-19-comment-gate";
import { DiscussionInfoButton } from "@/components/app/discussion-info-button";
import { UserAvatar } from "@/components/app/user-avatar";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  createIssueComment,
  getIssueEngagement,
  setIssueAffected,
  setIssueWatching,
} from "@/lib/crox-issues";
import { acknowledgeArticle19CommentRules } from "@/lib/crox-users";
import { cn } from "@/lib/utils";

type FeedIssueActionsProps = {
  slug: string;
  watcherCount: number;
  affectedCount: number;
  evidenceCount: number;
  discussionCount: number;
  challengeCount: number;
};

const actionClassName =
  "inline-flex items-center gap-1.5 rounded-full bg-muted/25 px-2.5 py-1.5 transition hover:bg-muted/40 hover:text-brand disabled:opacity-60";
const activeActionClassName = "bg-brand/10 text-brand";
const staticActionClassName =
  "inline-flex items-center gap-1.5 rounded-full bg-muted/18 px-2.5 py-1.5";

export function FeedIssueActions({
  slug,
  watcherCount,
  affectedCount,
  evidenceCount,
  discussionCount,
  challengeCount,
}: FeedIssueActionsProps) {
  const { getToken, isLoaded, isSignedIn } = useAuth();
  const { user: croxUser, refresh } = useCurrentCroxUser();
  const { user } = useUser();
  const router = useRouter();
  const [counts, setCounts] = useState({
    support: watcherCount,
    affected: affectedCount,
    discussion: discussionCount,
  });
  const [state, setState] = useState({
    isSupporting: false,
    isAffected: false,
  });
  const [pendingAction, setPendingAction] = useState<"support" | "affected" | null>(null);
  const [isCommentOpen, setIsCommentOpen] = useState(false);
  const [commentBody, setCommentBody] = useState("");
  const [isSubmittingComment, setIsSubmittingComment] = useState(false);
  const [isGateOpen, setIsGateOpen] = useState(false);
  const [isAcknowledging, setIsAcknowledging] = useState(false);
  const [commentStatus, setCommentStatus] = useState<string | null>(null);
  const [commentError, setCommentError] = useState<string | null>(null);
  const [gateErrorMessage, setGateErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    let isCurrent = true;

    async function loadEngagement() {
      if (!isLoaded || !isSignedIn) return;
      try {
        const engagement = await getIssueEngagement(slug, getToken);
        if (!isCurrent) return;
        setCounts({
          support: engagement.watcher_count,
          affected: engagement.affected_count,
          discussion: discussionCount,
        });
        setState({
          isSupporting: engagement.is_watching,
          isAffected: engagement.is_affected,
        });
      } catch {
        // Feed actions remain usable from their public counts if state refresh fails.
      }
    }

    void loadEngagement();
    return () => {
      isCurrent = false;
    };
  }, [discussionCount, getToken, isLoaded, isSignedIn, slug]);

  async function toggleSupport() {
    if (!isSignedIn) {
      setCommentError("Sign in to support this issue.");
      return;
    }

    const nextValue = !state.isSupporting;
    setPendingAction("support");
    try {
      setState((current) => ({ ...current, isSupporting: nextValue }));
      setCounts((current) => ({
        ...current,
        support: Math.max(current.support + (nextValue ? 1 : -1), 0),
      }));
      const issue = await setIssueWatching(slug, nextValue, getToken);
      setCounts((current) => ({ ...current, support: issue.watcher_count }));
    } catch {
      setState((current) => ({ ...current, isSupporting: !nextValue }));
      setCounts((current) => ({
        ...current,
        support: Math.max(current.support + (nextValue ? -1 : 1), 0),
      }));
    } finally {
      setPendingAction(null);
    }
  }

  async function toggleAffected() {
    if (!isSignedIn) {
      setCommentError("Sign in to mark yourself affected.");
      return;
    }

    const nextValue = !state.isAffected;
    setPendingAction("affected");
    try {
      setState((current) => ({ ...current, isAffected: nextValue }));
      setCounts((current) => ({
        ...current,
        affected: Math.max(current.affected + (nextValue ? 1 : -1), 0),
      }));
      const issue = await setIssueAffected(slug, nextValue, getToken);
      setCounts((current) => ({ ...current, affected: issue.affected_count }));
    } catch {
      setState((current) => ({ ...current, isAffected: !nextValue }));
      setCounts((current) => ({
        ...current,
        affected: Math.max(current.affected + (nextValue ? -1 : 1), 0),
      }));
    } finally {
      setPendingAction(null);
    }
  }

  async function submitComment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCommentError(null);
    setCommentStatus(null);

    if (!isSignedIn) {
      setCommentError("Sign in to add a comment.");
      return;
    }

    if (commentBody.trim().length < 2) {
      setCommentError("Add a comment before submitting.");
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
      setCommentError("Sign in to add a comment.");
      return;
    }

    setIsSubmittingComment(true);
    try {
      await createIssueComment(slug, { body: commentBody.trim() }, getToken);
      setCommentBody("");
      setCounts((current) => ({
        ...current,
        discussion: current.discussion + 1,
      }));
      setCommentStatus("Comment posted to the discussion.");
      router.refresh();
    } catch (error) {
      setCommentError(
        error instanceof Error ? error.message : "Comment could not be submitted.",
      );
    } finally {
      setIsSubmittingComment(false);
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

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-1.5 text-xs font-semibold text-muted-foreground">
        {isSignedIn ? (
          <>
            <button
              type="button"
              disabled={pendingAction === "support"}
              onClick={() => void toggleSupport()}
              className={cn(
                actionClassName,
                state.isSupporting && activeActionClassName,
              )}
              aria-pressed={state.isSupporting}
            >
              <Heart
                className={cn("size-3.5", state.isSupporting && "fill-current")}
                aria-hidden="true"
              />
              {formatCount(counts.support)} support
            </button>
            <button
              type="button"
              disabled={pendingAction === "affected"}
              onClick={() => void toggleAffected()}
              className={cn(
                actionClassName,
                state.isAffected && activeActionClassName,
              )}
              aria-pressed={state.isAffected}
            >
              <Users className="size-3.5" aria-hidden="true" />
              {formatCount(counts.affected)} affected
            </button>
          </>
        ) : (
          <>
            <SignInButton mode="redirect" forceRedirectUrl={`/issues/${slug}`}>
              <button
                type="button"
                className={actionClassName}
              >
                <Heart className="size-3.5" aria-hidden="true" />
                {formatCount(counts.support)} support
              </button>
            </SignInButton>
            <SignInButton mode="redirect" forceRedirectUrl={`/issues/${slug}`}>
              <button
                type="button"
                className={actionClassName}
              >
                <Users className="size-3.5" aria-hidden="true" />
                {formatCount(counts.affected)} affected
              </button>
            </SignInButton>
          </>
        )}
        <span className={staticActionClassName}>
          <FileText className="size-3.5" aria-hidden="true" />
          {evidenceCount} evidence
        </span>
        {isSignedIn ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-muted/25 px-2.5 py-1.5 transition hover:bg-muted/40">
            <button
              type="button"
              onClick={() => setIsCommentOpen((current) => !current)}
              className={cn(
                "inline-flex items-center gap-1.5 transition hover:text-brand",
                isCommentOpen && "text-brand",
              )}
              aria-expanded={isCommentOpen}
            >
              <MessageCircle className="size-3.5" aria-hidden="true" />
              {counts.discussion} discussion
            </button>
            <DiscussionInfoButton compact />
          </span>
        ) : (
          <SignInButton mode="redirect" forceRedirectUrl={`/issues/${slug}`}>
            <button
              type="button"
              className={actionClassName}
            >
              <MessageCircle className="size-3.5" aria-hidden="true" />
              {counts.discussion} discussion
            </button>
          </SignInButton>
        )}
        <span className={staticActionClassName}>
          <AlertTriangle className="size-3.5" aria-hidden="true" />
          {challengeCount} challenges
        </span>
      </div>

      {isCommentOpen ? (
        <form
          onSubmit={submitComment}
          className="pt-1"
        >
          <div className="flex gap-3">
            <UserAvatar
              imageUrl={user?.imageUrl}
              name={user?.fullName ?? user?.firstName ?? "Croxz user"}
              size="sm"
            />
            <div className="min-w-0 flex-1">
              <textarea
                value={commentBody}
                onChange={(event) => setCommentBody(event.target.value)}
                rows={2}
                placeholder="Add a useful update, question, or local detail"
                className="min-h-12 w-full resize-none rounded-lg bg-muted/20 px-3 py-2 text-xs leading-5 outline-none ring-1 ring-border/25 transition placeholder:text-muted-foreground focus:min-h-24 focus-visible:ring-2 focus-visible:ring-brand dark:ring-white/8"
              />
              {commentError ? (
                <p className="mt-2 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
                  {commentError}
                </p>
              ) : null}
              {commentStatus ? (
                <p className="mt-2 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
                  {commentStatus}
                </p>
              ) : null}
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                <p className="text-[11px] font-semibold text-muted-foreground">
                  Public immediately. Credit limits and account rules apply.
                </p>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setIsCommentOpen(false)}
                    className="h-8 rounded-full px-3 text-xs font-bold text-muted-foreground transition hover:bg-muted hover:text-foreground"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={isSubmittingComment || isAcknowledging}
                    className="inline-flex h-8 items-center gap-1.5 rounded-full bg-brand px-3 text-xs font-black text-primary-foreground transition hover:bg-brand/90 disabled:opacity-60"
                  >
                    <MessageCircle className="size-3.5" aria-hidden="true" />
                    {isSubmittingComment ? "Submitting" : "Submit"}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </form>
      ) : null}
      <Article19CommentGate
        open={isGateOpen}
        isSaving={isAcknowledging}
        errorMessage={gateErrorMessage}
        onCancel={() => setIsGateOpen(false)}
        onConfirm={() => void confirmArticle19AndSubmit()}
      />
    </div>
  );
}

function formatCount(value: number) {
  if (value < 1000) return String(value);
  if (value < 100000) return `${(value / 1000).toFixed(1)}K`;
  return `${Math.round(value / 1000)}K`;
}
