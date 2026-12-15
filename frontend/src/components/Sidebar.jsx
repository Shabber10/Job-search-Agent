import React from "react";
import {
  Activity,
  BookmarkCheck,
  Briefcase,
  Calendar,
  CheckCircle2,
  Filter,
  LogIn,
  LogOut,
  Mail,
  MessageSquare,
  Settings,
  ShieldAlert,
  Sparkles,
  UserCheck,
  Users,
  Wrench,
  X,
} from "lucide-react";

const BROWSER_SOURCES = [
  { id: "linkedin_jobs", label: "LinkedIn Jobs" },
  { id: "linkedin_posts", label: "LinkedIn Posts" },
  { id: "naukri", label: "Naukri" },
  { id: "internshala", label: "Internshala" },
  { id: "upwork", label: "Upwork" },
];

export function Sidebar({
  stats,
  health,
  activeTab,
  onSelectTab,
  indiaOnly,
  onToggleIndiaOnly,
  minScore,
  onChangeMinScore,
  selectedBrowserSources,
  onToggleBrowserSource,
  onOpenLogin,
  onSendEmail,
  profile,
  isAdmin = false,
  onLogout,
  mobileOpen = false,
  onCloseMobile,
}) {
  const rawName = (profile?.name || "Candidate").trim();
  const displayName = rawName
    .split(/\s+/)
    .map((w) => (w ? w[0].toUpperCase() + w.slice(1).toLowerCase() : ""))
    .join(" ");
  const initials =
    rawName
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((w) => w[0].toUpperCase())
      .join("") || "JP";
  const gradYr = profile?.preferences?.graduation_year || "2026";
  const cgpa = profile?.preferences?.cgpa || "";
  const subtitle = cgpa ? `${gradYr} • ${cgpa}` : profile?.location || "Candidate Profile";
  const minAnyLpa = profile?.preferences?.min_lpa_any ?? 6;

  const navItems = [
    { id: "all", label: "All Matches", count: stats.total, icon: Briefcase },
    { id: "top", label: "Top Matches (70+)", count: stats.top, icon: Sparkles },
    { id: "prepared", label: "Prepared PDFs", count: stats.prepared, icon: BookmarkCheck },
    { id: "applied", label: "Applied", count: stats.applied, icon: CheckCircle2 },
    { id: "social_post", label: "Hiring Posts", count: stats.posts, icon: MessageSquare },
    { id: "freelance", label: "Freelance Gigs", count: stats.freelance, icon: Wrench },
    { id: "pending_review", label: "Pending Review", count: stats.pending || 0, icon: ShieldAlert },
    { id: "interviews", label: "Interviews", count: stats.interviews || 0, icon: Calendar },
    { id: "hrs", label: "HRs & Recruiters", count: stats.hrs || 0, icon: Users },
    { id: "activity", label: "Agent Activity", count: stats.events || 0, icon: Activity },
    { id: "auto_settings", label: "Auto Apply Settings", count: "", icon: Settings },
    { id: "profile_setup", label: "Profile Setup", count: "", icon: UserCheck },
  ];

  return (
    <>
      {mobileOpen && (
        <div
          onClick={onCloseMobile}
          className="fixed inset-0 z-40 bg-slate-950/50 lg:hidden"
        />
      )}
      <aside
        className={`thin-scroll flex flex-col justify-between bg-[#0b1120] text-slate-100 border-r border-slate-800/80 ${
          mobileOpen
            ? "fixed inset-y-0 left-0 z-50 w-72 overflow-y-auto shadow-2xl"
            : "hidden"
        } lg:static lg:flex lg:h-screen lg:w-60 lg:shrink-0 lg:overflow-y-auto`}
      >
      <div className="space-y-5 p-4">
        {/* Brand + Candidate Card */}
        <div className="flex items-center justify-between px-1">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-blue-600 shadow-sm">
              <Briefcase className="h-3.5 w-3.5 text-white" />
            </div>
            <span className="font-display text-sm font-bold tracking-tight text-white">CareerPilot AI</span>
          </div>
          {mobileOpen && (
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close navigation"
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3.5 shadow-inner">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-blue-600 text-sm font-bold text-white shadow-md shadow-indigo-600/20">
              {initials}
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="truncate text-sm font-bold text-white">{displayName}</span>
                {isAdmin && (
                  <span className="rounded-md bg-amber-500/20 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider text-amber-300 border border-amber-400/30">
                    Admin
                  </span>
                )}
              </div>
              <div className="truncate text-[11px] text-slate-400">{subtitle}</div>
            </div>
          </div>
          <div className="mt-3 flex flex-wrap gap-1.5 text-[10px] font-medium">
            <span className="rounded-md bg-white/5 border border-white/10 px-2 py-0.5 text-slate-300">₹{minAnyLpa}+ LPA</span>
            <span className="rounded-md bg-white/5 border border-white/10 px-2 py-0.5 text-slate-300">₹200–500+/hr</span>
            <span className="rounded-md bg-indigo-500/15 border border-indigo-400/20 px-2 py-0.5 text-indigo-300">
              {health?.llm_configured ? health.llm_provider : "rule-based"}
            </span>
          </div>
        </div>

        {/* Navigation Views */}
        <nav aria-label="Job views" className="space-y-1">
          <div className="px-2 pb-1 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Workspace
          </div>
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onSelectTab(item.id);
                  onCloseMobile?.();
                }}
                className={`flex w-full items-center justify-between rounded-xl px-3 py-2 text-xs font-medium transition-all cursor-pointer ${
                  active
                    ? "bg-gradient-to-r from-indigo-600 to-blue-600 text-white shadow-md shadow-indigo-600/20"
                    : "text-slate-300 hover:bg-white/[0.06] hover:text-white"
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4 shrink-0" />
                  {item.label}
                </span>
                {item.count !== "" && (
                  <span
                    className={`rounded-lg px-1.5 py-0.5 text-[11px] font-semibold tabular-nums ${
                      active ? "bg-white/20 text-white" : "bg-white/[0.06] text-slate-400"
                    }`}
                  >
                    {item.count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Filters */}
        <div className="space-y-3 border-t border-slate-800 pt-4 text-xs">
          <div className="flex items-center gap-1.5 px-1 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <Filter className="h-3.5 w-3.5" />
            Filters &amp; Sources
          </div>

          <label className="flex cursor-pointer items-center gap-2 px-1 text-slate-300">
            <input
              type="checkbox"
              checked={indiaOnly}
              onChange={(e) => onToggleIndiaOnly(e.target.checked)}
              className="accent-blue-500"
            />
            India &amp; Global Remote only
          </label>

          <label className="block space-y-1 px-1 text-slate-300">
            <div className="flex justify-between tabular-nums">
              <span>Min Match Score</span>
              <span className="font-semibold text-blue-400">{minScore}%</span>
            </div>
            <input
              type="range"
              min="0"
              max="85"
              step="5"
              value={minScore}
              onChange={(e) => onChangeMinScore(Number(e.target.value))}
              className="w-full accent-blue-500"
            />
          </label>

          <div className="space-y-1.5 px-1">
            <div className="text-[11px] text-slate-400">Browser Scan Platforms:</div>
            <div className="flex flex-wrap gap-1.5">
              {BROWSER_SOURCES.map((src) => {
                const selected = selectedBrowserSources.includes(src.id);
                return (
                  <button
                    key={src.id}
                    onClick={() => onToggleBrowserSource(src.id)}
                    className={`rounded-md border px-2 py-1 text-[11px] font-medium transition-colors ${
                      selected
                        ? "border-blue-500 bg-blue-600/20 text-blue-300"
                        : "border-slate-700 bg-slate-800 text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {src.label}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Utility Actions */}
      <div className="space-y-2 border-t border-slate-800 p-4">
        <button
          onClick={onOpenLogin}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 transition-colors hover:bg-slate-700"
        >
          <LogIn className="h-3.5 w-3.5 text-blue-400" />
          Open Browser for Login
        </button>
        <button
          onClick={onSendEmail}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 transition-colors hover:bg-slate-700"
        >
          <Mail className="h-3.5 w-3.5 text-emerald-400" />
          Send Email Digest
        </button>
        {onLogout && (
          <button
            onClick={onLogout}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-rose-900/60 bg-rose-950/40 px-3 py-2 text-xs font-medium text-rose-200 transition-colors hover:bg-rose-900/50 cursor-pointer"
          >
            <LogOut className="h-3.5 w-3.5 text-rose-400" />
            Sign Out
          </button>
        )}
      </div>
    </aside>
    </>
  );
}
