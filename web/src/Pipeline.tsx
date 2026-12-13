import { memo, type CSSProperties } from "react";
import { Boxes, Check, ClipboardList, CodeXml, FlaskConical, ScanSearch } from "lucide-react";
import { roles, type Role, type Run } from "./api";

const icons = [ClipboardList, Boxes, CodeXml, ScanSearch, FlaskConical];
const active = ["Planning", "Designing", "Writing code", "Reviewing", "Testing"];
export const colors = ["#b395ff", "#6dbbff", "#ff9563", "#f398c5", "#68e2c4"];

const Wave = memo(function Wave({ n, lit, live }: { n: number; lit: boolean; live: boolean }) {
  const gradient = "flow" + n;
  return <svg className={`wave ${lit ? "lit" : ""} ${live ? "live" : ""}`}
    aria-hidden viewBox="0 0 300 150" preserveAspectRatio="none">
    <defs>
      <linearGradient id={gradient}>
        <stop stopColor={colors[n]} />
        <stop offset="100%" stopColor={colors[n + 1]} />
      </linearGradient>
    </defs>
    {Array.from({ length: 28 }, (_, j) => {
      const t = j / 27;
      const sign = n % 2 ? -1 : 1;
      const a = sign * (42 + n * 2);
      const d = `M0 75 C90 ${75 - a * (t - .5)} 85 ${75 + a * Math.sin(t * 3.8)} 150 ${75 + a * (t - .55)}
        S220 ${75 - a * Math.cos(t * 4.1)} 300 75`;
      return <path key={j} d={d} stroke={lit ? "url(#" + gradient + ")" : "#606778"}
        style={{ animationDelay: -t * 5 + "s" }} />;
    })}
  </svg>;
});

export function Pipeline({ run, select }: { run: Run; select: (role: Role) => void }) {
  const idx = roles.indexOf(run.role);
  return <section className="canvas" aria-label="Agent workflow">
    <div className="pipeline">
      {roles.map((role, n) => {
        const done = n < idx || run.status === "completed";
        const busy = n === idx && run.status === "running";
        const failed = n === idx && run.status === "failed";
        const status = done ? "Completed" : busy ? active[n] : failed ? "Failed"
          : n === idx && run.status === "stopped" ? "Stopped" : "Waiting";
        const Icon = icons[n];
        return <div key={role} className="stage" style={{ "--tone": colors[n] } as CSSProperties}>
          {n < 4 && <Wave n={n} lit={done} live={n === idx - 1 && run.status === "running"} />}
          <button className={`agent ${busy ? "busy" : ""} ${failed ? "broken" : ""}`}
            title={"View " + role + " activity"} onClick={() => select(role)}>
            <span className="dial">
              <Icon size={40} strokeWidth={1.7} />
              {done && <span className="check"><Check size={15} strokeWidth={3} /></span>}
            </span>
            <span className="identity"><strong>{role}</strong><span>{status}</span></span>
          </button>
        </div>;
      })}
    </div>
  </section>;
}
