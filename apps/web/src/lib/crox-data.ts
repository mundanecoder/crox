import {
  BookOpen,
  Droplets,
  FileWarning,
  HeartPulse,
  Landmark,
  MapPinned,
  Scale,
  ShieldAlert,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

export type IssueStatus = "Evidence gathering" | "Moderator review" | "Action planned" | "Live hearing";

export type IssueRoom = {
  slug: string;
  title: string;
  topic: string;
  status: IssueStatus;
  scope: string;
  location: string;
  coordinates: string;
  lngLat: [number, number];
  summary: string;
  createdBy: string;
  createdByHandle: string;
  creatorRole: string;
  createdAt: string;
  image?: string;
  evidence: number;
  discussion: number;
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
  comments?: IssueComment[];
};

export type IssueComment = {
  id: string;
  author: string;
  authorHandle: string;
  role: string;
  time: string;
  status: "Verified" | "Under review" | "Needs source";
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
};

export const issueRooms: IssueRoom[] = [
  {
    slug: "assam-flood-response",
    title: "Assam has been hit by severe floods again",
    topic: "Floods",
    status: "Evidence gathering",
    scope: "State / Assam",
    location: "Barpeta, Assam",
    coordinates: "26.3220, 91.0063",
    lngLat: [91.0063, 26.322],
    summary:
      "Affected families are submitting photos, relief gaps, shelter status, and official response records in one public room.",
    createdBy: "N. Deka",
    createdByHandle: "n-deka",
    creatorRole: "Civic reporter",
    createdAt: "2h ago",
    image: "/issues/assam-floods.jpeg",
    evidence: 86,
    discussion: 412,
    affected: "2.4k",
    supporters: "8.2k",
    needs: ["Relief volunteers", "Flood expert", "Legal note", "District verifier"],
    accountable: ["District disaster authority", "Water resources department", "Local ward officials"],
    progress: [
      "Issue requested by citizens",
      "Duplicate check completed",
      "Evidence quality under review",
      "Department response pending",
    ],
    experts: ["Flood management expert", "Legal aid volunteer", "Local relief coordinator"],
    evidenceItems: [
      {
        label: "Flood photos",
        detail: "Road and shelter photos include timestamps and approximate coordinates.",
        status: "Verified",
      },
      {
        label: "Relief list",
        detail: "Family count is being checked against ward volunteer notes.",
        status: "Under review",
      },
      {
        label: "Department reply",
        detail: "Response request sent to district disaster authority.",
        status: "Needs source",
      },
    ],
    legalUpdate: {
      lawyer: "Legal aid volunteer",
      title: "Relief duty note",
      detail:
        "The room needs official complaint IDs and shelter access details before a stronger legal route is suggested.",
    },
    expertUpdate: {
      expert: "Flood management expert",
      title: "Priority evidence",
      detail:
        "Add water-level photos from the same points every 12 hours to prove change over time.",
    },
    meeting: {
      title: "Flood relief evidence review",
      time: "Today · 8:30 PM",
      status: "Scheduled",
    },
    activity: [
      { label: "Two photos verified", time: "18m", status: "Verified" },
      { label: "Shelter capacity claim under review", time: "41m", status: "Review" },
      { label: "Volunteer call scheduled", time: "1h", status: "Action" },
    ],
    comments: [
      {
        id: "assam-c1",
        author: "N. Deka",
        authorHandle: "n-deka",
        role: "Civic reporter",
        time: "22m",
        status: "Verified",
        body:
          "Photo set 03 shows the school approach road still under water. The same stretch was marked on the map and matched with the ward location.",
        support: 84,
        evidenceRef: "Flooded approach road photo set",
        replies: [
          {
            id: "assam-c1-r1",
            author: "R. Kumari",
            authorHandle: "r-kumari",
            role: "Affected citizen",
            time: "14m",
            status: "Under review",
            body:
              "Can we add whether ambulance access is blocked after 6 PM? That is when families are struggling the most.",
            support: 19,
          },
          {
            id: "assam-c1-r2",
            author: "Student Rights Desk",
            authorHandle: "student-rights-desk",
            role: "Moderator verified desk",
            time: "8m",
            status: "Verified",
            body:
              "Yes. Add time-specific notes as evidence, but keep medical details private.",
            support: 31,
          },
        ],
      },
      {
        id: "assam-c2",
        author: "F. Patel",
        authorHandle: "f-patel",
        role: "Community volunteer",
        time: "1h",
        status: "Needs source",
        body:
          "Someone mentioned relief supplies were delayed by contractor handling. Need an official source or complaint copy before naming anyone.",
        support: 42,
      },
    ],
  },
  {
    slug: "neet-paper-leak-review",
    title: "NEET paper leak accountability tracker",
    topic: "Exams",
    status: "Moderator review",
    scope: "India-wide",
    location: "Multiple states",
    coordinates: "India-wide evidence",
    lngLat: [78.9629, 22.5937],
    summary:
      "Students and guardians collect verified timelines, court updates, exam-centre reports, and official notices without turning the room into rumor.",
    createdBy: "A. Sharma",
    createdByHandle: "a-sharma",
    creatorRole: "Student rights volunteer",
    createdAt: "5h ago",
    image: "/issues/classroom.jpeg",
    evidence: 143,
    discussion: 980,
    affected: "18k",
    supporters: "42k",
    needs: ["Education lawyer", "Document verifier", "Student moderators"],
    accountable: ["Testing agency", "Education ministry", "Exam-centre contractors"],
    progress: [
      "Nationwide issue requested",
      "Cross-state duplicates linked",
      "Legal sources being reviewed",
      "Moderator approval in progress",
    ],
    experts: ["Education policy analyst", "Public-interest lawyer"],
    evidenceItems: [
      {
        label: "Court timeline",
        detail: "Dates are linked to public filings and official notices.",
        status: "Verified",
      },
      {
        label: "Student statements",
        detail: "Personal details are being redacted before public display.",
        status: "Under review",
      },
      {
        label: "Centre-level claim",
        detail: "Needs official centre reference before it can be used.",
        status: "Needs source",
      },
    ],
    legalUpdate: {
      lawyer: "Public-interest lawyer",
      title: "Use verified documents only",
      detail:
        "The room should separate court filings, official notices, and student impact statements from unverified claims.",
    },
    expertUpdate: {
      expert: "Education policy analyst",
      title: "National scope justified",
      detail:
        "Cross-state impact is visible, but local claims still need state-wise evidence buckets.",
    },
    meeting: {
      title: "Student evidence sorting session",
      time: "Tomorrow · 7:00 PM",
      status: "Proposed",
    },
    activity: [
      { label: "Court notice marked verified", time: "42m", status: "Verified" },
      { label: "Duplicate state rooms linked", time: "2h", status: "Action" },
      { label: "Student claims under review", time: "3h", status: "Review" },
    ],
    comments: [
      {
        id: "neet-c1",
        author: "A. Sharma",
        authorHandle: "a-sharma",
        role: "Student rights volunteer",
        time: "37m",
        status: "Verified",
        body:
          "I added the official notice timeline separately from student impact statements so users can inspect what is proven and what is testimony.",
        support: 310,
        evidenceRef: "Court and public notice timeline",
        replies: [
          {
            id: "neet-c1-r1",
            author: "Student Rights Desk",
            authorHandle: "student-rights-desk",
            role: "Moderator verified desk",
            time: "24m",
            status: "Verified",
            body:
              "Good. Keep centre-level accusations out until a document or court reference exists.",
            support: 141,
          },
        ],
      },
      {
        id: "neet-c2",
        author: "K. Meena",
        authorHandle: "k-meena",
        role: "Job aspirant",
        time: "2h",
        status: "Under review",
        body:
          "Can this room include exam-result delay patterns too, or should that remain a separate jobs/exam room?",
        support: 98,
      },
    ],
  },
  {
    slug: "bengaluru-water-contamination",
    title: "Contaminated drinking water reported in three lanes",
    topic: "Water",
    status: "Action planned",
    scope: "Ward / Bengaluru",
    location: "Bengaluru, Karnataka",
    coordinates: "12.9716, 77.5946",
    lngLat: [77.5946, 12.9716],
    summary:
      "Residents are comparing lab reports, complaint IDs, ward engineer replies, and tanker dependency data.",
    createdBy: "M. Rao",
    createdByHandle: "m-rao",
    creatorRole: "Local verifier",
    createdAt: "1d ago",
    image: "/issues/open-drain.jpeg",
    evidence: 34,
    discussion: 128,
    affected: "890",
    supporters: "1.7k",
    needs: ["Water quality expert", "RTI volunteer"],
    accountable: ["Ward engineer", "Water board", "Municipal health officer"],
    progress: ["Lab report uploaded", "Ward map marked", "Public meeting scheduled"],
    experts: ["Civil engineer", "Health worker"],
    evidenceItems: [
      {
        label: "Lab report",
        detail: "Uploaded report has date, sample location, and lab name.",
        status: "Verified",
      },
      {
        label: "Ward complaint IDs",
        detail: "Two resident complaint numbers need cross-checking.",
        status: "Under review",
      },
    ],
    expertUpdate: {
      expert: "Health worker",
      title: "Risk note added",
      detail:
        "Residents should document symptoms separately from water quality evidence to avoid mixing claims.",
    },
    meeting: {
      title: "Ward water quality discussion",
      time: "Friday · 6:30 PM",
      status: "Scheduled",
    },
    comments: [
      {
        id: "water-c1",
        author: "M. Rao",
        authorHandle: "m-rao",
        role: "Local verifier",
        time: "2h",
        status: "Verified",
        body:
          "The lab note is attached to lane 2. We still need a second sample from lane 3 before asking the ward office for a written response.",
        support: 66,
        evidenceRef: "Water sample location and lab note",
      },
    ],
  },
  {
    slug: "phc-night-staff-bihar",
    title: "Primary health centre has no night emergency staff",
    topic: "Health",
    status: "Live hearing",
    scope: "District / Bihar",
    location: "Madhubani, Bihar",
    coordinates: "26.3469, 86.0715",
    lngLat: [86.0715, 26.3469],
    summary:
      "Villagers are documenting closed-night incidents, duty rosters, ambulance delay logs, and referral burden.",
    createdBy: "R. Kumari",
    createdByHandle: "r-kumari",
    creatorRole: "Affected citizen",
    createdAt: "3d ago",
    evidence: 19,
    discussion: 76,
    affected: "14k",
    supporters: "3.1k",
    needs: ["Doctor note", "Health department contact", "Local translator"],
    accountable: ["District health office", "PHC administration", "Ambulance contractor"],
    progress: ["PHC issue approved", "Duty records requested", "Legal route pending"],
    experts: ["Public health expert", "Legal aid volunteer"],
    legalUpdate: {
      lawyer: "Legal aid volunteer",
      title: "Duty roster request",
      detail:
        "The next step is collecting duty rosters and ambulance delay logs before escalation.",
    },
    meeting: {
      title: "PHC access public hearing",
      time: "Live now",
      status: "Live",
    },
  },
  {
    slug: "daman-fishing-harbour-waste",
    title: "Fishing harbour waste is entering residential lanes",
    topic: "Sanitation",
    status: "Evidence gathering",
    scope: "Union territory / Daman and Diu",
    location: "Daman",
    coordinates: "20.3974, 72.8328",
    lngLat: [72.8328, 20.3974],
    summary:
      "Residents and fish workers are collecting drain photos, cleanup records, contractor details, and ward complaints before escalation.",
    createdBy: "F. Patel",
    createdByHandle: "f-patel",
    creatorRole: "Community volunteer",
    createdAt: "6h ago",
    image: "/issues/fishing-harbour.jpeg",
    evidence: 22,
    discussion: 91,
    affected: "1.1k",
    supporters: "2.8k",
    needs: ["Sanitation expert", "Ward verifier", "Contractor record"],
    accountable: ["Municipal council", "Harbour maintenance contractor", "Local sanitation office"],
    progress: [
      "Issue requested by residents",
      "Location photos being reviewed",
      "Contractor name pending",
      "Cleanup schedule requested",
    ],
    experts: ["Public health volunteer", "Municipal works reviewer"],
    evidenceItems: [
      {
        label: "Drain photos",
        detail: "Four visible waste points were submitted with timestamps.",
        status: "Under review",
      },
      {
        label: "Complaint IDs",
        detail: "Residents are adding official complaint numbers.",
        status: "Needs source",
      },
    ],
    meeting: {
      title: "Harbour cleanup evidence call",
      time: "Tomorrow · 8:00 PM",
      status: "Proposed",
    },
  },
  {
    slug: "mumbai-local-bridge-safety",
    title: "Pedestrian bridge damage near local station",
    topic: "Safety",
    status: "Action planned",
    scope: "City / Maharashtra",
    location: "Mumbai, Maharashtra",
    coordinates: "19.0760, 72.8777",
    lngLat: [72.8777, 19.076],
    summary:
      "Commuters are adding dated photos, inspection requests, footfall estimates, and agency replies for a clear safety record.",
    createdBy: "S. Khan",
    createdByHandle: "s-khan",
    creatorRole: "Daily commuter",
    createdAt: "9h ago",
    image: "/issues/mumbai-bridge.jpeg",
    evidence: 47,
    discussion: 203,
    affected: "7.6k",
    supporters: "11k",
    needs: ["Structural engineer", "Railway contact", "Local verifier"],
    accountable: ["Municipal corporation", "Railway authority", "Bridge maintenance contractor"],
    progress: [
      "Issue approved",
      "Photos grouped by date",
      "Inspection request drafted",
      "Public update planned",
    ],
    experts: ["Civil engineer", "Urban safety volunteer"],
    evidenceItems: [
      {
        label: "Bridge damage photos",
        detail: "Multiple dated photos show visible cracks and exposed edges.",
        status: "Verified",
      },
      {
        label: "Footfall estimate",
        detail: "Needs station-side count before final summary.",
        status: "Under review",
      },
    ],
    expertUpdate: {
      expert: "Civil engineer",
      title: "Inspection needed",
      detail:
        "Photos suggest visible deterioration, but structural claims need an official inspection note.",
    },
    meeting: {
      title: "Commuter safety room",
      time: "Saturday · 11:00 AM",
      status: "Scheduled",
    },
  },
  {
    slug: "odisha-school-toilets",
    title: "Government school toilets unusable for months",
    topic: "Education",
    status: "Moderator review",
    scope: "Block / Odisha",
    location: "Kendrapara, Odisha",
    coordinates: "20.5006, 86.4229",
    lngLat: [86.4229, 20.5006],
    summary:
      "Parents and students are submitting photos, attendance impact, repair requests, and school authority responses for duplicate review.",
    createdBy: "P. Nayak",
    createdByHandle: "p-nayak",
    creatorRole: "Parent volunteer",
    createdAt: "14h ago",
    image: "/issues/school-toilets.jpeg",
    evidence: 27,
    discussion: 93,
    affected: "420",
    supporters: "1.9k",
    needs: ["School verifier", "Block education contact", "Child safety note"],
    accountable: ["School administration", "Block education office", "Maintenance vendor"],
    progress: [
      "Issue request received",
      "Duplicate check pending",
      "Student privacy review active",
      "Evidence quality under review",
    ],
    experts: ["Education volunteer", "Child safety reviewer"],
    evidenceItems: [
      {
        label: "Infrastructure photos",
        detail: "Photos are accepted only after student faces and uniforms are removed.",
        status: "Under review",
      },
      {
        label: "Repair request",
        detail: "School authority response is still missing.",
        status: "Needs source",
      },
    ],
    expertUpdate: {
      expert: "Child safety reviewer",
      title: "Privacy first",
      detail:
        "Evidence can show infrastructure conditions but must not identify children.",
    },
  },
  {
    slug: "rajasthan-job-exam-delay",
    title: "Recruitment exam result delayed without clear timeline",
    topic: "Jobs",
    status: "Moderator review",
    scope: "State / Rajasthan",
    location: "Jaipur, Rajasthan",
    coordinates: "26.9124, 75.7873",
    lngLat: [75.7873, 26.9124],
    summary:
      "Applicants are collecting official notices, RTI drafts, timeline gaps, and candidate impact statements in one reviewed room.",
    createdBy: "K. Meena",
    createdByHandle: "k-meena",
    creatorRole: "Job aspirant",
    createdAt: "19h ago",
    image: "/issues/classroom.jpeg",
    evidence: 58,
    discussion: 346,
    affected: "9.8k",
    supporters: "16k",
    needs: ["RTI volunteer", "Employment lawyer", "Document verifier"],
    accountable: ["Recruitment board", "State department", "Exam vendor"],
    progress: [
      "Issue requested by applicants",
      "Official notices collected",
      "Moderator review active",
      "RTI path being drafted",
    ],
    experts: ["Employment rights lawyer", "Policy researcher"],
    evidenceItems: [
      {
        label: "Notice timeline",
        detail: "Official dates have been added from board announcements.",
        status: "Verified",
      },
      {
        label: "Candidate impact",
        detail: "Statements need location and application-cycle context.",
        status: "Under review",
      },
    ],
    legalUpdate: {
      lawyer: "Employment rights lawyer",
      title: "RTI path drafted",
      detail:
        "Applicants should ask for result-stage status, delay reason, and expected publication window.",
    },
  },
  {
    slug: "delhi-open-drain-school-route",
    title: "Open drain blocks the route to a government school",
    topic: "Governance",
    status: "Live hearing",
    scope: "Locality / Delhi",
    location: "East Delhi",
    coordinates: "28.6506, 77.3152",
    lngLat: [77.3152, 28.6506],
    summary:
      "Families are sharing route photos, complaint numbers, ward maps, and school access impact before the local online hearing.",
    createdBy: "I. Ali",
    createdByHandle: "i-ali",
    creatorRole: "Local verifier",
    createdAt: "1d ago",
    image: "/issues/open-drain.jpeg",
    evidence: 51,
    discussion: 188,
    affected: "1.1k",
    supporters: "4.4k",
    needs: ["Ward engineer", "School representative", "Ground photos"],
    accountable: ["Ward office", "Drainage department", "Local contractor"],
    progress: [
      "Issue approved",
      "Route mapped",
      "Public hearing live",
      "Department response pending",
    ],
    experts: ["Urban governance volunteer", "Legal aid coordinator"],
    evidenceItems: [
      {
        label: "Route photos",
        detail: "School route images are grouped by exact lane and time.",
        status: "Verified",
      },
      {
        label: "Ward complaint",
        detail: "Department acknowledgment is pending.",
        status: "Needs source",
      },
    ],
    legalUpdate: {
      lawyer: "Legal aid coordinator",
      title: "Local body response",
      detail:
        "The room needs complaint acknowledgment and safety-risk documentation before escalation.",
    },
    meeting: {
      title: "Ward discussion",
      time: "Live now",
      status: "Live",
    },
  },
  {
    slug: "gujarat-scholarship-delay",
    title: "Scholarship payments delayed for first-generation students",
    topic: "Education",
    status: "Evidence gathering",
    scope: "District / Gujarat",
    location: "Ahmedabad, Gujarat",
    coordinates: "23.0225, 72.5714",
    lngLat: [72.5714, 23.0225],
    summary:
      "Students are adding application screenshots, payment timelines, college confirmations, and helpdesk replies without exposing private IDs.",
    createdBy: "H. Desai",
    createdByHandle: "h-desai",
    creatorRole: "Student volunteer",
    createdAt: "2d ago",
    image: "/issues/classroom.jpeg",
    evidence: 64,
    discussion: 251,
    affected: "3.3k",
    supporters: "6.9k",
    needs: ["Student moderator", "Privacy reviewer", "Scholarship policy expert"],
    accountable: ["Scholarship department", "College nodal offices", "Payment vendor"],
    progress: [
      "Issue requested",
      "Private data redaction active",
      "Evidence grouped by college",
      "Department contact being verified",
    ],
    experts: ["Education policy analyst", "Data privacy volunteer"],
    evidenceItems: [
      {
        label: "Payment timeline",
        detail: "Application dates and college confirmations are grouped by institution.",
        status: "Verified",
      },
      {
        label: "Student screenshots",
        detail: "Private IDs are being removed before publication.",
        status: "Under review",
      },
    ],
    expertUpdate: {
      expert: "Data privacy volunteer",
      title: "Redaction required",
      detail:
        "Scholarship proof can be public only after account numbers and student IDs are hidden.",
    },
  },
];

export const civicPosts: CivicPost[] = [
  {
    id: "post-1",
    author: "N. Deka",
    authorHandle: "n-deka",
    role: "Civic reporter · Barpeta",
    time: "18m",
    issueSlug: "assam-flood-response",
    kind: "Evidence",
    evidenceStatus: "Verified",
    evidenceAttachment: {
      title: "Flooded approach road photo set",
      type: "Photo",
      image: "/issues/assam-floods.jpeg",
      source: "Timestamped citizen upload · location checked",
    },
    body: "Three families near the school approach road are still using boats. Coordinates and two photos were added to the flood response room.",
    metrics: { support: "1.2k", evidence: "86", comments: "214", affected: "2.4k" },
  },
  {
    id: "post-2",
    author: "Student Rights Desk",
    authorHandle: "student-rights-desk",
    role: "Moderator verified",
    time: "42m",
    issueSlug: "neet-paper-leak-review",
    kind: "Legal note",
    evidenceStatus: "Verified",
    evidenceAttachment: {
      title: "Court and public notice timeline",
      type: "Document",
      image: "/issues/classroom.jpeg",
      source: "Moderator verified public documents",
    },
    body: "Only verified court filings, official notices, and student impact statements are being accepted for the NEET room until the duplicate review closes.",
    metrics: { support: "12k", evidence: "143", comments: "980", affected: "18k" },
  },
  {
    id: "post-3",
    author: "M. Rao",
    authorHandle: "m-rao",
    role: "Local verifier · Bengaluru",
    time: "2h",
    issueSlug: "bengaluru-water-contamination",
    kind: "Update",
    evidenceStatus: "Verified",
    evidenceAttachment: {
      title: "Water sample location and lab note",
      type: "Document",
      image: "/issues/open-drain.jpeg",
      source: "Lab report uploaded · ward location linked",
    },
    body: "Lab report added. Two lanes show unsafe readings. Ward office acknowledgement is still pending.",
    metrics: { support: "740", evidence: "34", comments: "128", affected: "890" },
  },
  {
    id: "post-4",
    author: "F. Patel",
    authorHandle: "f-patel",
    role: "Community volunteer · Daman",
    time: "3h",
    issueSlug: "daman-fishing-harbour-waste",
    kind: "Evidence",
    evidenceStatus: "Under review",
    evidenceAttachment: {
      title: "Harbour drain photo cluster",
      type: "Photo",
      image: "/issues/fishing-harbour.jpeg",
      source: "Citizen photos · complaint IDs pending",
    },
    body: "Four drain points near the harbour were photographed with timestamps. Residents are adding complaint IDs before asking for a cleanup schedule.",
    metrics: { support: "620", evidence: "22", comments: "91", affected: "1.1k" },
  },
  {
    id: "post-5",
    author: "S. Khan",
    authorHandle: "s-khan",
    role: "Daily commuter · Mumbai",
    time: "5h",
    issueSlug: "mumbai-local-bridge-safety",
    kind: "Update",
    evidenceStatus: "Verified",
    evidenceAttachment: {
      title: "Bridge damage photos",
      type: "Photo",
      image: "/issues/mumbai-bridge.jpeg",
      source: "Dated commuter uploads · moderator checked",
    },
    body: "Commuters agreed to group bridge photos by date and location so the safety request does not become scattered across separate posts.",
    metrics: { support: "3.8k", evidence: "47", comments: "203", affected: "7.6k" },
  },
  {
    id: "post-6",
    author: "K. Meena",
    authorHandle: "k-meena",
    role: "Job aspirant · Rajasthan",
    time: "8h",
    issueSlug: "rajasthan-job-exam-delay",
    kind: "Discussion",
    evidenceStatus: "Needs source",
    evidenceAttachment: {
      title: "Recruitment delay claim",
      type: "Document",
      image: "/issues/classroom.jpeg",
      source: "Candidate reports · official source needed",
    },
    body: "Candidates are listing only official result notices, application dates, and verified impact statements until moderators finish duplicate review.",
    metrics: { support: "8.4k", evidence: "58", comments: "346", affected: "9.8k" },
  },
];

export const civicProfiles: CivicProfile[] = [
  {
    handle: "n-deka",
    name: "N. Deka",
    initials: "ND",
    role: "Civic reporter",
    verification: "Moderator verified profile",
    location: "Barpeta, Assam",
    joined: "Joined Aug 2026",
    bio: "Collects ground reports, flood photos, relief gaps, and official replies so affected families are not reduced to one temporary post.",
    focus: ["Floods", "Relief access", "Local governance", "Public records"],
    languages: ["Assamese", "English", "Hindi"],
    stats: [
      { label: "Evidence", value: "18" },
      { label: "Rooms", value: "6" },
      { label: "Helpful", value: "92%" },
      { label: "Credits", value: "74" },
    ],
    trust: {
      score: 92,
      label: "Strong local signal",
    },
    contributions: [
      {
        title: "Flood evidence accepted",
        detail: "Coordinates, photos, and shelter status passed moderator review.",
        value: "+12",
      },
      {
        title: "Duplicate linked",
        detail: "Connected a new complaint to the existing Assam flood room.",
        value: "+4",
      },
    ],
  },
  {
    handle: "a-sharma",
    name: "A. Sharma",
    initials: "AS",
    role: "Student rights volunteer",
    verification: "Identity checked · role under review",
    location: "Delhi / India-wide",
    joined: "Joined Aug 2026",
    bio: "Organizes student impact statements, official notices, and court-linked updates for exam accountability rooms.",
    focus: ["Exams", "Education", "Public funds", "Youth rights"],
    languages: ["Hindi", "English"],
    stats: [
      { label: "Evidence", value: "31" },
      { label: "Rooms", value: "3" },
      { label: "Helpful", value: "88%" },
      { label: "Credits", value: "68" },
    ],
    trust: {
      score: 88,
      label: "Reliable document contributor",
    },
    contributions: [
      {
        title: "Exam timeline cleaned",
        detail: "Separated verified notices from social media claims for moderator review.",
        value: "+10",
      },
      {
        title: "Student reports grouped",
        detail: "Helped link state-level claims into the national NEET tracker.",
        value: "+8",
      },
    ],
  },
  {
    handle: "student-rights-desk",
    name: "Student Rights Desk",
    initials: "SR",
    role: "Moderator verified desk",
    verification: "Collective profile",
    location: "India-wide",
    joined: "Joined Aug 2026",
    bio: "A reviewed civic desk for education, exam integrity, official circulars, and student-facing public interest updates.",
    focus: ["Exams", "Education", "Legal notes", "Official notices"],
    languages: ["English", "Hindi"],
    stats: [
      { label: "Evidence", value: "143" },
      { label: "Rooms", value: "4" },
      { label: "Helpful", value: "94%" },
      { label: "Credits", value: "120" },
    ],
    trust: {
      score: 94,
      label: "Moderator verified source",
    },
    contributions: [
      {
        title: "Legal source review",
        detail: "Marked court filings and official notices for the NEET room.",
        value: "+15",
      },
    ],
  },
  {
    handle: "m-rao",
    name: "M. Rao",
    initials: "MR",
    role: "Local verifier",
    verification: "Moderator verified profile",
    location: "Bengaluru, Karnataka",
    joined: "Joined Aug 2026",
    bio: "Checks ward-level evidence, public complaint IDs, lab reports, and local authority responses before rooms move forward.",
    focus: ["Water", "Sanitation", "Ward services", "Public health"],
    languages: ["Kannada", "English", "Hindi"],
    stats: [
      { label: "Evidence", value: "26" },
      { label: "Rooms", value: "5" },
      { label: "Helpful", value: "91%" },
      { label: "Credits", value: "81" },
    ],
    trust: {
      score: 91,
      label: "Verified local reviewer",
    },
    contributions: [
      {
        title: "Water report mapped",
        detail: "Added lab report references and lane-level location signals.",
        value: "+14",
      },
    ],
  },
  {
    handle: "r-kumari",
    name: "R. Kumari",
    initials: "RK",
    role: "Affected citizen",
    verification: "Basic identity checked",
    location: "Madhubani, Bihar",
    joined: "Joined Aug 2026",
    bio: "Documents health access failures and helps affected families share incident logs with context.",
    focus: ["Healthcare", "Ambulance access", "Rural services"],
    languages: ["Hindi", "Maithili"],
    stats: [
      { label: "Evidence", value: "9" },
      { label: "Rooms", value: "1" },
      { label: "Helpful", value: "84%" },
      { label: "Credits", value: "52" },
    ],
    trust: {
      score: 84,
      label: "Emerging local signal",
    },
    contributions: [
      {
        title: "PHC incident log",
        detail: "Shared night closure incidents and ambulance delay notes.",
        value: "+9",
      },
    ],
  },
  {
    handle: "f-patel",
    name: "F. Patel",
    initials: "FP",
    role: "Community volunteer",
    verification: "Basic identity checked",
    location: "Daman",
    joined: "Joined Aug 2026",
    bio: "Tracks sanitation complaints around coastal neighbourhoods and helps residents attach photos, locations, and official replies to one room.",
    focus: ["Sanitation", "Public health", "Local governance"],
    languages: ["Gujarati", "Hindi", "English"],
    stats: [
      { label: "Evidence", value: "11" },
      { label: "Rooms", value: "2" },
      { label: "Helpful", value: "81%" },
      { label: "Credits", value: "49" },
    ],
    trust: {
      score: 81,
      label: "Useful local contributor",
    },
    contributions: [
      {
        title: "Harbour photos grouped",
        detail: "Submitted timestamped sanitation photos across four drain points.",
        value: "+8",
      },
    ],
  },
  {
    handle: "s-khan",
    name: "S. Khan",
    initials: "SK",
    role: "Daily commuter",
    verification: "Basic identity checked",
    location: "Mumbai, Maharashtra",
    joined: "Joined Aug 2026",
    bio: "Documents public transport and pedestrian safety problems using photos, footfall notes, and agency response timelines.",
    focus: ["Safety", "Transport", "Infrastructure"],
    languages: ["Marathi", "Hindi", "English"],
    stats: [
      { label: "Evidence", value: "21" },
      { label: "Rooms", value: "2" },
      { label: "Helpful", value: "89%" },
      { label: "Credits", value: "63" },
    ],
    trust: {
      score: 89,
      label: "Strong commuter signal",
    },
    contributions: [
      {
        title: "Bridge safety record",
        detail: "Added dated photos and footfall notes for moderator review.",
        value: "+11",
      },
    ],
  },
  {
    handle: "p-nayak",
    name: "P. Nayak",
    initials: "PN",
    role: "Parent volunteer",
    verification: "Role under review",
    location: "Kendrapara, Odisha",
    joined: "Joined Aug 2026",
    bio: "Helps parents document school infrastructure problems while keeping student privacy protected.",
    focus: ["Education", "School safety", "Sanitation"],
    languages: ["Odia", "Hindi", "English"],
    stats: [
      { label: "Evidence", value: "13" },
      { label: "Rooms", value: "1" },
      { label: "Helpful", value: "86%" },
      { label: "Credits", value: "57" },
    ],
    trust: {
      score: 86,
      label: "Careful evidence contributor",
    },
    contributions: [
      {
        title: "School photos redacted",
        detail: "Submitted infrastructure photos without exposing student identities.",
        value: "+10",
      },
    ],
  },
  {
    handle: "k-meena",
    name: "K. Meena",
    initials: "KM",
    role: "Job aspirant",
    verification: "Identity checked · role under review",
    location: "Jaipur, Rajasthan",
    joined: "Joined Aug 2026",
    bio: "Organizes recruitment exam timelines, RTI questions, and candidate impact records around verified public information.",
    focus: ["Jobs", "Exams", "Public funds", "Youth rights"],
    languages: ["Hindi", "English"],
    stats: [
      { label: "Evidence", value: "24" },
      { label: "Rooms", value: "2" },
      { label: "Helpful", value: "87%" },
      { label: "Credits", value: "66" },
    ],
    trust: {
      score: 87,
      label: "Reliable timeline builder",
    },
    contributions: [
      {
        title: "Recruitment timeline built",
        detail: "Grouped notices, dates, and candidate impact in one review thread.",
        value: "+12",
      },
    ],
  },
  {
    handle: "i-ali",
    name: "I. Ali",
    initials: "IA",
    role: "Local verifier",
    verification: "Moderator verified profile",
    location: "East Delhi",
    joined: "Joined Aug 2026",
    bio: "Maps ward-level civic issues and helps families prepare clean evidence for moderated public discussions.",
    focus: ["Governance", "School access", "Sanitation", "Safety"],
    languages: ["Hindi", "English"],
    stats: [
      { label: "Evidence", value: "29" },
      { label: "Rooms", value: "4" },
      { label: "Helpful", value: "90%" },
      { label: "Credits", value: "72" },
    ],
    trust: {
      score: 90,
      label: "Verified ward signal",
    },
    contributions: [
      {
        title: "School route mapped",
        detail: "Added route context, complaint IDs, and family impact statements.",
        value: "+13",
      },
    ],
  },
  {
    handle: "h-desai",
    name: "H. Desai",
    initials: "HD",
    role: "Student volunteer",
    verification: "Basic identity checked",
    location: "Ahmedabad, Gujarat",
    joined: "Joined Aug 2026",
    bio: "Tracks scholarship delays using redacted student records, official helpdesk replies, and college confirmations.",
    focus: ["Education", "Scholarships", "Public funds"],
    languages: ["Gujarati", "Hindi", "English"],
    stats: [
      { label: "Evidence", value: "17" },
      { label: "Rooms", value: "2" },
      { label: "Helpful", value: "85%" },
      { label: "Credits", value: "59" },
    ],
    trust: {
      score: 85,
      label: "Privacy-aware contributor",
    },
    contributions: [
      {
        title: "Scholarship records redacted",
        detail: "Prepared screenshots and timelines without exposing private IDs.",
        value: "+9",
      },
    ],
  },
];

export const mapRegions: MapRegion[] = [
  {
    name: "Assam",
    scope: "State issue",
    issueCount: 12,
    status: "Evidence gathering",
    topic: "Floods",
    position: { x: 78, y: 36 },
    color: "oklch(64% 0.22 28)",
  },
  {
    name: "Bihar",
    scope: "District issue",
    issueCount: 8,
    status: "Live hearing",
    topic: "Health",
    position: { x: 62, y: 42 },
    color: "oklch(76% 0.16 84)",
  },
  {
    name: "Karnataka",
    scope: "Ward issue",
    issueCount: 6,
    status: "Action planned",
    topic: "Water",
    position: { x: 43, y: 72 },
    color: "oklch(72% 0.16 162)",
  },
  {
    name: "India-wide",
    scope: "National issue",
    issueCount: 1,
    status: "Moderator review",
    topic: "Exams",
    position: { x: 50, y: 50 },
    color: "var(--brand)",
  },
  {
    name: "Daman and Diu",
    scope: "Union territory issue",
    issueCount: 3,
    status: "Evidence gathering",
    topic: "Sanitation",
    position: { x: 34, y: 58 },
    color: "oklch(69.6% 0.17 162.48)",
  },
  {
    name: "Maharashtra",
    scope: "City issue",
    issueCount: 9,
    status: "Action planned",
    topic: "Safety",
    position: { x: 38, y: 62 },
    color: "oklch(63.7% 0.237 25.331)",
  },
  {
    name: "Delhi",
    scope: "Locality issue",
    issueCount: 7,
    status: "Live hearing",
    topic: "Governance",
    position: { x: 47, y: 30 },
    color: "oklch(68.5% 0.169 237.323)",
  },
];

export const userProfile = {
  name: "N. Deka",
  handle: "ndeka",
  role: "Civic reporter",
  location: "Barpeta, Assam",
  joined: "Joined Aug 2026",
  bio: "Collecting local evidence, flood reports, and official replies so public issues do not disappear after one post.",
  credits: {
    available: 74,
    dailyLimit: 100,
    usedToday: 26,
    trustScore: 92,
    nextUnlock: "Apply for Local Verifier review",
  },
  stats: [
    { label: "Supported", value: "42" },
    { label: "Evidence", value: "18" },
    { label: "Rooms", value: "6" },
    { label: "Trust", value: "92" },
  ],
};

export const creditActivity = [
  {
    action: "Evidence accepted",
    detail: "Flood photo and coordinates passed moderator review.",
    value: "+12",
    tone: "positive",
  },
  {
    action: "Joined discussion",
    detail: "Commented in Assam flood response room.",
    value: "-3",
    tone: "neutral",
  },
  {
    action: "Useful report",
    detail: "Two users marked your update as helpful.",
    value: "+6",
    tone: "positive",
  },
  {
    action: "Duplicate avoided",
    detail: "Linked a request to an existing room instead of opening a duplicate.",
    value: "+4",
    tone: "positive",
  },
];

export function getIssueRoom(slug: string) {
  return issueRooms.find((issue) => issue.slug === slug);
}

export function getCivicProfile(handle: string) {
  return civicProfiles.find((profile) => profile.handle === handle);
}
