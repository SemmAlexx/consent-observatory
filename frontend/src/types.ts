export type RunStatus =
  | "queued"
  | "running"
  | "completed"
  | "cancelled"
  | "failed"
  | "interrupted";
export interface CatalogTarget {
  id: string;
  name: string;
  description: string;
  url: string;
}
export interface Cookie {
  name: string;
  domain: string;
  path: string;
  httpOnly: boolean;
  secure: boolean;
  sameSite: string;
  category: string;
}
export interface Snapshot {
  cookies: Cookie[];
  cookie_count: number;
  analytics_cookies: number;
  storage: { localStorageKeys: string[]; sessionStorageKeys: string[] };
  network: {
    url: string;
    method: string;
    kind: string;
    phase: string;
    signal: boolean;
  }[];
  signal_requests: number;
  blocked_requests: { url: string }[];
  banner_visible: boolean;
  screenshot: string;
}
export interface Branch {
  before: Snapshot | null;
  after: Snapshot | null;
  action: { status: string };
}
export interface Finding {
  code: string;
  level: string;
  title: string;
  detail: string;
}
export interface Target extends CatalogTarget {
  status: string;
  branches: Partial<Record<"accept" | "reject", Branch>>;
  findings: Finding[];
}
export interface Run {
  id: string;
  status: RunStatus;
  created_at: string;
  finished_at: string | null;
  target_ids: string[];
  progress: {
    completed_branches: number;
    total_branches: number;
    step: string;
    target_id: string | null;
    choice: string | null;
  };
  results: { targets: Target[] };
  error: string | null;
  cancel_requested: boolean;
  reports_ready: boolean;
}

export const active = (run: Run | null) =>
  !!run && ["queued", "running"].includes(run.status);
export const label = (status: string) =>
  ({
    expected: "Matched pattern",
    review: "Needs review",
    inconclusive: "Inconclusive",
    pending: "Not observed",
    partial: "Partial evidence",
    running: "In progress",
    queued: "Queued",
    completed: "Completed",
    cancelled: "Cancelled",
    failed: "Failed",
    interrupted: "Interrupted",
  })[status] || status.replaceAll("_", " ");
export const fileUrl = (id: string, file: string) =>
  `/api/runs/${encodeURIComponent(id)}/files/${encodeURIComponent(file)}`;
export const shortId = (run: Run) => run.id.slice(-6).toUpperCase();
export const date = (value: string) =>
  new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
