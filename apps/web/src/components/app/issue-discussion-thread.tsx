"use client";

import { SignInButton, useAuth } from "@clerk/nextjs";
import {
  ChevronDown,
  ChevronUp,
  MessageCircle,
  Reply,
  ThumbsDown,
  Trash2,
} from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { Article19CommentGate } from "@/components/app/article-19-comment-gate";
import { ContentReportButton } from "@/components/app/content-report-button";
import { IssueSupportButton } from "@/components/app/issue-support-button";
import { UserAvatar } from "@/components/app/user-avatar";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import type { IssueComment } from "@/lib/crox-data";
import { createIssueComment, deleteIssueComment } from "@/lib/crox-issues";
import { acknowledgeArticle19CommentRules } from "@/lib/crox-users";
import { cn } from "@/lib/utils";

export function IssueDiscussionThread({
  comments,
  slug,
  compact = false,
  previewLimit,
  showEmpty = true,
  maxDepth = 3,
}: {
  comments: IssueComment[];
  slug: string;
  compact?: boolean;
  previewLimit?: number;
  showEmpty?: boolean;
  maxDepth?: number;
}) {
  if (!comments.length) {
    if (!showEmpty) return null;
    return (
      <div className="rounded-xl bg-muted/20 p-4 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
        Discussion has not started for this room yet.
      </div>
    );
  }

  const visibleComments =
    typeof previewLimit === "number" ? comments.slice(0, previewLimit) : comments;
  const remainingCount = Math.max(comments.length - visibleComments.length, 0);

  return (
    <div className={cn("space-y-1", compact && "rounded-xl bg-muted/10 px-3 py-2")}>
      {visibleComments.map((comment) => (
        <DiscussionComment
          key={comment.id}
          comment={comment}
          slug={slug}
          compact={compact}
          depth={1}
          maxDepth={maxDepth}
        />
      ))}
      {remainingCount > 0 ? (
        <Link
          href={`/issues/${slug}#discussion`}
          className="ml-10 inline-flex text-xs font-black text-muted-foreground transition hover:text-brand"
        >
          View {remainingCount} more {remainingCount === 1 ? "comment" : "comments"}
        </Link>
      ) : null}
    </div>
  );
}

