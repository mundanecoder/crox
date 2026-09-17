import {
  BookOpen,
  CircleEllipsis,
  Droplets,
  FileWarning,
  HeartPulse,
  Landmark,
  MapPinned,
  Scale,
  ShieldAlert,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type {
  IssueType,
  IssueUrgencyLevel,
  RoomIntent,
  RoomType,
} from "@/lib/issue-brief";

export type IssueStatus = "Evidence gathering" | "Moderator review" | "Action planned" | "Live hearing";

export type IssueRoom = {
  slug: string;
  title: string;
  topic: string;
  roomType?: RoomType;
  roomTypeLabel?: string;
  roomIntent?: RoomIntent;
  roomIntentLabel?: string | null;
  issueType?: IssueType | null;
  issueTypeLabel?: string;
  urgencyLevel?: IssueUrgencyLevel | null;
  whyNow?: string | null;
  publicInterestReason?: string | null;
  affectedGroups?: string[];
  affectedScope?: string | null;
  impactStartedAt?: string | null;
  isRecurring?: boolean | null;
  responsibleParties?: string[];
  priorComplaintReference?: string | null;
  officialDocumentNote?: string | null;
  desiredOutcomes?: string[];
  firstPublicAction?: string | null;
  supportingLinks?: string[];
  status: IssueStatus;
  scope: string;
  state?: string;
  district?: string;
  location: string;
  coordinates: string;
  lngLat: [number, number];
  summary: string;
  createdBy: string;
  createdByHandle: string;
  createdByAvatarUrl?: string;
  creatorProfileIsPublic: boolean;
  creatorRole: string;
  createdAt: string;
  image?: string;
  evidence: number;
  discussion: number;
  challenge: number;
  helpNeeded: string[];
  helpAssignments: Array<{
    helpType: string;
    userId: string;
    displayName: string;
    handle: string;
    status: "active" | "removed";
  }>;
  watcherCount: number;
  affectedCount: number;
  affected: string;
  supporters: string;
  needs: string[];
  accountable: string[];
  progress: string[];
  experts: string[];
  evidenceItems?: Array<{
    label: string;
    detail: string;
    status: "Verified" | "Under review" | "Needs source";
  }>;
  evidenceFiles?: Array<{
    id: string;
    type: "image" | "video" | "audio" | "document" | "other";
    fileName: string;
    contentType: string;
    sizeBytes: number;
    support: number;
    url?: string;
    createdAt: string;
  }>;
  legalUpdate?: {
    lawyer: string;
    title: string;
    detail: string;
  };
  expertUpdate?: {
    expert: string;
    title: string;
    detail: string;
  };
  meeting?: {
    title: string;
    time: string;
    status: "Scheduled" | "Live" | "Proposed";
  };
  activity?: Array<{
    label: string;
    time: string;
    status: "Verified" | "Review" | "Action";
  }>;
  challenges?: Array<{
    id: string;
    challenger: string;
    challengerHandle: string;
    reason: string;
    details: string;
    evidenceNote: string;
    time: string;
  }>;
  comments?: IssueComment[];
};

export type IssueComment = {
  id: string;
  authorUserId: string;
  author: string;
  authorHandle: string;
  authorAvatarUrl?: string;
  role: string;
  time: string;
  status: "Verified" | "Under review" | "Needs source" | "Deleted";
  body: string;
  support: number;
  evidenceRef?: string;
  replies?: IssueComment[];
};

export type CivicPost = {
  id: string;
  author: string;
  authorHandle: string;
  role: string;
  time: string;
  issueSlug: string;
  kind: "Evidence" | "Update" | "Legal note" | "Discussion";
  evidenceStatus?: "Verified" | "Under review" | "Needs source";
  evidenceAttachment?: {
    title: string;
    type: "Photo" | "Document" | "Location" | "Survey";
    image?: string;
    source: string;
  };
  body: string;
  metrics: {
    support: string;
    evidence: string;
    comments: string;
    challenge?: string;
    affected: string;
  };
};

export type CivicProfile = {
  handle: string;
  name: string;
  initials: string;
  role: string;
  verification: string;
  location: string;
  joined: string;
  bio: string;
  focus: string[];
  languages: string[];
  stats: Array<{ label: string; value: string }>;
  trust: {
    score: number;
    label: string;
  };
  contributions: Array<{
    title: string;
    detail: string;
    value: string;
  }>;
};

export type CurrentUserProfile = {
  name: string;
  handle: string;
  role: string;
  location: string;
  joined: string;
  bio: string;
  credits: {
    available: number;
    dailyLimit: number;
    usedToday: number;
    trustScore: number;
    nextUnlock: string;
  };
  stats: Array<{ label: string; value: string }>;
};

export type CreditActivity = {
  action: string;
  detail: string;
  value: string;
  tone: "positive" | "neutral";
};

export type MapRegion = {
  name: string;
  scope: string;
  issueCount: number;
  status: IssueStatus;
  topic: string;
  position: { x: number; y: number };
  color: string;
};

export const topicIcons: Record<string, LucideIcon> = {
  Floods: Droplets,
  Education: BookOpen,
  Health: HeartPulse,
  Water: Droplets,
  Exams: FileWarning,
  Governance: Landmark,
  Safety: ShieldAlert,
  Rights: Scale,
  Roads: MapPinned,
  Sanitation: Droplets,
  Jobs: FileWarning,
  Other: CircleEllipsis,
};

export const issueRooms: IssueRoom[] = [];
export const civicPosts: CivicPost[] = [];
export const civicProfiles: CivicProfile[] = [];
export const mapRegions: MapRegion[] = [];
export const userProfile: CurrentUserProfile | null = null;
export const creditActivity: CreditActivity[] = [];

export function getIssueRoom(slug: string) {
  return issueRooms.find((issue) => issue.slug === slug);
}

export function getCivicProfile(handle: string) {
  return civicProfiles.find((profile) => profile.handle === handle);
}
