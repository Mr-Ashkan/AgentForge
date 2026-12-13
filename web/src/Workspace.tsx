import { useState } from "react";
import { Activity, Check, ChevronDown, Copy, FlaskConical, FolderClosed } from "lucide-react";
import { clock, roles, type Run } from "./api";
import { colors } from "./Pipeline";

const tabs = { Activity, Files: FolderClosed, Tests: FlaskConical };
export type Tab = keyof typeof tabs;

function Files({ run }: { run: Run }) {
  const [picked, pick] = useState("");
  const [message, setMessage] = useState("");
  const paths = Object.keys(run.files);
  const selected = paths.includes(picked) ? picked : paths[0];

  async function copy() {
    try {
      await navigator.clipboard.writeText(run.files[selected]);
      setMessage("Copied");
    } catch { setMessage("Select the code to copy it"); }
    setTimeout(() => setMessage(""), 2000);
  }

  if (!paths.length) return <p className="empty">Files appear after the Developer finishes.</p>;
  return <div className="editor">
    <div className="filebar">
      {paths.map(path => <button key={path} aria-pressed={path === selected}
        onClick={() => pick(path)}>{path}</button>)}
      <button className="copy" aria-label="Copy file" onClick={copy}>
        {message === "Copied" ? <Check /> : <Copy />} {message || "Copy"}
      </button>
    </div>
    <pre tabIndex={0}><code>{run.files[selected]}</code></pre>
  </div>;
}

function Tests({ run }: { run: Run }) {
  if (!run.checks.length) return <p className="empty">
    {run.status === "failed" || run.status === "stopped" ? "No checks recorded." :
      run.example ? "Unit test results appear after review." : "Static checks only. Model code is never executed here."}
  </p>;
  return <div>{run.checks.map(check => <section key={check.name} className="result">
    <h3>{check.name} <span className={check.passed === null ? "" : check.passed ? "success" : "failure"}>
      {check.passed === null ? "Not run" : check.passed ? "Passed" : "Failed"}</span></h3>
    <pre>{check.log}</pre>
  </section>)}</div>;
}

interface Props {
  run: Run;
  tab: Tab;
  change: (t: Tab) => void;
  filter: string;
  select: (s: string) => void;
}

export function Workspace({ run, tab, change, filter, select }: Props) {
  const filtered = run.events.filter(event => !filter || filter === event.role);
  return <section className="workspace">
    <div className="toolbar">
      <nav aria-label="Run details">
        {(Object.keys(tabs) as Tab[]).map(name => {
          const Icon = tabs[name];
          return <button key={name} onClick={() => change(name)} aria-pressed={tab === name}>
            <Icon /> {name}
          </button>;
        })}
      </nav>
      {tab === "Activity" && <div className="filter">
        <select aria-label="Filter by agent" value={filter} onChange={e => select(e.target.value)}>
          <option value="">All agents</option>
          {roles.map(role => <option key={role}>{role}</option>)}
        </select>
        <ChevronDown />
      </div>}
    </div>
    {tab === "Files" && <Files key={run.id} run={run} />}
    {tab === "Tests" && <Tests run={run} />}
    {tab === "Activity" && <ol className="log" aria-live="polite">
      {!filtered.length && <li className="empty">
        {run.status === "ready" ? "Start the demo to follow each handoff." : "No events yet."}</li>}
      {filtered.map((event, i) => <li className="event" key={i}>
        <time>{clock(event.time)}</time>
        <b style={{color: colors[roles.indexOf(event.role)]}}>{event.role}</b>
        <span dir="auto">{event.message}</span>
      </li>)}
    </ol>}
  </section>;
}
