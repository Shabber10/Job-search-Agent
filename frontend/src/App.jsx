import React, { useEffect, useMemo, useState } from "react";
import { Loader2, Menu, RefreshCw, Search } from "lucide-react";
import { AgentChatDrawer } from "./components/AgentChatDrawer";
import { AutomationCenter } from "./components/AutomationCenter";
import { HRDirectoryView } from "./components/HRDirectoryView";
import { JobDetailPane } from "./components/JobDetailPane";
import LoginPage from "./components/LoginPage";
import ProfileSetupWizard from "./components/ProfileSetupWizard";
import { Sidebar } from "./components/Sidebar";
import { Toast } from "./components/Toast";

export default function App() {
  const [authChecking, setAuthChecking] = useState(true);
  const [authUser, setAuthUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [profileComplete, setProfileComplete] = useState(true);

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

  // Autonomous Pipeline State
  const [pendingItems, setPendingItems] = useState([]);
  const [events, setEvents] = useState([]);
  const [interviews, setInterviews] = useState([]);
  const [hrContacts, setHrContacts] = useState([]);
  const [autoSettings, setAutoSettings] = useState(null);
  const [runningAuto, setRunningAuto] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [mobileShowDetail, setMobileShowDetail] = useState(false);

  const showToast = (message, type = "success") => {
    setToast({ message, type });
  };

  const loadData = async () => {
    setLoading(true);
    try {
      const [oppsRes, healthRes, pendRes, evRes, ivRes, setRes, hrRes] = await Promise.all([
        fetch("/api/opportunities?min_score=0"),
        fetch("/api/health"),
        fetch("/api/automation/pending"),
        fetch("/api/automation/events"),
        fetch("/api/interviews"),
        fetch("/api/automation/settings"),
        fetch("/api/hrs"),
      ]);
      const oppsData = await oppsRes.json();
      const healthData = await healthRes.json();
      const pendData = pendRes.ok ? await pendRes.json() : { items: [] };
      const evData = evRes.ok ? await evRes.json() : { items: [] };
      const ivData = ivRes.ok ? await ivRes.json() : { items: [] };
      const setData = setRes.ok ? await setRes.json() : null;
      const hrData = hrRes.ok ? await hrRes.json() : { items: [] };
      const items = oppsData.items || [];
      setOpportunities(items);
      setHealth(healthData);
      setPendingItems(pendData.items || []);
      setEvents(evData.items || []);
      setInterviews(ivData.items || []);
      setHrContacts(hrData.items || []);
      setAutoSettings(setData);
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
    (async () => {
      try {
        const res = await fetch("/api/auth/me");
        if (res.ok) {
          const data = await res.json();
          setAuthUser(data.user);
          setProfile(data.profile);
          setProfileComplete(Boolean(data.is_complete));
          await loadData();
        } else {
          setAuthUser(null);
        }
      } catch {
        setAuthUser(null);
      } finally {
        setAuthChecking(false);
      }
    })();
  }, []);

  const handleLogout = async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    setAuthUser(null);
    setProfile(null);
    setOpportunities([]);
    setSelectedId(null);
  };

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
      pending: pendingItems.length,
      interviews: interviews.length,
      hrs: hrContacts.length,
      events: events.length,
    };
  }, [opportunities, minScore, indiaOnly, pendingItems, interviews, hrContacts, events]);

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

  const handleRunAutoApply = async () => {
    setRunningAuto(true);
    try {
      const res = await fetch("/api/automation/run", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Automation run failed");
      showToast(`Evaluated ${data.evaluated} jobs: ${data.pending_review} queued in Pending Review.`);
      await loadData();
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setRunningAuto(false);
    }
  };

  const handleResolvePending = async (attemptId, action, confirmationText, confirmationUrl) => {
    try {
      const res = await fetch(`/api/automation/pending/${attemptId}/resolve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, confirmation_text: confirmationText, confirmation_url: confirmationUrl }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Could not resolve pending item");
      showToast(action === "submitted" ? "Verified submission recorded!" : "Marked as skipped.");
      await loadData();
    } catch (e) {
      showToast(e.message, "error");
    }
  };

  const handleSaveAutoSettings = async (nextSettings) => {
    try {
      const res = await fetch("/api/automation/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(nextSettings),
      });
      if (!res.ok) throw new Error("Failed to save settings");
      showToast("Auto-Apply settings saved!");
      await loadData();
    } catch (e) {
      showToast(e.message, "error");
    }
  };

  const handleCreateInterview = async (ivForm) => {
    try {
      const res = await fetch("/api/interviews", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(ivForm),
      });
      if (!res.ok) throw new Error("Failed to add interview");
      showToast("Interview scheduled & logged!");
      await loadData();
    } catch (e) {
      showToast(e.message, "error");
    }
  };

  const handleGenerateInterviewPrep = async (interviewId) => {
    try {
      const res = await fetch(`/api/interviews/${interviewId}/prep`, { method: "POST" });
      if (!res.ok) throw new Error("Failed to generate interview prep");
      showToast("Interview prep notes generated!");
      await loadData();
    } catch (e) {
      showToast(e.message, "error");
    }
  };

  const handlePrepare = async (opp, jdFullMatch = false) => {
    setPreparing(true);
    try {
      const res = await fetch(`/api/prepare/${opp.id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ jd_full_match: Boolean(jdFullMatch) }),
      });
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
    if (aData.status === "open_in_browser" && (aData.url || activeOpp.url)) {
      window.open(aData.url || activeOpp.url, "_blank", "noopener,noreferrer");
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

  if (authChecking) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-blue-600" /> Loading portal...
      </div>
    );
  }

  if (!authUser) {
    return (
      <LoginPage
        onAuthenticated={(data) => {
          setAuthUser(data.user);
          setProfile(data.profile);
          setProfileComplete(Boolean(data.is_complete));
          setActiveTab(data.is_complete ? "all" : "profile_setup");
          loadData();
        }}
      />
    );
  }

  if (!profileComplete || activeTab === "profile_setup") {
    return (
      <ProfileSetupWizard
        initialProfile={profile}
        onSaved={(facts) => {
          setProfile(facts);
          setProfileComplete(true);
          setActiveTab("all");
          loadData();
          showToast("Profile saved successfully!");
        }}
        onCancel={profileComplete ? () => setActiveTab("all") : null}
      />
    );
  }

  return (
    <div className="flex min-h-screen w-full flex-col bg-slate-50 text-slate-900 lg:h-screen lg:flex-row lg:overflow-hidden">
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
          profile={profile}
          isAdmin={Boolean(authUser?.is_admin)}
          onLogout={handleLogout}
          mobileOpen={mobileSidebarOpen}
          onCloseMobile={() => setMobileSidebarOpen(false)}
        />
      </div>

      {/* Center Master List + Right Detail Inspector */}
      <div className="flex min-w-0 flex-1 flex-col lg:h-screen lg:overflow-hidden">
        {/* Top Search & Scan Bar */}
        <header className="z-20 flex shrink-0 flex-wrap items-center justify-between gap-2.5 border-b border-slate-200/80 bg-white/95 backdrop-blur-md px-3 py-2.5 sm:px-5 sm:py-3">
          <button
            type="button"
            onClick={() => setMobileSidebarOpen(true)}
            aria-label="Open menu and filters"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 lg:hidden"
          >
            <Menu className="h-4 w-4" />
            Menu
          </button>
          <div className="relative min-w-[180px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search jobs, companies, skills (Python, React, GenAI)..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:outline-none"
            />
          </div>

          <div className={`${mobileShowDetail ? "hidden lg:flex" : "flex"} w-full items-center justify-between gap-3 sm:w-auto sm:justify-end`}>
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

        {/* Workspace Content */}
        {activeTab === "hrs" ? (
          <div className="thin-scroll min-h-0 flex-1 overflow-y-auto">
            <HRDirectoryView
              hrContacts={hrContacts}
              showToast={showToast}
              onUpdateStatus={async (hrId, status) => {
                const res = await fetch(`/api/hrs/${hrId}`, {
                  method: "PATCH",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ status }),
                });
                if (res.ok) {
                  setHrContacts((prev) =>
                    prev.map((item) => (item.id === hrId ? { ...item, status } : item))
                  );
                  showToast("HR status updated", "success");
                }
              }}
              onAddContact={async (payload) => {
                const res = await fetch("/api/hrs", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify(payload),
                });
                if (res.ok) {
                  const hrRes = await fetch("/api/hrs");
                  if (hrRes.ok) {
                    const hrData = await hrRes.json();
                    setHrContacts(hrData.items || []);
                  }
                  showToast("HR contact added", "success");
                } else {
                  showToast("Failed to add HR contact", "error");
                }
              }}
            />
          </div>
        ) : ["pending_review", "interviews", "activity", "auto_settings"].includes(activeTab) ? (
          <div className="thin-scroll min-h-0 flex-1 overflow-y-auto">
            <AutomationCenter
              mode={activeTab}
              pendingItems={pendingItems}
              events={events}
              interviews={interviews}
              settings={autoSettings}
              runningAuto={runningAuto}
              onRunAutoApply={handleRunAutoApply}
              onResolvePending={handleResolvePending}
              onSaveSettings={handleSaveAutoSettings}
              onCreateInterview={handleCreateInterview}
              onGenerateInterviewPrep={handleGenerateInterviewPrep}
            />
          </div>
        ) : (
        <div className="flex min-w-0 flex-1 flex-col gap-3 p-3 lg:flex-row lg:overflow-hidden">
          {/* Center Column: Independent Scrollable Job List (hidden on mobile when inspecting a job) */}
          <section
            aria-label="Opportunity list"
            className={`thin-scroll ${mobileShowDetail ? "hidden lg:flex" : "flex"} w-full shrink-0 flex-col gap-2 pb-20 lg:h-full lg:w-[330px] lg:overflow-y-auto lg:pb-0 lg:pr-1`}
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
                    onClick={() => {
                      setSelectedId(opp.id);
                      setMobileShowDetail(true);
                    }}
                    className={`w-full rounded-2xl border p-3.5 text-left transition-all cursor-pointer ${
                      isSelected
                        ? "border-indigo-600 bg-indigo-50/70 ring-1 ring-indigo-600 shadow-sm"
                        : "border-slate-200/90 bg-white hover:border-slate-300 hover:bg-slate-50/70 shadow-2xs"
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
          <section
            aria-label="Opportunity details"
            className={`thin-scroll ${mobileShowDetail ? "block" : "hidden lg:block"} min-w-0 flex-1 pb-20 lg:h-full lg:overflow-y-auto lg:pr-1`}
          >
            {mobileShowDetail && (
              <div className="mb-2.5 lg:hidden">
                <button
                  type="button"
                  onClick={() => setMobileShowDetail(false)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-2xs hover:bg-slate-50 cursor-pointer"
                >
                  &larr; Back to All Jobs
                </button>
              </div>
            )}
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
        )}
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
