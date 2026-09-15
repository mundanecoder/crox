import {
  croxApiErrorMessage,
  croxApiFetch,
  croxPublicApiFetch,
} from "@/lib/crox-api";

type GetToken = () => Promise<string | null>;

export type IssueVideoUpdateStatus =
  | "uploading"
  | "processing"
  | "moderating"
  | "published"
  | "review_required"
  | "submitted"
  | "approved"
  | "rejected"
  | "hidden"
  | "deleted"
  | "processing_failed";

export type IssueVideoUpdate = {
  id: string;
  issue_id: string;
  issue_slug: string;
  issue_title: string;
  issue_location: string;
  issue_topic: string;
  creator_user_id: string;
  creator_display_name: string;
  creator_handle: string | null;
  creator_avatar_url: string | null;
  title: string;
  caption: string;
  video_file_name: string;
  video_content_type: string;
  video_size_bytes: number;
  raw_object_key: string | null;
  processed_object_key: string | null;
  thumbnail_object_key: string | null;
  safety_frame_object_keys: string[];
  cdn_url: string | null;
  source_size_bytes: number | null;
  processed_size_bytes: number | null;
  video_width: number;
  video_height: number;
  duration_seconds: number | null;
  video_url: string | null;
  status: IssueVideoUpdateStatus;
  moderation_status: string | null;
  moderation_reason: string | null;
  processing_error: string | null;
  review_reason: string | null;
  published_at: string | null;
  report_count: number;
  report_escalated_at: string | null;
  report_escalation_reason: string | null;
  report_escalation_count: number;
  created_at: string;
  updated_at: string;
};

export type IssueVideoUpdateReportReason =
  | "false_or_misleading"
  | "wrong_issue"
  | "sensitive_or_private"
  | "harassment_or_abuse"
  | "spam"
  | "other";

export type IssueVideoUpdateReport = {
  id: string;
  video_update_id: string;
  issue_id: string;
  issue_slug: string;
  issue_title: string;
  reporter_user_id: string;
  reporter_display_name: string;
  reason: IssueVideoUpdateReportReason;
  message: string | null;
  created_at: string;
  updated_at: string;
};

export type IssueVideoUpdatePage = {
  items: IssueVideoUpdate[];
  total: number;
  limit: number;
  offset: number;
};

export type IssueVideoUpdateUpload = {
  video_update_id: string;
  upload_url: string;
  method: "PUT";
  headers: Record<string, string>;
  storage_key: string;
  expires_in_seconds: number;
};

export type VideoDimensions = {
  width: number;
  height: number;
};

export async function listVideoUpdates(params: { limit?: number; offset?: number } = {}) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 25));
  searchParams.set("offset", String(params.offset ?? 0));

  const response = await croxPublicApiFetch(`/api/v1/video-updates?${searchParams}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Video updates could not be loaded."),
    );
  }

  return (await response.json()) as IssueVideoUpdatePage;
}

export async function listMyVideoUpdates(
  getToken: GetToken,
  params: { limit?: number; offset?: number } = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 10));
  searchParams.set("offset", String(params.offset ?? 0));

  const response = await croxApiFetch(`/api/v1/video-updates/my?${searchParams}`, {
    cache: "no-store",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Your uploads could not be loaded."),
    );
  }

  return (await response.json()) as IssueVideoUpdatePage;
}

export async function listIssueVideoUpdates(slug: string) {
  const response = await croxPublicApiFetch(
    `/api/v1/issues/${slug}/video-updates`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Issue videos could not be loaded."),
    );
  }

  return (await response.json()) as IssueVideoUpdate[];
}

export async function uploadIssueVideoUpdate(
  slug: string,
  file: File,
  dimensions: VideoDimensions,
  getToken: GetToken,
  onProgress?: (percent: number) => void,
) {
  const contentType = file.type || "application/octet-stream";
  const upload = await createIssueVideoUpdateUploadUrl(
    slug,
    {
      file_name: file.name,
      content_type: contentType,
      size_bytes: file.size,
    },
    getToken,
  );

  const uploadResponse = await uploadFileWithProgress({
    url: upload.upload_url,
    method: upload.method,
    headers: upload.headers,
    body: file,
    onProgress,
  });

  if (!uploadResponse.ok) {
    throw new Error(uploadResponse.errorMessage ?? "Video could not be uploaded.");
  }

  return {
    video_update_id: upload.video_update_id,
    storage_key: upload.storage_key,
    file_name: file.name,
    content_type: contentType,
    size_bytes: file.size,
    video_width: dimensions.width,
    video_height: dimensions.height,
  };
}

export async function createIssueVideoUpdateUploadUrl(
  slug: string,
  payload: {
    file_name: string;
    content_type: string;
    size_bytes: number;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issues/${slug}/video-updates/upload-url`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Video upload could not be prepared."),
    );
  }

  return (await response.json()) as IssueVideoUpdateUpload;
}

export async function finalizeIssueVideoUpdate(
  videoUpdateId: string,
  payload: {
    title: string;
    caption: string;
    video_width: number;
    video_height: number;
    duration_seconds?: number;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/video-updates/${videoUpdateId}/finalize`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Video update could not be submitted."),
    );
  }

  return (await response.json()) as IssueVideoUpdate;
}

export async function reportIssueVideoUpdate(
  videoUpdateId: string,
  payload: {
    reason: IssueVideoUpdateReportReason;
    message: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/video-updates/${videoUpdateId}/reports`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Video update report could not be submitted."),
    );
  }

  return (await response.json()) as IssueVideoUpdateReport;
}

export async function deleteIssueVideoUpdate(
  videoUpdateId: string,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/video-updates/${videoUpdateId}`, {
    method: "DELETE",
    getToken,
    body: JSON.stringify({
      reason: "Uploader removed this clip from Croxz.",
    }),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Video update could not be deleted."),
    );
  }
}

export function readVideoDimensions(file: File) {
  return new Promise<VideoDimensions>((resolve, reject) => {
    const video = document.createElement("video");
    const url = URL.createObjectURL(file);
    video.preload = "metadata";
    video.onloadedmetadata = () => {
      URL.revokeObjectURL(url);
      resolve({
        width: video.videoWidth,
        height: video.videoHeight,
      });
    };
    video.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("Video metadata could not be read."));
    };
    video.src = url;
  });
}

function uploadFileWithProgress({
  url,
  method,
  headers,
  body,
  onProgress,
}: {
  url: string;
  method: string;
  headers: Record<string, string>;
  body: File;
  onProgress?: (percent: number) => void;
}) {
  return new Promise<{ ok: boolean; status: number; errorMessage?: string }>(
    (resolve, reject) => {
      const request = new XMLHttpRequest();

      request.open(method, url);
      Object.entries(headers).forEach(([key, value]) => {
        request.setRequestHeader(key, value);
      });

      request.upload.onprogress = (event) => {
        if (event.lengthComputable) {
          onProgress?.(Math.min(100, Math.round((event.loaded / event.total) * 100)));
        }
      };
      request.onerror = () => reject(new Error("Network error during upload."));
      request.ontimeout = () => reject(new Error("Upload timed out."));
      request.onload = () => {
        if (request.status >= 200 && request.status < 300) {
          onProgress?.(100);
          resolve({ ok: true, status: request.status });
          return;
        }
        resolve({ ok: false, status: request.status });
      };

      request.send(body);
    },
  );
}
