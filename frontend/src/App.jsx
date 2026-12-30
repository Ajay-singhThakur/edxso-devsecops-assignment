import { useCallback, useEffect, useState } from "react";
import "./style.css";

const API = "/api";

async function request(path, token, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || data.message || `HTTP ${response.status}`)
    );
  }

  return data;
}

function App() {
  const [token, setToken] = useState(
    () => sessionStorage.getItem("edxso_token") || ""
  );
  const [username, setUsername] = useState(
    () => sessionStorage.getItem("edxso_username") || ""
  );
  const [mode, setMode] = useState("login");
  const [page, setPage] = useState("dashboard");

  const [formUsername, setFormUsername] = useState("");
  const [password, setPassword] = useState("");
  const [prompt, setPrompt] = useState("");

  const [credits, setCredits] = useState(null);
  const [jobs, setJobs] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem("edxso_jobs") || "[]");
    } catch {
      return [];
    }
  });

  const [busy, setBusy] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const saveJobs = useCallback((next) => {
    setJobs(next);
    sessionStorage.setItem("edxso_jobs", JSON.stringify(next));
  }, []);

  const refreshCredits = useCallback(async () => {
    if (!token) return;

    try {
      const data = await request("/credits", token);
      setCredits({
        available: Number(data.available ?? 0),
        reserved: Number(data.reserved ?? 0),
      });
    } catch (err) {
      setError(`Credits could not be loaded: ${err.message}`);
    }
  }, [token]);

  const refreshJob = useCallback(async (jobId) => {
    if (!token) return;

    try {
      const data = await request(
        `/jobs/${encodeURIComponent(jobId)}`,
        token
      );

      setJobs((previous) => {
        const next = previous.map((job) =>
          job.job_id === jobId ? { ...job, ...data } : job
        );
        sessionStorage.setItem("edxso_jobs", JSON.stringify(next));
        return next;
      });

      return data;
    } catch (err) {
      setError(`Could not refresh job: ${err.message}`);
      return null;
    }
  }, [token]);

  const refreshAll = useCallback(async () => {
    if (!token) return;

    setRefreshing(true);
    setError("");

    try {
      await refreshCredits();
      const currentJobs = JSON.parse(
        sessionStorage.getItem("edxso_jobs") || "[]"
      );

      await Promise.all(
        currentJobs.map((job) => refreshJob(job.job_id))
      );
      setMessage("Dashboard refreshed.");
    } finally {
      setRefreshing(false);
    }
  }, [token, refreshCredits, refreshJob]);

  useEffect(() => {
    if (token) refreshCredits();
  }, [token, refreshCredits]);

  useEffect(() => {
    if (!token || jobs.length === 0) return;

    const activeJobs = jobs.filter((job) =>
      ["queued", "pending", "started", "running"].includes(
        String(job.status).toLowerCase()
      )
    );

    if (!activeJobs.length) return;

    const timer = setInterval(() => {
      activeJobs.forEach((job) => refreshJob(job.job_id));
    }, 5000);

    return () => clearInterval(timer);
  }, [token, jobs, refreshJob]);

  async function authenticate(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");

    try {
      const endpoint =
        mode === "login" ? "/auth/login" : "/auth/register";

      const data = await request(endpoint, "", {
        method: "POST",
        body: JSON.stringify({
          username: formUsername.trim(),
          password,
        }),
      });

      if (mode === "register") {
        setMode("login");
        setPassword("");
        setMessage("Account created. Please sign in.");
      } else {
        sessionStorage.setItem("edxso_token", data.access_token);
        sessionStorage.setItem("edxso_username", formUsername.trim());

        setToken(data.access_token);
        setUsername(formUsername.trim());
        setPassword("");
        setPage("dashboard");
        setMessage("Welcome to EDXSO Studio.");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function generate(event) {
    event.preventDefault();

    if (prompt.trim().length < 3) {
      setError("Please enter at least 3 characters.");
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");

    try {
      const data = await request("/generate", token, {
        method: "POST",
        headers: {
          "Idempotency-Key": crypto.randomUUID(),
        },
        body: JSON.stringify({ prompt: prompt.trim() }),
      });

      const job = {
        ...data,
        prompt: prompt.trim(),
        created_at: new Date().toISOString(),
      };

      saveJobs([job, ...jobs]);
      setPrompt("");
      setPage("jobs");
      setMessage(`Your job was submitted. Job ID: ${data.job_id}`);

      await refreshCredits();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function logout() {
    sessionStorage.removeItem("edxso_token");
    sessionStorage.removeItem("edxso_username");
    sessionStorage.removeItem("edxso_jobs");

    setToken("");
    setUsername("");
    setFormUsername("");
    setPassword("");
    setCredits(null);
    setJobs([]);
    setPage("dashboard");
    setMessage("You have been signed out.");
    setError("");
  }

  const completedJobs = jobs.filter(
    (job) => String(job.status).toLowerCase() === "succeeded"
  ).length;

  const activeJobs = jobs.filter((job) =>
    ["queued", "pending", "started", "running"].includes(
      String(job.status).toLowerCase()
    )
  ).length;

  function navButton(id, label, icon) {
    return (
      <button
        type="button"
        className={`nav-item ${page === id ? "selected" : ""}`}
        onClick={() => {
          setPage(id);
          setError("");
          setMessage("");
        }}
      >
        <span>{icon}</span>
        {label}
      </button>
    );
  }

  if (!token) {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <div className="brand-mark">E</div>
          <p className="eyebrow">EDXSO STUDIO</p>
          <h1>{mode === "login" ? "Welcome back" : "Create your account"}</h1>
          <p className="muted">
            Sign in to manage your video generation jobs.
          </p>

          <div className="tabs">
            <button
              type="button"
              className={mode === "login" ? "tab active" : "tab"}
              onClick={() => {
                setMode("login");
                setError("");
                setMessage("");
              }}
            >
              Sign in
            </button>
            <button
              type="button"
              className={mode === "register" ? "tab active" : "tab"}
              onClick={() => {
                setMode("register");
                setError("");
                setMessage("");
              }}
            >
              Register
            </button>
          </div>

          <form onSubmit={authenticate}>
            <label htmlFor="username">Username</label>
            <input
              id="username"
              value={formUsername}
              onChange={(e) => setFormUsername(e.target.value)}
              minLength={3}
              maxLength={100}
              required
              placeholder="Enter username"
            />

            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={mode === "register" ? 8 : 1}
              maxLength={128}
              required
              placeholder="Enter password"
            />

            <button className="primary full" disabled={busy}>
              {busy
                ? "Please wait..."
                : mode === "login"
                  ? "Sign in"
                  : "Create account"}
            </button>
          </form>

          {message && <div className="notice success">{message}</div>}
          {error && <div className="notice danger">{error}</div>}
          <p className="fine-print">
            EDXSO AI Studio · Secure demonstration application
          </p>
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark small">E</span>
          <span>EDXSO <b>STUDIO</b></span>
        </div>

        <p className="side-label">MENU</p>
        <nav className="navigation">
          {navButton("dashboard", "Dashboard", "⌂")}
          {navButton("generate", "Generate video", "✦")}
          {navButton("jobs", "Job history", "◷")}
          {navButton("credits", "Credits", "◈")}
        </nav>

        <div className="sidebar-bottom">
          <div className="secure-note">
            <span className="online-dot" />
            API connected
          </div>
          <div className="sidebar-user">
            <span className="avatar">
              {username.slice(0, 1).toUpperCase() || "U"}
            </span>
            <span className="user-name">{username}</span>
          </div>
          <button className="logout" onClick={logout}>
            ↪ Sign out
          </button>
        </div>
      </aside>

      <section className="main-content">
        <header className="topbar">
          <div>
            <span className="eyebrow">EDXSO WORKSPACE</span>
            <h2>
              {page === "dashboard" && "Dashboard"}
              {page === "generate" && "Generate video"}
              {page === "jobs" && "Job history"}
              {page === "credits" && "Your credits"}
            </h2>
          </div>

          <button
            className="secondary"
            onClick={refreshAll}
            disabled={refreshing}
          >
            {refreshing ? "Refreshing..." : "↻ Refresh"}
          </button>
        </header>

        {message && <div className="notice success">{message}</div>}
        {error && <div className="notice danger">{error}</div>}

        {page === "dashboard" && (
          <>
            <section className="welcome">
              <span className="eyebrow light">YOUR CREATIVE WORKSPACE</span>
              <h1>Hello, {username}.</h1>
              <p>
                Create video generation requests and monitor their progress
                from one simple dashboard.
              </p>
              <button
                className="primary"
                onClick={() => setPage("generate")}
              >
                + Create a video
              </button>
            </section>

            <section className="stats-grid">
              <article className="stat-card">
                <span className="stat-icon purple">◈</span>
                <p>Available credits</p>
                <strong>
                  {credits ? credits.available : "Loading..."}
                </strong>
                <small>Ready to use</small>
              </article>

              <article className="stat-card">
                <span className="stat-icon blue">◷</span>
                <p>Total tracked jobs</p>
                <strong>{jobs.length}</strong>
                <small>Saved in this browser</small>
              </article>

              <article className="stat-card">
                <span className="stat-icon green">✓</span>
                <p>Completed jobs</p>
                <strong>{completedJobs}</strong>
                <small>{activeJobs} currently active</small>
              </article>
            </section>

            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>Recent jobs</h2>
                  <p>Your latest video generation activity.</p>
                </div>
                <button
                  className="text-button"
                  onClick={() => setPage("jobs")}
                >
                  View all →
                </button>
              </div>

              {jobs.length === 0 ? (
                <div className="empty-state">
                  <span>◷</span>
                  <h3>No jobs yet</h3>
                  <p>Your submitted jobs will appear here.</p>
                </div>
              ) : (
                <div className="job-list">
                  {jobs.slice(0, 5).map((job) => (
                    <JobRow
                      key={job.job_id}
                      job={job}
                      onRefresh={refreshJob}
                    />
                  ))}
                </div>
              )}
            </section>
          </>
        )}

        {page === "generate" && (
          <section className="panel page-panel">
            <div className="panel-heading">
              <div>
                <h2>Create a video</h2>
                <p>Describe the video you want to generate.</p>
              </div>
              <span className="sparkle">✦</span>
            </div>

            <form onSubmit={generate}>
              <label htmlFor="prompt">Video prompt</label>
              <textarea
                id="prompt"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                minLength={3}
                maxLength={2000}
                placeholder="Example: A cinematic product advertisement featuring a premium water bottle on a mountain landscape..."
                required
              />
              <div className="form-footer">
                <span>{prompt.length}/2000 characters</span>
                <button
                  className="primary"
                  disabled={busy || prompt.trim().length < 3}
                >
                  {busy ? "Submitting..." : "✦ Submit generation"}
                </button>
              </div>
            </form>

            <p className="fine-print">
              Your request runs in the background. You can track its status
              in Job History.
            </p>
          </section>
        )}

        {page === "jobs" && (
          <section className="panel page-panel">
            <div className="panel-heading">
              <div>
                <h2>Job history</h2>
                <p>Check the status of your submitted requests.</p>
              </div>
            </div>

            {jobs.length === 0 ? (
              <div className="empty-state">
                <span>◷</span>
                <h3>No jobs found</h3>
                <p>Create your first video generation request.</p>
                <button
                  className="primary"
                  onClick={() => setPage("generate")}
                >
                  Create a video
                </button>
              </div>
            ) : (
              <div className="job-list">
                {jobs.map((job) => (
                  <JobRow
                    key={job.job_id}
                    job={job}
                    onRefresh={refreshJob}
                  />
                ))}
              </div>
            )}
          </section>
        )}

        {page === "credits" && (
          <section className="panel page-panel">
            <div className="panel-heading">
              <div>
                <h2>Credit balance</h2>
                <p>Your account balance from the backend.</p>
              </div>
            </div>

            {credits ? (
              <div className="credit-grid">
                <article className="credit-card">
                  <span>Available credits</span>
                  <strong>{credits.available}</strong>
                  <small>Credits available for new jobs</small>
                </article>
                <article className="credit-card reserved">
                  <span>Reserved credits</span>
                  <strong>{credits.reserved}</strong>
                  <small>Credits reserved for active jobs</small>
                </article>
              </div>
            ) : (
              <div className="empty-state">
                <p>Credit balance has not loaded yet.</p>
                <button className="primary" onClick={refreshCredits}>
                  Load credits
                </button>
              </div>
            )}
          </section>
        )}

        <footer>EDXSO AI Studio · DevSecOps demonstration application</footer>
      </section>
    </main>
  );
}

function JobRow({ job, onRefresh }) {
  const status = String(job.status || "unknown").toLowerCase();

  return (
    <article className="job-row">
      <div className="job-symbol">▧</div>
      <div className="job-info">
        <strong>{job.prompt || "Video generation job"}</strong>
        <small>ID: {job.job_id}</small>
        {job.error && <small className="job-error">{job.error}</small>}
      </div>
      <span className={`status ${status}`}>{status}</span>
      <button
        className="refresh-job"
        onClick={() => onRefresh(job.job_id)}
        title="Refresh job status"
      >
        ↻
      </button>
    </article>
  );
}

export default App;
