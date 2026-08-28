"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { FormEvent, useState } from "react";

import { IssueAttachmentControls } from "@/components/app/issue-attachment-controls";
import {
  IssueLocationPicker,
  type IssueCoordinates,
} from "@/components/app/issue-location-picker";
import { Button } from "@/components/ui/button";
import { createIssueRequest } from "@/lib/crox-issue-requests";
import { cn } from "@/lib/utils";

const issueTypes = ["Floods", "Education", "Health", "Water", "Exams", "Governance", "Roads"];
const scopes = ["Locality", "District", "State", "India-wide"];

export function FeedComposer() {
  const { getToken } = useAuth();
  const [selectedTopic, setSelectedTopic] = useState("Education");
  const [selectedScope, setSelectedScope] = useState("District");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [location, setLocation] = useState("");
  const [coordinates, setCoordinates] = useState<IssueCoordinates | null>(null);
  const [evidenceNote, setEvidenceNote] = useState("");
  const [isMapOpen, setIsMapOpen] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function submitRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    if (title.trim().length < 8) {
      setErrorMessage("Add a clearer issue title.");
      return;
    }

    if (description.trim().length < 20) {
      setErrorMessage("Add a few more facts for moderators.");
      return;
    }

    if (location.trim().length < 2) {
      setErrorMessage("Add the place name.");
      return;
    }

    if (!coordinates) {
      setErrorMessage("Choose the issue location on the map.");
      setIsMapOpen(true);
      return;
    }

    setIsSubmitting(true);

    try {
      await createIssueRequest(
        {
          title: title.trim(),
          description: description.trim(),
          topic: selectedTopic.toLowerCase(),
          scope: selectedScope,
          location: location.trim(),
          latitude: Number(coordinates.latitude.toFixed(6)),
          longitude: Number(coordinates.longitude.toFixed(6)),
          evidence_note: evidenceNote.trim(),
        },
        getToken,
      );
      setTitle("");
      setDescription("");
      setLocation("");
      setCoordinates(null);
      setEvidenceNote("");
      setStatusMessage("Issue request submitted for review.");
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Could not submit this issue request.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="border-b border-border/35 bg-background px-4 py-4 dark:border-white/8">
      <form
        onSubmit={submitRequest}
        className="rounded-2xl bg-muted/14 p-3 ring-1 ring-border/25 dark:ring-white/8"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-2">
            <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-brand text-primary-foreground">
              <Icon icon="material-symbols:add-location-alt-rounded" className="size-4" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">Request a public issue</p>
              <p className="text-xs font-medium text-muted-foreground">
                Add the basic facts here. Moderators can review it next.
              </p>
            </div>
          </div>
          <Button
            type="submit"
            size="sm"
            className="h-8 bg-brand px-3 text-[11px] text-primary-foreground hover:bg-brand/90"
            disabled={isSubmitting}
          >
            <Icon icon="material-symbols:send-rounded" className="size-3.5" aria-hidden="true" />
            {isSubmitting ? "Submitting" : "Submit"}
          </Button>
        </div>

        <div className="mt-3 grid gap-2">
          <input
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Issue title"
            className="h-11 w-full rounded-xl bg-background/78 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus:ring-brand"
          />
          <textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={3}
            placeholder="What happened, who is affected, and what proof exists?"
            className="w-full resize-none rounded-xl bg-background/78 px-3 py-2.5 text-sm leading-5 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus:ring-brand"
          />
        </div>

        <div className="mt-3 grid gap-2 sm:grid-cols-[minmax(0,1fr)_9rem]">
          <input
            value={location}
            onChange={(event) => setLocation(event.target.value)}
            placeholder="Place name"
            className="h-10 w-full rounded-xl bg-background/78 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus:ring-brand"
          />
          <button
            type="button"
            onClick={() => setIsMapOpen((current) => !current)}
            className={cn(
              "inline-flex h-10 items-center justify-center gap-1.5 rounded-xl px-3 text-xs font-bold ring-1 transition",
              coordinates
                ? "bg-brand/10 text-brand ring-brand/20"
                : "bg-background/78 text-muted-foreground ring-border/30 hover:text-foreground",
            )}
          >
            <Icon icon="material-symbols:location-on-rounded" className="size-3.5" aria-hidden="true" />
            {coordinates ? "Pin set" : "Pick pin"}
          </button>
        </div>

        {isMapOpen ? (
          <IssueLocationPicker
            value={coordinates}
            onChange={setCoordinates}
            className="mt-3"
            mapClassName="h-[14rem] rounded-xl"
          />
        ) : null}

        <div className="mt-3 flex gap-1.5 overflow-x-auto pb-1">
          {issueTypes.map((topic) => (
            <button
              key={topic}
              type="button"
              onClick={() => setSelectedTopic(topic)}
              className={cn(
                "shrink-0 rounded-full px-3 py-1.5 text-[11px] font-bold ring-1 transition",
                selectedTopic === topic
                  ? "bg-brand text-primary-foreground ring-brand"
                  : "bg-background/72 text-muted-foreground ring-border/20 hover:text-foreground dark:ring-white/8",
              )}
            >
              {topic}
            </button>
          ))}
        </div>

        <div className="mt-3 grid gap-2 sm:grid-cols-[9rem_minmax(0,1fr)]">
          <select
            value={selectedScope}
            onChange={(event) => setSelectedScope(event.target.value)}
            className="h-10 rounded-xl bg-background/78 px-3 text-xs font-bold outline-none ring-1 ring-border/30 focus:ring-brand"
          >
            {scopes.map((scope) => (
              <option key={scope}>{scope}</option>
            ))}
          </select>
          <input
            value={evidenceNote}
            onChange={(event) => setEvidenceNote(event.target.value)}
            placeholder="Evidence note or source link"
            className="h-10 w-full rounded-xl bg-background/78 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus:ring-brand"
          />
        </div>

        <IssueAttachmentControls compact />

        {errorMessage ? (
          <p className="mt-3 rounded-xl bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
            {errorMessage}
          </p>
        ) : null}
        {statusMessage ? (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
            <span>{statusMessage}</span>
            <Link href="/requests" className="inline-flex items-center gap-1 rounded-lg px-2 py-1 hover:bg-brand/10">
              Track it
              <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5" aria-hidden="true" />
            </Link>
          </div>
        ) : null}

        <div className="mt-3 flex justify-end">
          <Link
            href="/request-issue"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-muted-foreground transition hover:text-brand"
          >
            Open full request page
            <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5" aria-hidden="true" />
          </Link>
        </div>
      </form>
    </section>
  );
}
