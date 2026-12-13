export const roles = ["Manager", "Architect", "Developer", "Reviewer", "Tester"] as const;
export type Role = typeof roles[number];
export type Example = { id: string; title: string; brief: string };
export type Config = { examples: Example[]; model: string | null };
export type Summary = {
  id: string;
  example: string | null;
  title: string;
  status: "running" | "stopped" | "failed" | "completed" | "ready";
};
export type Run = Summary & {
  brief: string;
  elapsed: number;
  role: Role;
  events: { time: number; role: Role; message: string }[];
  files: Record<string, string>;
  checks: { name: string; passed: boolean | null; log: string }[];
};
export type Spec = { example: string } | { title: string; brief: string };

export function clock(seconds: number) {
  return [Math.floor(seconds / 60), Math.floor(seconds % 60)]
    .map(n => String(n).padStart(2, "0")).join(":");
}

export function preview(example: Example): Run {
  return { ...example, example: example.id, status: "ready", role: "Manager",
    id: "", elapsed: 0, events: [], files: {}, checks: [] };
}

export async function api<T>(url: string, data?: Spec | {}): Promise<T> {
  const res = await fetch("/api/" + url, data ? {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-AgentForge": "1" },
    body: JSON.stringify(data),
  } : {});
  if (!res.ok) {
    const payload = await res.json().catch(() => ({}));
    throw new Error(typeof payload.detail === "string" ? payload.detail : "Request failed (" + res.status + ")");
  }
  return res.json();
}
