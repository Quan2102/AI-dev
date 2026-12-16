import { authClient } from "./auth/client";
import { API_BASE_URL } from "./env";
import { ApiError } from "./http";
import type { QueuedDocument } from "./types";

export const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;
export const ACCEPTED = ".pdf,.docx,.pptx,.txt";

/** Quick local checks. The server repeats them against the actual content. */
export function checkFile(file: File): void {
  if (!/\.(pdf|docx|pptx|txt)$/i.test(file.name)) throw new ApiError(422, "unsupported_file");
  if (file.size === 0) throw new ApiError(422, "empty_file");
  if (file.size > MAX_UPLOAD_BYTES) throw new ApiError(413, "file_too_large");
}

/** XMLHttpRequest, because fetch cannot report upload progress. */
export async function uploadDocument(
  workspaceId: string,
  file: File,
  onProgress: (percent: number) => void,
): Promise<QueuedDocument> {
  checkFile(file);
  const token = await (await authClient()).accessToken();
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open("POST", `${API_BASE_URL}/api/v1/workspaces/${workspaceId}/documents`);
    if (token) request.setRequestHeader("Authorization", `Bearer ${token}`);
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100));
    };
    request.onerror = () => reject(new ApiError(0, "network"));
    request.onload = () => {
      let body: Record<string, unknown> = {};
      try {
        body = JSON.parse(request.responseText) as Record<string, unknown>;
      } catch {
        // A proxy may answer with something other than JSON.
      }
      if (request.status === 202) resolve(body as QueuedDocument);
      else {
        const code = typeof body.code === "string" ? body.code : "unknown";
        const requestId = typeof body.request_id === "string" ? body.request_id : null;
        reject(new ApiError(request.status, code, requestId));
      }
    };
    const form = new FormData();
    form.append("file", file);
    request.send(form);
  });
}
