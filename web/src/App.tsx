import { useEffect, useState } from "react";
import { ChevronDown, Download, History as HistoryIcon, Layers3, Play, Plus, RotateCw, Square, Timer } from "lucide-react";
import { api, clock, preview, type Config, type Run, type Spec, type Summary } from "./api";
import { Dialog, History, NewRun } from "./Dialogs";
import { Pipeline } from "./Pipeline";
import { Workspace, type Tab } from "./Workspace";

function Elapsed({ run }: { run: Run }) {
  const [time, setTime] = useState(run.elapsed);
  useEffect(() => {
    setTime(run.elapsed);
    if (run.status !== "running") return;
    const at = performance.now();
    const id = setInterval(() => setTime(run.elapsed + (performance.now() - at) / 1000), 250);
    return () => clearInterval(id);
  }, [run]);
  return <span className="timer"><Timer />{clock(time)}</span>;
}

export default function App() {
  const [config, configure] = useState<Config>();
  const [run, setRun] = useState<Run>();
  const [items, setItems] = useState<Summary[]>([]);
  const [dialog, show] = useState<"Run history" | "New run" | null>(null);
  const [tab, change] = useState<Tab>("Activity");
  const [filter, select] = useState("");
  const [error, report] = useState("");
  const [pending, setPending] = useState(false);

  async function attempt(action: () => Promise<void>) {
    report("");
    setPending(true);
    try { await action(); }
    catch (e) { report(e instanceof Error ? e.message : "Connection failed"); }
    finally { setPending(false); }
  }

  async function open(id: string) {
    const next = await api<Run>("runs/" + id);
    setRun(next);
    show(null);
    change("Activity");
    select("");
  }

  useEffect(() => {
    void attempt(async () => {
      const [options, history] = await Promise.all([api<Config>("config"), api<Summary[]>("runs")]);
      configure(options);
      if (history.length) await open(history[0].id);
      else setRun(preview(options.examples[0]));
    });
  }, []);

  useEffect(() => {
    if (run?.status !== "running") return;
    const id = run.id;
    const feed = new EventSource("/api/runs/" + id + "/events");
    feed.onmessage = event => {
      const next = JSON.parse(event.data) as Run;
      setRun(current => current?.id === id && current.status === "running" ? next : current);
      if (next.status !== "running") feed.close();
    };
    feed.onopen = () => report("");
    feed.onerror = () => report(feed.readyState === EventSource.CLOSED ?
      "Run unavailable. Reload the page." : "Stream disconnected. Reconnecting…");
    return () => feed.close();
  }, [run?.id, run?.status]);

  const start = (spec: Spec) => attempt(async () => {
    const next = await api<Summary>("runs", spec);
    await open(next.id);
  });
  const history = () => attempt(async () => {
    setItems(await api<Summary[]>("runs"));
    show("Run history");
  });
  const alert = error && <p className="error" role="alert">{error}</p>;
  if (!run || !config) return <div className="empty">
    {alert || "Opening workbench…"}{error && <button onClick={() => location.reload()}>Reload</button>}
  </div>;
  const live = run.status === "running";
  const repeat = run.example ? { example: run.example } : { title: run.title, brief: run.brief };

  return <>
    <header>
      <div className="brand"><Layers3 />AgentForge</div>
      <button className="history" aria-label="Run history" onClick={history} disabled={pending}>
        <HistoryIcon /><span>Run history</span><ChevronDown />
      </button>
      <span className="provider"><i />{run.example ? "Local demo" : config.model}</span>
      <button className="primary" onClick={() => { report(""); show("New run"); }} disabled={pending}>
        <Plus />New run
      </button>
    </header>
    <main>
      {!dialog && alert}
      <section className="overview">
        <div className="heading">
          <h1 dir="auto">{run.title}</h1>
          <span className={"status " + run.status}><i />{run.status}</span>
        </div>
        <p dir="auto">{run.brief}</p>
        <div className="actions">
          <Elapsed run={run} />
          {live ? <button className="bordered" disabled={pending}
            onClick={() => attempt(async () => { await api("runs/" + run.id + "/stop", {}); })}>
            <Square size={14} />Stop</button> :
            <button className="bordered" disabled={pending} onClick={() => start(repeat)}>
              {run.status === "ready" ? <><Play />Start demo</> : <><RotateCw />Run again</>}
            </button>}
          {run.status === "completed" &&
            <a className="bordered" href={"/api/runs/" + run.id + "/archive"}
              download={"agentforge-" + run.id.slice(0, 8) + ".zip"}><Download />Download ZIP</a>}
        </div>
      </section>
      {run.status === "failed" && <p className="error" role="alert">{run.events.at(-1)?.message}</p>}
      <Pipeline run={run} select={role => { select(role); change("Activity"); }} />
      <Workspace run={run} tab={tab} change={change} filter={filter} select={select} />
    </main>
    {dialog && <Dialog title={dialog} close={() => { show(null); report(""); }}>
      {alert}
      {dialog === "New run" ? <NewRun config={config} start={start} pending={pending} />
        : <History items={items} open={id => attempt(() => open(id))} />}
    </Dialog>}
  </>;
}
