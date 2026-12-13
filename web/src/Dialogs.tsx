import { useEffect, useRef, useState, type ReactNode } from "react";
import { ArrowUpRight, Play, X } from "lucide-react";
import type { Config, Spec, Summary } from "./api";

export function Dialog({ title, children, close }: {
  title: string; children: ReactNode; close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current!;
    d.showModal();
    return () => d.close();
  }, []);
  return <dialog ref={ref} aria-labelledby="modal-heading" onCancel={close}
    onClick={e => { if (e.target === e.currentTarget) close(); }}>
    <div className="dialogBody">
      <div className="line"><h2 id="modal-heading">{title}</h2>
        <button aria-label="Close dialog" onClick={close}><X /></button></div>
      {children}
    </div>
  </dialog>;
}

export function NewRun({ config, start, pending }: {
  config: Config; start: (spec: Spec) => void; pending: boolean;
}) {
  const [key, choose] = useState(config.model ? "custom" : config.examples[0].id);
  const example = config.examples.find(item => item.id === key);
  return <form onSubmit={e => {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    start(example ? {example: key} : {title: String(data.get("title")), brief: String(data.get("brief"))});
  }}>
    <label>Project
      <select value={key} onChange={e => choose(e.target.value)}>
        {config.model && <option value="custom">Custom Python CLI · {config.model}</option>}
        {config.examples.map(item => <option key={item.id} value={item.id}>{item.title} · Local demo</option>)}
      </select>
    </label>
    {example ? <p>{example.brief}</p> : <>
      <label>Name<input name="title" required maxLength={70} dir="auto" placeholder="Markdown link checker" /></label>
      <label>Brief<textarea name="brief" rows={4} required minLength={10} maxLength={3000} dir="auto"
        placeholder="Describe the commands, inputs, and expected output." /></label>
      <p>The configured model receives your brief and project files. Leave out secrets. Output is checked but never executed.</p>
    </>}
    {example && <p className="hint">Local demos use bundled examples and run real tests without a model.
      {!config.model && <> Set <code>FORGE_MODEL</code> on the server to enable custom projects.</>}</p>}
    <button className="primary" type="submit" disabled={pending}><Play /> {example ? "Start demo" : "Start run"}</button>
  </form>;
}

export function History({ items, open }: { items: Summary[]; open: (id: string) => void }) {
  return items.length ? items.map(item =>
    <button className="past" key={item.id} onClick={() => open(item.id)}>
      <span>{item.title}<small>{item.id.slice(0, 8)} · {item.status}</small></span><ArrowUpRight />
    </button>) : <p>No runs yet.</p>;
}
