import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  Plus,
  FileText,
  Archive,
  ArrowRightLeft,
  Search,
  Fingerprint,
  Download,
  X,
  RefreshCw,
} from "lucide-react";
import "./style.css";
type Event = {
  time: string;
  action: string;
  file?: string;
  registry?: string;
  version?: number;
};
type Item = {
  id: string;
  version: number;
  checksum: string;
  data: {
    id: string;
    filename: string;
    owner: string;
    created: string;
    size: number;
    sha256: string;
    transfers: {
      previous: string;
      target: string;
      time: string;
      reason: string;
    }[];
  };
  audit: Event[];
  report?: {
    file: string;
    registry: string;
    version: number;
    uploaded: string;
  };
};
const root = "/api/evidence";
const date = (s: string) =>
  new Date(s).toLocaleString("en-GB", {
    dateStyle: "medium",
    timeStyle: "medium",
  });
function status(i: Item) {
  const r = i.report;
  return !r || r.version !== i.version
    ? "Pending"
    : r.file === "Tampered"
      ? "Tampered"
      : r.registry === "Matched"
        ? "Matched"
        : "Error";
}
async function request(path: string, options?: RequestInit) {
  const res = await fetch(path, options);
  const data = await res.json();
  if (!res.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check the submitted fields.",
    );
  return data;
}
function App() {
  const [items, set] = useState<Item[]>([]),
    [key, select] = useState(""),
    [error, fail] = useState(""),
    [busy, wait] = useState(false),
    [modal, show] = useState(""),
    [query, search] = useState(""),
    [past, history] = useState<Item>(),
    [tab, open] = useState("Integrity");
  const i = items.find((x) => x.data.id === key) || items[0],
    d = i?.data,
    path = root + "/" + d?.id,
    lastReport = i?.report,
    r = lastReport?.version === i?.version ? lastReport : undefined;
  function choose(k: string) {
    select(k);
    history(undefined);
    fail("");
    open("Integrity");
  }
  async function run(fn: () => Promise<void>) {
    wait(true);
    fail("");
    try {
      await fn();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  function refresh() {
    run(async () => {
      set(await request(root));
      history(undefined);
    });
  }
  useEffect(refresh, []);
  function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget),
      file = f.get("file") as File;
    run(async () => {
      const transfer = modal === "Transfer custody";
      const result: Item = await request(
        transfer
          ? path + "/transfer"
          : modal === "Verify file"
            ? path + "/verify"
            : root +
              "?" +
              new URLSearchParams({
                filename: file.name,
                owner: String(f.get("owner")),
              }),
        {
          method: "POST",
          headers: {
            "Content-Type": transfer
              ? "application/json"
              : "application/octet-stream",
          },
          body: transfer
            ? JSON.stringify({
                previous: d.owner,
                version: i.version,
                target: f.get("owner"),
                reason: f.get("reason"),
              })
            : file,
        },
      );
      set([result, ...items.filter((x) => x.data.id !== result.data.id)]);
      choose(result.data.id);
      show("");
      if (transfer) open("Custody");
    });
  }
  const button = (label: string, icon: React.ReactNode) => (
    <button
      disabled={busy}
      onClick={() => {
        fail("");
        show(label);
      }}
    >
      {icon}
      {label}
    </button>
  );
  return (
    <>
      <header>
        <div>
          <ShieldCheck size={31} />
          EvidenceVault<small>ED TEAM / LOCAL TESTNET</small>
        </div>
      </header>
      <main>
        <section>
          <div>
            <label>INVESTIGATION WORKSPACE</label>
            <h1>Evidence dashboard</h1>
          </div>
          {button("Register evidence", <Plus />)}
        </section>
        {error && !modal && <p role="alert">{error}</p>}
        <div className="grid">
          <aside>
            <section>
              <h3>Evidence ({items.length})</h3>
              <button
                className="quiet"
                aria-label="Refresh"
                onClick={refresh}
                disabled={busy}
              >
                <RefreshCw />
              </button>
            </section>
            <div className="search">
              <Search />
              <input
                placeholder="Search filename or TAR"
                value={query}
                onChange={(e) => search(e.target.value)}
              />
            </div>
            {items
              .filter((x) =>
                (x.data.filename + x.id)
                  .toLowerCase()
                  .includes(query.toLowerCase()),
              )
              .map((x) => (
                <button
                  disabled={busy}
                  className={"row " + (x === i ? "active" : "")}
                  key={x.data.id}
                  onClick={() => choose(x.data.id)}
                >
                  <FileText />
                  <div>
                    {x.data.filename}
                    <small>
                      {date(x.data.created)} · v{x.version}
                    </small>
                  </div>
                  <em className={status(x)}>{status(x)}</em>
                </button>
              ))}
          </aside>
          <article>
            {!d ? (
              <center>
                <Archive size={46} />
                <h2>{busy ? "Loading…" : "Your vault is empty"}</h2>Register a
                file to begin tracking its custody.
              </center>
            ) : (
              <>
                <section>
                  <h2>{d.filename}</h2>
                  <em className={status(i)}>{status(i)}</em>
                </section>
                <p>
                  {d.size} bytes · {date(d.created)} · Custodian{" "}
                  <b>{d.owner}</b>
                </p>
                <label>EVIDENCE ID</label>
                <code>{d.id}</code>
                <label>COMPELLIO TAR · VERSION {i.version}</label>
                <code>{i.id}</code>
                <nav>
                  {["Integrity", "Custody", "Local audit"].map((t) => (
                    <button
                      key={t}
                      className={tab === t ? "selected" : ""}
                      onClick={() => open(t)}
                    >
                      {t}
                    </button>
                  ))}
                </nav>
                {tab === "Integrity" ? (
                  <>
                    <label>REGISTERED SHA-256</label>
                    <code>{d.sha256}</code>
                    {r && (
                      <>
                        <label>LAST UPLOAD · VERSION {r.version}</label>
                        <code>{r.uploaded}</code>
                      </>
                    )}
                    <div className="checks">
                      <div>
                        File<b className={r?.file}>{r?.file || "Pending"}</b>
                      </div>
                      <div>
                        Registry
                        <b
                          className={
                            r && r.registry !== "Matched"
                              ? "Error"
                              : r?.registry
                          }
                        >
                          {r?.registry || "Pending"}
                        </b>
                      </div>
                      <div>
                        Blockchain<b>Not independently checked</b>
                      </div>
                    </div>
                    <section>
                      {button("Verify file", <Fingerprint />)}
                      {lastReport && (
                        <a href={path + "/report"} download>
                          <Download />
                          Report · v{lastReport.version}
                        </a>
                      )}
                    </section>
                  </>
                ) : tab === "Custody" ? (
                  <>
                    <section>
                      <h3>Registry versions</h3>
                      {button("Transfer custody", <ArrowRightLeft />)}
                    </section>
                    {[
                      {
                        target: d.transfers[0]?.previous || d.owner,
                        time: d.created,
                        reason: "Registration",
                        previous: "",
                      },
                      ...d.transfers,
                    ].map((t, n) => (
                      <div className="event" key={n}>
                        <b>
                          {t.previous && t.previous + " → "}
                          {t.target}
                        </b>{" "}
                        · {t.reason}
                        <small>{date(t.time)}</small>
                        <button
                          disabled={busy}
                          className="quiet"
                          onClick={() =>
                            run(async () => {
                              history(undefined);
                              history(
                                await request(path + "/history/" + (n + 1)),
                              );
                            })
                          }
                        >
                          Retrieve v{n + 1}
                        </button>
                      </div>
                    ))}
                    {past && (
                      <p>
                        Registry v{past.version} · {past.data.owner}
                        <code>{past.checksum}</code>
                      </p>
                    )}
                  </>
                ) : (
                  i.audit.map((a, n) => (
                    <div className="event" key={n}>
                      <b>{a.action}</b> {a.version && "v" + a.version}{" "}
                      {a.file &&
                        "· File " + a.file + " · Registry " + a.registry}
                      <small>{date(a.time)}</small>
                    </div>
                  ))
                )}
              </>
            )}
          </article>
        </div>
      </main>
      {modal && (
        <div className="shade">
          <form onSubmit={submit}>
            <section>
              <h2>{modal}</h2>
              <button
                type="button"
                disabled={busy}
                className="quiet"
                aria-label="Close"
                onClick={() => {
                  show("");
                  fail("");
                }}
              >
                <X />
              </button>
            </section>
            {modal !== "Verify file" && (
              <label>
                {modal === "Transfer custody"
                  ? "New custodian"
                  : "Responsible person"}
                <input name="owner" required maxLength={140} />
              </label>
            )}
            {modal === "Transfer custody" ? (
              <label>
                Reason
                <input name="reason" required maxLength={140} />
              </label>
            ) : (
              <label>
                Evidence file · up to 10 MiB
                <input type="file" name="file" required />
              </label>
            )}
            {error && <p role="alert">{error}</p>}
            <button disabled={busy}>{busy ? "Processing…" : modal}</button>
          </form>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
