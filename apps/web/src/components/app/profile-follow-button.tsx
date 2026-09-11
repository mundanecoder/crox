"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import { createProfileContactRequest } from "@/lib/crox-profile-contact-requests";
import {
  followProfile,
  getProfileRelationship,
  unfollowProfile,
  type ProfileRelationship,
} from "@/lib/crox-profile-follows";

type ProfileFollowButtonProps = {
  handle: string;
  profileUserId: string;
  initialFollowerCount: number;
};

export function ProfileFollowButton({
  handle,
  initialFollowerCount,
  profileUserId,
}: ProfileFollowButtonProps) {
  const { getToken, isSignedIn } = useAuth();
  const { user } = useCurrentCroxUser();
  const [relationship, setRelationship] = useState<ProfileRelationship | null>(null);
  const [hasRequestedContact, setHasRequestedContact] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isRequestingContact, setIsRequestingContact] = useState(false);

  const isOwnProfile = user?.id === profileUserId;
  const visibleRelationship = user && !isOwnProfile ? relationship : null;
  const followerCount = visibleRelationship?.follower_count ?? initialFollowerCount;

  useEffect(() => {
    let isCancelled = false;

    if (!isSignedIn || !user || isOwnProfile) return;

    async function loadRelationship() {
      try {
        const nextRelationship = await getProfileRelationship(handle, getToken);
        if (!isCancelled) {
          setRelationship(nextRelationship);
          setError(null);
        }
      } catch {
        if (!isCancelled) {
          setError("Follow state could not be loaded.");
        }
      }
    }

    void loadRelationship();
    return () => {
      isCancelled = true;
    };
  }, [getToken, handle, isOwnProfile, isSignedIn, user]);

  const buttonLabel = useMemo(() => {
    if (isSaving) return "Saving";
    return visibleRelationship?.is_following ? "Following" : "Follow";
  }, [isSaving, visibleRelationship?.is_following]);

  async function toggleFollow() {
    if (!isSignedIn || !user || isOwnProfile || isSaving) return;
    setIsSaving(true);
    setError(null);

    try {
      const nextRelationship = visibleRelationship?.is_following
        ? await unfollowProfile(handle, getToken)
        : await followProfile(handle, getToken);
      setRelationship(nextRelationship);
    } catch (nextError) {
      setError(
        nextError instanceof Error
          ? nextError.message
          : "Profile follow state could not be saved.",
      );
    } finally {
      setIsSaving(false);
    }
  }

  async function requestContact() {
    if (!isSignedIn || !user || isOwnProfile || isRequestingContact) return;
    setIsRequestingContact(true);
    setError(null);

    try {
      await createProfileContactRequest(
        handle,
        { message: "I would like to connect about public issue work." },
        getToken,
      );
      setHasRequestedContact(true);
    } catch (nextError) {
      setError(
        nextError instanceof Error
          ? nextError.message
          : "Contact request could not be sent.",
      );
    } finally {
      setIsRequestingContact(false);
    }
  }

  return (
    <div className="flex flex-col items-end gap-1.5">
      {!isOwnProfile ? (
        <div className="flex flex-wrap justify-end gap-2">
          <Button
            type="button"
            size="sm"
            variant={visibleRelationship?.is_following ? "secondary" : "default"}
            disabled={!user || isSaving}
            onClick={() => void toggleFollow()}
            className={`min-w-28 cursor-pointer rounded-lg disabled:cursor-not-allowed disabled:opacity-60 ${
              visibleRelationship?.is_following
                ? ""
                : "bg-brand text-primary-foreground hover:bg-brand/90"
            }`}
          >
            <Icon
              icon={
                visibleRelationship?.is_following
                  ? "material-symbols:check-rounded"
                  : "material-symbols:add-rounded"
              }
              className="size-4"
              aria-hidden="true"
            />
            {buttonLabel}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={!user || isRequestingContact || hasRequestedContact}
            onClick={() => void requestContact()}
            className="min-w-32 cursor-pointer rounded-lg disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Icon
              icon={
                hasRequestedContact
                  ? "material-symbols:mark-email-read-rounded"
                  : "material-symbols:outgoing-mail-rounded"
              }
              className="size-4"
              aria-hidden="true"
            />
            {hasRequestedContact
              ? "Requested"
              : isRequestingContact
                ? "Sending"
                : "Request contact"}
          </Button>
        </div>
      ) : null}
      <p className="text-right text-[11px] font-bold text-muted-foreground">
        {followerCount} {followerCount === 1 ? "follower" : "followers"}
      </p>
      {error ? (
        <p className="max-w-44 text-right text-[11px] font-semibold text-destructive">
          {error}
        </p>
      ) : null}
    </div>
  );
}