function DiscussionComment({
  comment,
  slug,
  compact,
  depth,
  maxDepth,
}: {
  comment: IssueComment;
  slug: string;
  compact: boolean;
  depth: number;
  maxDepth: number;
}) {
  const { getToken, isSignedIn } = useAuth();
  const { user: croxUser, refresh } = useCurrentCroxUser();
  const router = useRouter();
  const [areRepliesOpen, setAreRepliesOpen] = useState(true);
  const [isReplying, setIsReplying] = useState(false);
  const [replyBody, setReplyBody] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isGateOpen, setIsGateOpen] = useState(false);
  const [isAcknowledging, setIsAcknowledging] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [gateErrorMessage, setGateErrorMessage] = useState<string | null>(null);
  const replies = depth < maxDepth ? comment.replies ?? [] : [];
  const isDeleted = comment.status === "Deleted";
  const canReply = depth < maxDepth && !isDeleted;
  const canDelete = !isDeleted && croxUser?.id === comment.authorUserId;

  async function submitReply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);

    if (!isSignedIn) {
      setErrorMessage("Sign in to reply.");
      return;
    }

    if (replyBody.trim().length < 2) {
      setErrorMessage("Add a reply before posting.");
      return;
    }

    if (!croxUser?.article_19_comment_acknowledged_at) {
      setGateErrorMessage(null);
      setIsGateOpen(true);
      return;
    }

    await postReply();
  }

  async function postReply() {
    if (!isSignedIn) {
      setErrorMessage("Sign in to reply.");
      return;
    }

    setIsSubmitting(true);
    try {
      await createIssueComment(
        slug,
        { body: replyBody.trim(), parent_comment_id: comment.id },
        getToken,
      );
      setReplyBody("");
      setIsReplying(false);
      setAreRepliesOpen(true);
      router.refresh();
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Reply could not be posted.",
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
      await postReply();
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

  async function deleteOwnComment() {
    if (!isSignedIn) {
      setErrorMessage("Sign in to delete your comment.");
      return;
    }

    if (!window.confirm("Delete this comment?")) return;

    setErrorMessage(null);
    setIsDeleting(true);
    try {
      await deleteIssueComment(comment.id, getToken);
      router.refresh();
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Comment could not be deleted.",
      );
    } finally {
      setIsDeleting(false);
    }
  }

  return (
    <>
      <div
        className={cn(
          "relative flex gap-3 py-3",
          compact && "py-2",
        )}
      >
        <div className="relative flex shrink-0 flex-col items-center">
          {isDeleted ? (
            <div
              className={cn(
                "flex shrink-0 items-center justify-center",
                compact
                  ? depth > 1
                    ? "size-6"
                    : "size-7"
                  : depth > 1
                    ? "size-7"
                    : "size-9",
              )}
            >
              <UserAvatar
                name="Deleted comment"
                size={compact || depth > 1 ? "sm" : "md"}
                className={cn(depth > 1 && "size-7 rounded-full text-[10px]")}
              />
            </div>
          ) : (
            <Link
              href={`/profiles/${comment.authorHandle}`}
              className={cn(
                "flex shrink-0 items-center justify-center",
                compact
                  ? depth > 1
                    ? "size-6"
                    : "size-7"
                  : depth > 1
                    ? "size-7"
                    : "size-9",
              )}
            >
              <UserAvatar
                imageUrl={comment.authorAvatarUrl}
                name={comment.author}
                size={compact || depth > 1 ? "sm" : "md"}
                className={cn(depth > 1 && "size-7 rounded-full text-[10px]")}
              />
            </Link>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
            {isDeleted ? (
              <span className="text-xs font-black text-muted-foreground">
                Deleted comment
              </span>
            ) : (
              <Link
                href={`/profiles/${comment.authorHandle}`}
                className="text-xs font-black text-foreground transition hover:text-brand"
              >
                @{comment.authorHandle}
              </Link>
            )}
            <span className="text-xs font-semibold text-muted-foreground">
              {comment.time}
            </span>
            {isDeleted ? null : (
              <span className="text-xs text-muted-foreground">{comment.role}</span>
            )}
          </div>

          <p
            className={cn(
              "mt-1 whitespace-pre-wrap font-semibold text-foreground",
              compact ? "text-xs leading-5" : "text-sm leading-6",
              isDeleted && "italic text-muted-foreground",
            )}
          >
            {comment.body}
          </p>

          {comment.evidenceRef ? (
            <p className="mt-1 text-[11px] font-semibold text-muted-foreground">
              Evidence: {comment.evidenceRef}
            </p>
          ) : null}

          {!isDeleted ? (
            <div className="mt-2 flex flex-wrap items-center gap-3 text-xs font-black text-muted-foreground">
              <IssueSupportButton
                kind="comment"
                targetId={comment.id}
                initialCount={comment.support}
                icon="thumb"
                className="h-6 border-transparent bg-transparent px-1 text-xs hover:bg-muted hover:text-foreground"
              />
              <button
                type="button"
                className="inline-flex h-6 items-center gap-1 rounded-full px-1 transition hover:bg-muted hover:text-foreground"
                aria-label="Dislike comment"
                title="Dislike comment"
              >
                <ThumbsDown className="size-3.5" aria-hidden="true" />
              </button>
              <ContentReportButton compact targetId={comment.id} targetType="comment" />
              {canDelete ? (
                <button
                  type="button"
                  onClick={() => void deleteOwnComment()}
                  disabled={isDeleting}
                  className="inline-flex h-6 cursor-pointer items-center gap-1 rounded-full px-1 text-destructive transition hover:bg-destructive/10 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <Trash2 className="size-3.5" aria-hidden="true" />
                  {isDeleting ? "Deleting" : "Delete"}
                </button>
              ) : null}
              {canReply && isSignedIn ? (
                <button
                  type="button"
                  onClick={() => setIsReplying((current) => !current)}
                  className="inline-flex h-6 cursor-pointer items-center gap-1 rounded-full px-1 transition hover:bg-muted hover:text-foreground"
                >
                  <Reply className="size-3.5" aria-hidden="true" />
                  Reply
                </button>
              ) : canReply ? (
                <SignInButton
                  mode="redirect"
                  forceRedirectUrl={`/issues/${slug}#discussion`}
                >
                  <button
                    type="button"
                    className="inline-flex h-6 cursor-pointer items-center gap-1 rounded-full px-1 transition hover:bg-muted hover:text-foreground"
                  >
                    <Reply className="size-3.5" aria-hidden="true" />
                    Reply
                  </button>
                </SignInButton>
              ) : null}
            </div>
          ) : null}

          {errorMessage && !isReplying ? (
            <p className="mt-2 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
              {errorMessage}
            </p>
          ) : null}

        {isReplying ? (
          <form onSubmit={submitReply} className="mt-3 grid gap-2">
            <textarea
              value={replyBody}
              onChange={(event) => setReplyBody(event.target.value)}
              rows={2}
              placeholder={`Reply to @${comment.authorHandle}`}
              className="min-h-14 w-full resize-none rounded-lg bg-muted/20 px-3 py-2 text-xs font-semibold leading-5 outline-none ring-1 ring-border/25 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand dark:ring-white/8"
            />
            {errorMessage ? (
              <p className="rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
                {errorMessage}
              </p>
            ) : null}
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsReplying(false)}
                className="h-8 cursor-pointer rounded-full px-3 text-xs font-bold text-muted-foreground transition hover:bg-muted hover:text-foreground"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isSubmitting || isAcknowledging}
                className="inline-flex h-8 items-center gap-1.5 rounded-full bg-brand px-3 text-xs font-black text-primary-foreground transition hover:bg-brand/90 disabled:opacity-60"
              >
                <MessageCircle className="size-3.5" aria-hidden="true" />
                {isSubmitting ? "Posting" : "Reply"}
              </button>
            </div>
          </form>
        ) : null}

        {replies.length > 0 ? (
          <div className="mt-3">
            <AnimatePresence initial={false}>
              {areRepliesOpen ? (
                <motion.div
                  key="replies"
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.18, ease: "easeOut" }}
                  className="overflow-hidden"
                >
                  <div
                    className={cn(
                      "relative space-y-1 border-l border-border/60 dark:border-white/18",
                      compact ? "ml-2 pl-4" : "ml-3 pl-5",
                      depth >= 2 && "border-border/40 dark:border-white/12",
                    )}
                  >
                    <button
                      type="button"
                      onClick={() => setAreRepliesOpen(false)}
                      className="absolute -left-px bottom-2 top-2 w-px cursor-pointer rounded-full outline-none transition hover:bg-brand/70 focus-visible:ring-2 focus-visible:ring-brand"
                      aria-label={`Collapse replies to ${comment.authorHandle}`}
                      title="Collapse replies"
                    />
                    {replies.map((reply) => (
                      <div
                        key={reply.id}
                        className={cn(
                          "relative",
                          "before:pointer-events-none before:absolute before:top-5 before:h-px before:bg-border/60 dark:before:bg-white/18",
                          compact
                            ? "before:-left-4 before:w-3"
                            : "before:-left-5 before:w-4",
                          depth >= 2 && "before:bg-border/40 dark:before:bg-white/12",
                        )}
                      >
                        <DiscussionComment
                          comment={reply}
                          slug={slug}
                          compact={compact}
                          depth={depth + 1}
                          maxDepth={maxDepth}
                        />
                      </div>
                    ))}
                  </div>
                </motion.div>
              ) : null}
            </AnimatePresence>
            <button
              type="button"
              onClick={() => setAreRepliesOpen((current) => !current)}
              className={cn(
                "mt-1 inline-flex h-7 cursor-pointer items-center gap-1 rounded-full px-1.5 text-xs font-black text-foreground transition hover:bg-muted hover:text-brand",
                areRepliesOpen && (compact ? "ml-6" : "ml-8"),
              )}
              aria-expanded={areRepliesOpen}
            >
              {areRepliesOpen
                ? "Hide replies"
                : `Show ${replies.length} ${replies.length === 1 ? "reply" : "replies"}`}
              {areRepliesOpen ? (
                <ChevronUp className="size-3.5" aria-hidden="true" />
              ) : (
                <ChevronDown className="size-3.5" aria-hidden="true" />
              )}
            </button>
          </div>
        ) : null}
        </div>
      </div>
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
