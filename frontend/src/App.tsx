import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Icon } from "./icons";
import { active, date, fileUrl, label, shortId } from "./types";
import type { CatalogTarget, Run, Snapshot, Target } from "./types";

type View = "workspace" | "history" | "catalog";
type Phase = "before" | "accept" | "reject";

function Badge({ status }: { status: string }) {
  return (
    <span className={`badge ${status}`}>
      <span />
      {label(status)}
    </span>
  );
}

function Exports({ run }: { run: Run }) {
  return (
    <div className="exports" aria-label="Audit exports">
      {[
        ["report.html", "HTML report"],
        ["report.csv", "CSV"],
        ["results.json", "JSON"],
      ].map(([file, title]) =>
        run.reports_ready ? (
          <a
            key={file}
            href={fileUrl(run.id, file)}
            className={
              file === "report.html" ? "button small primary" : "button small"
            }
            download
          >
            <Icon name="download" size={14} />
            {title}
          </a>
        ) : (
          <button key={file} className="button small" disabled>
            {title}
          </button>
        ),
      )}
    </div>
  );
}

function Evidence({ run, target }: { run: Run; target: Target }) {
  const [phase, setPhase] = useState<Phase>("before");
  const [details, setDetails] = useState<"cookies" | "requests" | "storage">(
    "cookies",
  );
  useEffect(() => {
    setPhase("before");
  }, [target.id, run.id]);
  const branch =
    phase === "reject" ? target.branches.reject : target.branches.accept;
  const snapshot: Snapshot | null | undefined =
    phase === "before" ? branch?.before : branch?.after;
  const tabs: [Phase, string][] = [
    ["before", "Before choice"],
    ["accept", "After accept"],
    ["reject", "After reject"],
  ];
  return (
    <section className="evidence-panel card">
      <div className="section-heading">
        <div>
          <p className="eyebrow">BROWSER EVIDENCE</p>
          <h2>{target.name}</h2>
          <p className="subtle">
            Accept and reject are observed in separate fresh sessions.
          </p>
        </div>
        <Badge status={target.status} />
      </div>
      <div className="phase-tabs" role="tablist" aria-label="Observation phase">
        {tabs.map(([id, title]) => (
          <button
            key={id}
            role="tab"
            aria-selected={phase === id}
            onClick={() => setPhase(id)}
          >
            {title}
          </button>
        ))}
      </div>
      <div className="evidence-stats">
        {[
          ["Observed cookies", snapshot?.cookie_count],
          ["Analytics cookies", snapshot?.analytics_cookies],
          ["Known signal requests", snapshot?.signal_requests],
          [
            "Banner visible",
            snapshot ? (snapshot.banner_visible ? "Yes" : "No") : undefined,
          ],
        ].map(([title, value]) => (
          <div key={title}>
            <strong>{value ?? "—"}</strong>
            <span>{title}</span>
          </div>
        ))}
      </div>
      {snapshot ? (
        <>
          <div className="capture-toolbar">
            <span>
              <span className="live-dot" />
              Actual Chromium capture
            </span>
            <span>
              1280 px ·{" "}
              {phase === "before"
                ? "Accept-flow baseline"
                : phase === "accept"
                  ? "Accept-flow result"
                  : "Reject-flow result"}
            </span>
          </div>
          <a
            href={fileUrl(run.id, snapshot.screenshot)}
            target="_blank"
            rel="noreferrer"
            className="capture-link"
            aria-label="Open full browser capture"
          >
            <img
              className="browser-capture"
              src={fileUrl(run.id, snapshot.screenshot)}
              alt={`${target.name}, ${phase} browser observation`}
            />
          </a>
          <div
            className="detail-tabs"
            role="tablist"
            aria-label="Evidence details"
          >
            {(["cookies", "requests", "storage"] as const).map((id) => (
              <button
                key={id}
                role="tab"
                aria-selected={details === id}
                onClick={() => setDetails(id)}
              >
                {id === "cookies"
                  ? "Cookies"
                  : id === "requests"
                    ? "Network requests"
                    : "Storage keys"}
              </button>
            ))}
          </div>
          {details === "cookies" && (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Cookie name</th>
                    <th>Fixture category</th>
                    <th>SameSite</th>
                    <th>HttpOnly</th>
                  </tr>
                </thead>
                <tbody>
                  {snapshot.cookies.map((cookie) => (
                    <tr key={cookie.name + cookie.path}>
                      <td>
                        <code>{cookie.name}</code>
                      </td>
                      <td>{cookie.category}</td>
                      <td>{cookie.sameSite}</td>
                      <td>{cookie.httpOnly ? "Yes" : "No"}</td>
                    </tr>
                  ))}
                  {!snapshot.cookies.length && (
                    <tr>
                      <td colSpan={4}>No cookies observed.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
          {details === "requests" && (
            <div className="network-list">
              {snapshot.network.length ? (
                snapshot.network.map((request, i) => (
                  <div key={i}>
                    <span className="method">{request.method}</span>
                    <code>{request.url}</code>
                    {request.signal && (
                      <span className="signal-tag">Known signal</span>
                    )}
                  </div>
                ))
              ) : (
                <p className="subtle">No requests observed in this phase.</p>
              )}
            </div>
          )}
          {details === "storage" && (
            <div className="storage-grid">
              <div>
                <h3>Local storage</h3>
                {snapshot.storage.localStorageKeys.length ? (
                  snapshot.storage.localStorageKeys.map((key) => (
                    <code key={key}>{key}</code>
                  ))
                ) : (
                  <p className="subtle">No keys observed.</p>
                )}
              </div>
              <div>
                <h3>Session storage</h3>
                {snapshot.storage.sessionStorageKeys.map((key) => (
                  <code key={key}>{key}</code>
                ))}
              </div>
            </div>
          )}
          <p className="privacy-note">
            <Icon name="shield" size={14} />
            Cookie/storage values, request headers, bodies and URL queries are
            excluded.
          </p>
        </>
      ) : (
        <div className="empty-evidence">
          <Icon name="history" size={30} />
          <h3>This phase has not been observed.</h3>
          <p>
            A dash means not collected, rather than zero. Start or finish the
            audit to see actual evidence.
          </p>
        </div>
      )}
      {!!target.findings.length && (
        <div className="findings">
          <h3>Observed findings</h3>
          {target.findings.map((finding) => (
            <div key={finding.code} className={`finding ${finding.level}`}>
              <Icon
                name={finding.level === "review" ? "warning" : "info"}
                size={18}
              />
              <div>
                <strong>{finding.title}</strong>
                <p>{finding.detail}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export default function App() {
  const [view, setView] = useState<View>("workspace");
  const [catalog, setCatalog] = useState<CatalogTarget[]>([]);
  const [chosen, setChosen] = useState<string[]>([]);
  const [runs, setRuns] = useState<Run[]>([]);
  const [runId, setRunId] = useState<string | null>(null);
  const [run, setRun] = useState<Run | null>(null);
  const [targetId, setTargetId] = useState("gated");
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [notice, setNotice] = useState("");
  const [connection, setConnection] = useState("");
  const [historyFilter, setHistoryFilter] = useState("all");
  const upload = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let mounted = true;
    api<{ targets: CatalogTarget[] }>("/api/catalog")
      .then((data) => {
        if (mounted) {
          setCatalog(data.targets);
          setChosen(data.targets.map((target) => target.id));
        }
      })
      .catch((error) => {
        if (mounted) setConnection(error.message);
      });
    return () => {
      mounted = false;
    };
  }, []);
  useEffect(() => {
    let mounted = true;
    api<{ runs: Run[] }>("/api/runs")
      .then((data) => {
        if (mounted) {
          setRuns(data.runs);
          if (data.runs[0]) setRunId(data.runs[0].id);
        }
      })
      .catch((error) => {
        if (mounted) setConnection(error.message);
      });
    return () => {
      mounted = false;
    };
  }, []);
  useEffect(() => {
    let mounted = true,
      pending = false;
    const refresh = async () => {
      if (pending) return;
      pending = true;
      try {
        const list = await api<{ runs: Run[] }>("/api/runs");
        const detail = runId ? await api<Run>("/api/runs/" + runId) : null;
        if (mounted) {
          setRuns(list.runs);
          if (detail) setRun(detail);
          setConnection("");
        }
      } catch (error) {
        if (mounted) setConnection((error as Error).message);
      } finally {
        pending = false;
      }
    };
    void refresh();
    const timer = setInterval(refresh, 750);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [runId]);

  const start = async () => {
    if (!chosen.length || busy) return;
    setBusy(true);
    setFormError("");
    setNotice("");
    try {
      const next = await api<Run>("/api/runs", { target_ids: chosen });
      setRun(next);
      setRunId(next.id);
      setTargetId(next.target_ids[0]);
      setView("workspace");
      setRuns((previous) => [
        next,
        ...previous.filter((row) => row.id !== next.id),
      ]);
    } catch (error) {
      setFormError((error as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const cancel = async () => {
    if (!run) return;
    setBusy(true);
    setFormError("");
    try {
      const next = await api<Run>("/api/runs/" + run.id + "/cancel", {});
      setRun(next);
      setNotice(
        next.status === "cancelled"
          ? "Audit cancelled. Available evidence is retained."
          : "Cancellation requested; the worker is closing the active observation.",
      );
    } catch (error) {
      setFormError((error as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const importFile = async (file: File | undefined) => {
    if (!file) return;
    setFormError("");
    setNotice("");
    if (file.size > 32768) {
      setFormError("Choose a CSV of at most 32 KiB.");
      return;
    }
    try {
      const parsed = await api<{
        target_ids: string[];
        duplicates_omitted: number;
      }>("/api/import", { csv: await file.text() });
      setChosen(parsed.target_ids);
      setNotice(
        `${parsed.target_ids.length} fixtures selected from CSV.${parsed.duplicates_omitted ? ` ${parsed.duplicates_omitted} duplicate rows omitted.` : ""}`,
      );
    } catch (error) {
      setFormError((error as Error).message);
    }
    if (upload.current) upload.current.value = "";
  };
  const inspect = (next: Run) => {
    setRun(next);
    setRunId(next.id);
    setTargetId(next.target_ids[0]);
    setView("workspace");
  };
  const targets = run?.results.targets || [];
  const target = targets.find((row) => row.id === targetId) || targets[0];
  const count = (status: string) =>
    targets.filter((row) => row.status === status).length;
  const progress = run
    ? Math.round(
        (run.progress.completed_branches /
          Math.max(1, run.progress.total_branches)) *
          100,
      )
    : 0;
  const filteredRuns = runs.filter(
    (row) =>
      historyFilter === "all" ||
      (historyFilter === "active" ? active(row) : row.status === historyFilter),
  );

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to workspace
      </a>
      <aside className="sidebar">
        <a className="logo" href="/" aria-label="AuditPilot home">
          <span className="logo-mark">
            <Icon name="shield" size={23} />
          </span>
          AuditPilot<span className="beta">DEMO</span>
        </a>
        <p className="sidebar-label">YOUR WORKSPACE</p>
        <nav aria-label="Workspace navigation">
          {(
            [
              ["workspace", "grid", "Overview"],
              ["history", "history", "Run history"],
              ["catalog", "flask", "Fixture catalog"],
            ] as const
          ).map(([id, icon, title]) => (
            <button
              key={id}
              className={view === id ? "nav-item selected" : "nav-item"}
              aria-current={view === id ? "page" : undefined}
              onClick={() => setView(id)}
            >
              <Icon name={icon} />
              {title}
              {id === "history" && (
                <span className="nav-count">{runs.length}</span>
              )}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="local-status">
            <span className="live-dot" />
            Local demo workspace
          </div>
          <p>
            Controlled targets.
            <br />
            Real browser observations.
          </p>
          <a href="/api/openapi.json" target="_blank" rel="noreferrer">
            API schema <Icon name="external" size={12} />
          </a>
          <a
            href="https://github.com/SemmAlexx/auditpilot"
            target="_blank"
            rel="noreferrer"
          >
            Source & setup <Icon name="external" size={12} />
          </a>
        </div>
      </aside>
      <main id="main-content" className="main-content">
        <div className="workspace-top">
          <div>
            <span className="crumb">Workspace</span>
            <span className="slash">/</span>
            {view === "workspace"
              ? "Overview"
              : view === "history"
                ? "Run history"
                : "Fixture catalog"}
          </div>
          <span className="mode-pill">
            <span />
            Bundled fixtures only
          </span>
        </div>
        {connection && (
          <div className="alert error" role="alert">
            <Icon name="warning" />
            {connection}
            <button
              aria-label="Reload workspace"
              onClick={() => location.reload()}
            >
              Reload
            </button>
          </div>
        )}
        <header className="page-header">
          <div>
            <p className="eyebrow">
              {view === "history"
                ? "YOUR OBSERVATION LOG"
                : view === "catalog"
                  ? "CONTROLLED LOCAL TARGETS"
                  : "BROWSER BEHAVIOR, MADE VISIBLE"}
            </p>
            <h1>
              {view === "history"
                ? "Every run, accounted for."
                : view === "catalog"
                  ? "Know what you are testing."
                  : "Consent behavior, with evidence."}
            </h1>
            <p>
              {view === "workspace"
                ? "Compare what a browser observes before and after a consent choice."
                : view === "history"
                  ? "Persistent local history, including cancelled and interrupted work."
                  : "Three synthetic pages with deliberately different consent behavior."}
            </p>
          </div>
          {view === "workspace" && (
            <button
              className="button primary run-button"
              onClick={start}
              disabled={busy || !chosen.length}
            >
              <Icon name="play" size={16} />
              {busy ? "Please wait…" : "Run audit"}
            </button>
          )}
        </header>
        <div className="scope-note">
          <Icon name="info" size={15} />
          Technical observations on controlled fixtures. This is not a legal
          compliance verdict.
        </div>
        {view === "catalog" ? (
          <div className="catalog-grid">
            {catalog.map((row) => (
              <section className="card catalog-card" key={row.id}>
                <span className="fixture-symbol">
                  <Icon name="flask" size={24} />
                </span>
                <h2>{row.name}</h2>
                <p>{row.description}</p>
                <code>{row.url}</code>
                <a
                  className="button"
                  href={row.url}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open local fixture <Icon name="external" size={14} />
                </a>
              </section>
            ))}
          </div>
        ) : view === "history" ? (
          <section className="card history-panel">
            <div className="section-heading">
              <div>
                <h2>Run history</h2>
                <p className="subtle">
                  {runs.length} recent local{" "}
                  {runs.length === 1 ? "run" : "runs"}
                </p>
              </div>
              <label className="history-filter">
                Status
                <select
                  aria-label="Filter history by status"
                  value={historyFilter}
                  onChange={(event) => setHistoryFilter(event.target.value)}
                >
                  {[
                    ["all", "All statuses"],
                    ["active", "Queued / running"],
                    ["completed", "Completed"],
                    ["cancelled", "Cancelled"],
                    ["failed", "Failed"],
                    ["interrupted", "Interrupted"],
                  ].map(([id, title]) => (
                    <option value={id} key={id}>
                      {title}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {filteredRuns.length ? (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Audit</th>
                      <th>Created</th>
                      <th>Targets</th>
                      <th>Status</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {filteredRuns.map((row) => (
                      <tr key={row.id}>
                        <td>
                          <strong>Audit {shortId(row)}</strong>
                        </td>
                        <td>{date(row.created_at)}</td>
                        <td>{row.target_ids.length}</td>
                        <td>
                          <Badge status={row.status} />
                        </td>
                        <td>
                          <button
                            className="text-button"
                            onClick={() => inspect(row)}
                          >
                            Inspect <Icon name="arrow" size={14} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-small">
                No runs match this view. Start an audit from Overview.
              </div>
            )}
          </section>
        ) : (
          <>
            <section className="card setup-card">
              <div className="setup-heading">
                <div>
                  <h2>Choose your targets</h2>
                  <p className="subtle">
                    Each choice flow starts in a clean browser session.
                  </p>
                </div>
                <div className="import-actions">
                  <a href="/api/demo.csv" className="text-button" download>
                    Sample CSV <Icon name="download" size={13} />
                  </a>
                  <button
                    className="button small"
                    onClick={() => upload.current?.click()}
                  >
                    <Icon name="upload" size={14} />
                    Import CSV
                  </button>
                  <input
                    ref={upload}
                    aria-label="Import target CSV"
                    type="file"
                    accept=".csv,text/csv"
                    hidden
                    onChange={(event) =>
                      void importFile(event.target.files?.[0])
                    }
                  />
                </div>
              </div>
              <div className="target-options">
                {catalog.map((row) => (
                  <label
                    className={`target-option ${chosen.includes(row.id) ? "checked" : ""}`}
                    key={row.id}
                  >
                    <input
                      type="checkbox"
                      checked={chosen.includes(row.id)}
                      onChange={() =>
                        setChosen((previous) =>
                          previous.includes(row.id)
                            ? previous.filter((id) => id !== row.id)
                            : [...previous, row.id],
                        )
                      }
                    />
                    <span>
                      <strong>{row.name.split(" · ")[1]}</strong>
                      <small>{row.description}</small>
                    </span>
                  </label>
                ))}
              </div>
              <p className="setup-foot">
                CSV imports accept the three URLs in the fixture catalog. No
                external websites are audited in this version.
              </p>
            </section>
            {formError && (
              <div className="alert error" role="alert">
                <Icon name="warning" />
                {formError}
                <button
                  aria-label="Dismiss error"
                  onClick={() => setFormError("")}
                >
                  <Icon name="close" size={14} />
                </button>
              </div>
            )}
            {notice && (
              <div className="alert notice" role="status">
                <Icon name="info" />
                {notice}
                <button
                  aria-label="Dismiss notification"
                  onClick={() => setNotice("")}
                >
                  <Icon name="close" size={14} />
                </button>
              </div>
            )}
            {!run ? (
              <section className="card empty-workspace">
                <div className="empty-orbit">
                  <Icon name="shield" size={38} />
                </div>
                <h2>Your first audit starts here.</h2>
                <p>
                  Select the bundled fixtures and run an actual Chromium audit.
                  <br />
                  Cookies, requests, storage keys and screenshots will appear
                  here.
                </p>
                <button
                  className="button primary"
                  onClick={start}
                  disabled={!chosen.length || busy}
                >
                  <Icon name="play" size={16} />
                  Run first audit
                </button>
              </section>
            ) : (
              <>
                <div className="run-heading">
                  <div>
                    <div className="run-title">
                      <h2>Audit {shortId(run)}</h2>
                      <Badge status={run.status} />
                    </div>
                    <p className="subtle">
                      {date(run.created_at)} · {run.target_ids.length} targets ·
                      separate accept/reject sessions
                    </p>
                  </div>
                  <div className="run-actions">
                    {active(run) && (
                      <button
                        className="button small danger"
                        onClick={cancel}
                        disabled={busy || run.cancel_requested}
                      >
                        {run.cancel_requested ? "Stopping…" : "Cancel audit"}
                      </button>
                    )}
                    <Exports run={run} />
                  </div>
                </div>
                {active(run) && (
                  <div className="progress-card" role="status">
                    <div>
                      <span className="spinner" />
                      <strong>
                        {run.cancel_requested
                          ? "Closing observation…"
                          : run.status === "queued"
                            ? "Waiting for the browser worker…"
                            : `${run.progress.step === "observing" ? "Observing" : "Checking"} ${run.progress.choice || ""} flow`}
                      </strong>
                      <span>
                        {run.progress.completed_branches} /{" "}
                        {run.progress.total_branches} flows completed
                      </span>
                    </div>
                    <progress
                      value={progress}
                      max="100"
                      aria-label="Completed choice flows"
                    />
                  </div>
                )}
                {run.error && (
                  <div className="alert error" role="alert">
                    <Icon name="info" />
                    {run.error}
                  </div>
                )}
                <div className="summary-grid">
                  <div className="summary-card">
                    <span className="summary-icon neutral">
                      <Icon name="flask" />
                    </span>
                    <span>
                      Targets selected<strong>{run.target_ids.length}</strong>
                    </span>
                  </div>
                  <div className="summary-card">
                    <span className="summary-icon expected">
                      <Icon name="check" />
                    </span>
                    <span>
                      Matched pattern
                      <strong data-testid="expected-count">
                        {count("expected")}
                      </strong>
                    </span>
                  </div>
                  <div className="summary-card">
                    <span className="summary-icon review">
                      <Icon name="warning" />
                    </span>
                    <span>
                      Needs review
                      <strong data-testid="review-count">
                        {count("review")}
                      </strong>
                    </span>
                  </div>
                  <div className="summary-card">
                    <span className="summary-icon inconclusive">
                      <Icon name="info" />
                    </span>
                    <span>
                      Inconclusive
                      <strong data-testid="inconclusive-count">
                        {count("inconclusive")}
                      </strong>
                    </span>
                  </div>
                </div>
                <div className="results-layout">
                  <section className="card target-list">
                    <div className="list-heading">
                      <h2>Inspected targets</h2>
                      <span>{targets.length}</span>
                    </div>
                    {targets.map((row) => (
                      <button
                        key={row.id}
                        className={`target-result ${target?.id === row.id ? "selected" : ""}`}
                        aria-label={`Inspect ${row.name}`}
                        aria-pressed={target?.id === row.id}
                        onClick={() => setTargetId(row.id)}
                      >
                        <span className="target-globe">
                          <Icon name="flask" size={17} />
                        </span>
                        <span className="target-result-copy">
                          <strong>{row.name.split(" · ")[1]}</strong>
                          <small>{new URL(row.url).pathname}</small>
                          <Badge status={row.status} />
                        </span>
                        <Icon name="arrow" size={14} />
                      </button>
                    ))}
                    <p className="target-list-note">
                      Categories use the configured fixture cookie names and
                      collector route.
                    </p>
                  </section>
                  {target && <Evidence run={run} target={target} />}
                </div>
              </>
            )}
          </>
        )}
        <footer className="page-footer">
          <span>
            <Icon name="shield" size={13} />
            Local evidence. No cookie values stored.
          </span>
          <span>AuditPilot 0.1 · Controlled demo</span>
        </footer>
      </main>
    </div>
  );
}
