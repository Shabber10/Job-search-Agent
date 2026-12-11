import React, { useEffect, useMemo, useState } from "react";
import { Loader2, RefreshCw, Search } from "lucide-react";
import { AgentChatDrawer } from "./components/AgentChatDrawer";
import { JobDetailPane } from "./components/JobDetailPane";
import { Sidebar } from "./components/Sidebar";
import { Toast } from "./components/Toast";

export default function App() {
  const [opportunities, setOpportunities] = useState([]);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [toast, setToast] = useState(null);

  // Filters
  const [activeTab, setActiveTab] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [indiaOnly, setIndiaOnly] = useState(true);
  const [minScore, setMinScore] = useState(30);
  const [selectedBrowserSources, setSelectedBrowserSources] = useState([]);

  // Selection & Inspector State
  const [selectedId, setSelectedId] = useState(null);
  const [detailsMap, setDetailsMap] = useState({});
  const [enrichingId, setEnrichingId] = useState(null);
  const [preparing, setPreparing] = useState(false);
  const [coverLetter, setCoverLetter] = useState("");
  const [pdfUrl, setPdfUrl] = useState("");
  const [verified, setVerified] = useState(false);

  const showToast = (message, type = "success") => {
    setToast({ message, type });
  };

  const loadData = async () => {
    setLoading(true);
    try {
      const [oppsRes, healthRes] = await Promise.all([
        fetch("/api/opportunities?min_score=0"),
        fetch("/api/health"),
      ]);
      const oppsData = await oppsRes.json();
      const healthData = await healthRes.json();
      const items = oppsData.items || [];
      setOpportunities(items);
      setHealth(healthData);
      if (!selectedId && items.length > 0) {
        const firstIndia = items.find((o) => !o.eligibility_status?.includes("Outside India")) || items[0];
        setSelectedId(firstIndia.id);
      }
    } catch {
      showToast("Failed to connect to backend API on port 8000.", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const stats = useMemo(() => {
    const active = opportunities.filter(
      (o) =>
        o.status !== "applied" &&
        o.status !== "skipped" &&
        o.match_score >= minScore &&
        (!indiaOnly || !o.eligibility_status?.includes("Outside India"))
    );
    return {
      total: active.length,
      top: active.filter((o) => o.match_score >= 70).length,
      prepared: active.filter((o) => o.status === "prepared").length,
      applied: opportunities.filter((o) => o.status === "applied").length,
      posts: active.filter((o) => o.post_type === "social_post").length,
      freelance: active.filter((o) => o.post_type === "freelance").length,
    };
  }, [opportunities, minScore, indiaOnly]);

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return opportunities.filter((o) => {
      if (activeTab === "applied") {
        if (o.status !== "applied") return false;
      } else {
        if (o.status === "applied" || o.status === "skipped") return false;
      }
      if (o.match_score < minScore) return false;
      if (indiaOnly && o.eligibility_status?.includes("Outside India")) return false;
      if (activeTab === "top" && o.match_score < 70) return false;
      if (activeTab === "prepared" && o.status !== "prepared") return false;
      if (activeTab === "social_post" && o.post_type !== "social_post") return false;
      if (activeTab === "freelance" && o.post_type !== "freelance") return false;
      if (q) {
        const hay = `${o.title} ${o.company_or_client} ${o.source} ${(o.required_skills || []).join(" ")}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [opportunities, minScore, indiaOnly, activeTab, searchQuery]);

  const activeOpp = useMemo(
    () => filtered.find((o) => o.id === selectedId) || filtered[0] || null,
    [filtered, selectedId]
  );

  // Sync inspector state when selected opportunity changes
  useEffect(() => {
    if (!activeOpp) return;
    setVerified(Boolean(activeOpp.user_verified));
    setCoverLetter(activeOpp.cover_letter || "");
    if (activeOpp.resume_pdf_path) {
      setPdfUrl(`/api/resumes/${activeOpp.resume_pdf_path.split(/[\\/]/).pop()}?t=${Date.now()}`);
    } else {
      setPdfUrl("");
    }
    if (activeOpp.structured_details && !detailsMap[activeOpp.id]) {
      const parsed =
        typeof activeOpp.structured_details === "string"
          ? JSON.parse(activeOpp.structured_details)
          : activeOpp.structured_details;
      setDetailsMap((prev) => ({ ...prev, [activeOpp.id]: parsed }));
    }
  }, [activeOpp?.id]);

  const handleScan = async () => {
    setScanning(true);
    try {
      const res = await fetch("/api/scrape", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          include_public: true,
          browser_sources: selectedBrowserSources,
        }),
      });
      const data = await res.json();
      showToast(`Scan complete: ${data.total_found} scanned, ${data.new_added} new added.`);
      await loadData();
    } catch {
      showToast("Scan failed. Check server terminal.", "error");
    } finally {
      setScanning(false);
    }
  };

  const handleOpenLogin = async () => {
    await fetch("/api/auth/login-browser", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: "https://www.linkedin.com/login" }),
    });
    showToast("Chrome opened! Sign into LinkedIn/Naukri/Upwork, then close that Chrome window.");
  };

  const handleSendEmail = async () => {
    try {
      const res = await fetch("/api/notify-email", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ min_score: Math.max(minScore, 45), limit: 15 }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Email failed");
      showToast(`Sent ${data.count} matched jobs to ${data.sent_to}!`);
    } catch (e) {
      showToast(e.message, "error");
    }
  };

  const handlePrepare = async (opp) => {
    setPreparing(true);
    try {
      const res = await fetch(`/api/prepare/${opp.id}`, { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to generate resume");
      setPdfUrl(`${data.pdf_url}?t=${Date.now()}`);
      setCoverLetter(data.cover_letter);
      setVerified(false);
      showToast("Tailored 1-page ATS PDF generated!");
      await loadData();
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setPreparing(false);
    }
  };

  const handleEnrich = async (opp) => {
    setEnrichingId(opp.id);
    try {
      const res = await fetch(`/api/opportunities/${opp.id}/enrich`, { method: "POST" });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Server returned ${res.status}`);
      }
      const data = await res.json();
      setDetailsMap((prev) => ({ ...prev, [opp.id]: data.structured_details }));
      await loadData();
    } catch (e) {
      showToast(e.message || "Failed to fetch job & company details.", "error");
    } finally {
      setEnrichingId(null);
    }
  };

  const handleVerifyAndApply = async () => {
    if (!activeOpp) return;
    const vRes = await fetch(`/api/verify/${activeOpp.id}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cover_letter: coverLetter }),
    });
    if (!vRes.ok) {
      const err = await vRes.json();
      showToast(err.detail || "Verification failed", "error");
      return;
    }
    setVerified(true);

    const aRes = await fetch(`/api/apply/${activeOpp.id}`, { method: "POST" });
    const aData = await aRes.json();
    if (!aRes.ok) {
      showToast(aData.detail || "Could not launch guided apply", "error");
      return;
    }
    showToast(aData.message);
  };

  const handleMarkApplied = async (oppId) => {
    await fetch(`/api/mark-applied/${oppId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes: "Applied via guided workflow" }),
    });
    showToast("Marked as applied!");
    await loadData();
  };

  const handleSkip = async (oppId) => {
    await fetch(`/api/skip/${oppId}`, { method: "POST" });
    await loadData();
  };

  const handleEmailRecruiter = async (oppId, toEmail) => {
    if (!toEmail?.trim()) {
      showToast("Enter a recruiter email address first.", "error");
      return;
    }
    try {
      const res = await fetch(`/api/opportunities/${oppId}/email-recruiter`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ to_email: toEmail.trim(), body: coverLetter }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to send email");
      showToast(`Sent application + ${data.attachment} to ${data.sent_to}!`);
      await loadData();
    } catch (e) {
      showToast(e.message, "error");
    }
  };

  const toggleBrowserSource = (id) => {
    setSelectedBrowserSources((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  return (
    <div className="flex min-h-screen w-full flex-col bg-slate-100 text-slate-900 lg:h-screen lg:flex-row lg:overflow-hidden">
      {/* Left Navigation & Filters Sidebar */}
      <div className="lg:h-screen lg:shrink-0">
        <Sidebar
          stats={stats}
          health={health}
          activeTab={activeTab}
          onSelectTab={setActiveTab}
          indiaOnly={indiaOnly}
          onToggleIndiaOnly={setIndiaOnly}
          minScore={minScore}
          onChangeMinScore={setMinScore}
          selectedBrowserSources={selectedBrowserSources}
          onToggleBrowserSource={toggleBrowserSource}
          onOpenLogin={handleOpenLogin}
          onSendEmail={handleSendEmail}
        />
      </div>

      {/* Center Master List + Right Detail Inspector */}
      <div className="flex min-w-0 flex-1 flex-col lg:h-screen lg:overflow-hidden">
        {/* Top Search & Scan Bar */}
        <header className="z-20 flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-3">
          <div className="relative min-w-[240px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search jobs, companies, skills (Python, React, GenAI)..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:outline-none"
            />
          </div>

          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-500 tabular-nums">
              Showing <strong className="text-slate-900">{filtered.length}</strong> opportunities
            </span>
            <button
              onClick={handleScan}
              disabled={scanning}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-blue-700 disabled:opacity-50"
            >
              {scanning ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}
              {scanning ? "Scanning..." : "Scan Jobs & Posts"}
            </button>
          </div>
        </header>

        {/* Split Master-Detail Workspace: 2 independent scroll panes */}
        <div className="flex min-h-0 flex-1 flex-col gap-3 p-3 lg:flex-row lg:overflow-hidden">
          {/* Center Column: Independent Scrollable Job List */}
          <section
            aria-label="Opportunity list"
            className="thin-scroll flex w-full shrink-0 flex-col gap-2 lg:h-full lg:w-[330px] lg:overflow-y-auto lg:pr-1"
          >
            {loading ? (
              <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-white py-20 text-xs text-slate-500">
                <Loader2 className="mr-2 h-4 w-4 animate-spin text-blue-600" /> Loading opportunities...
              </div>
            ) : filtered.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-500">
                No matches for this filter. Lower Min Score or click <strong>Scan Jobs &amp; Posts</strong>.
              </div>
            ) : (
              filtered.map((opp) => {
                const isSelected = activeOpp?.id === opp.id;
                const initials = (opp.company_or_client || "CO")
                  .split(/\s+/)
                  .slice(0, 2)
                  .map((w) => w[0]?.toUpperCase() || "")
                  .join("");
                return (
                  <button
                    key={opp.id}
                    onClick={() => setSelectedId(opp.id)}
                    className={`w-full rounded-xl border p-3.5 text-left transition-colors ${
                      isSelected
                        ? "border-blue-600 bg-blue-50/70 ring-1 ring-blue-600"
                        : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex min-w-0 items-start gap-3">
                        <div
                          className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-xs font-bold ${
                            isSelected
                              ? "bg-blue-600 text-white"
                              : "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {initials || "CO"}
                        </div>
                        <div className="min-w-0">
                          <h3 className="truncate text-sm font-semibold text-slate-900">
                            {opp.title}
                          </h3>
                          <p className="truncate text-xs text-slate-600">
                            {opp.company_or_client} &bull; {opp.location}
                          </p>
                          <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[11px]">
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-medium text-slate-700">
                              {opp.source}
                            </span>
                            {opp.resume_pdf_path && (
                              <span className="rounded bg-indigo-50 px-1.5 py-0.5 font-medium text-indigo-700">
                                PDF Ready
                              </span>
                            )}
                            {opp.status === "applied" && (
                              <span className="rounded bg-emerald-50 px-1.5 py-0.5 font-medium text-emerald-700">
                                Applied
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                      <span
                        className={`shrink-0 rounded-lg px-2 py-1 text-xs font-bold tabular-nums ${
                          opp.match_score >= 80
                            ? "bg-emerald-100 text-emerald-800"
                            : opp.match_score >= 60
                            ? "bg-blue-100 text-blue-800"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {opp.match_score}%
                      </span>
                    </div>
                  </button>
                );
              })
            )}
          </section>

          {/* Right Column: Independent Scrollable Detail & PDF Inspector */}
          <section aria-label="Opportunity details" className="thin-scroll min-w-0 flex-1 lg:h-full lg:overflow-y-auto lg:pr-1">
            <JobDetailPane
              opp={activeOpp}
              details={activeOpp ? detailsMap[activeOpp.id] : null}
              isEnriching={enrichingId === activeOpp?.id}
              preparing={preparing}
              pdfUrl={pdfUrl}
              coverLetter={coverLetter}
              verified={verified}
              onChangeCoverLetter={setCoverLetter}
              onEnrich={handleEnrich}
              onPrepare={handlePrepare}
              onVerifyAndApply={handleVerifyAndApply}
              onMarkApplied={handleMarkApplied}
              onSkip={handleSkip}
              onEmailRecruiter={handleEmailRecruiter}
            />
          </section>
        </div>
      </div>

      <AgentChatDrawer
        onRefresh={loadData}
        onSelectOpp={(id) => setSelectedId(id)}
        showToast={showToast}
      />
      <Toast toast={toast} onDismiss={() => setToast(null)} />
    </div>
  );
}
