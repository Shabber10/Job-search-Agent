import React, { useState } from "react";
import { Activity, Calendar, CheckCircle2, Play, Settings, ShieldAlert, SkipForward } from "lucide-react";

const ALL_SOURCES = ["Company Portals", "Naukri", "Internshala", "LinkedIn", "Public Boards"];

export function AutomationCenter({
  mode,
  pendingItems,
  events,
  interviews,
  settings,
  runningAuto,
  onRunAutoApply,
  onResolvePending,
  onSaveSettings,
  onCreateInterview,
  onGenerateInterviewPrep,
}) {
  const [confirmTextMap, setConfirmTextMap] = useState({});
  const [localSettings, setLocalSettings] = useState(
    settings || {
      automation_level: "level2",
      daily_limit: 0,
      ask_before_email: true,
      include_freelance: true,
      allowed_sources: ALL_SOURCES,
    }
  );
  const [ivForm, setIvForm] = useState({
    company: "",
    role: "",
    scheduled_at: "",
    round_name: "Technical Round 1",
    prep_notes: "",
  });

  if (mode === "pending_review") {
    return (
      <div className="space-y-4 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <ShieldAlert className="h-5 w-5 text-amber-500" />
              Pending Review Queue ({pendingItems.length})
            </h2>
            <p className="text-xs text-slate-500">
              Level 2 pauses here for CAPTCHA, consent, bonds, or external portals. A job is marked Applied only after confirmation evidence is entered.
            </p>
          </div>
          <button
            type="button"
            disabled={runningAuto}
            onClick={onRunAutoApply}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {runningAuto ? "Running Pipeline..." : "Run Level 2 Auto-Apply"}
          </button>
        </div>

        {pendingItems.length === 0 ? (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            No items waiting for review. Click &ldquo;Run Level 2 Auto-Apply&rdquo; to evaluate new matches.
          </div>
        ) : (
          <div className="space-y-3">
            {pendingItems.map((item) => (
              <div key={item.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-bold text-slate-900">
                      {item.company_or_client} &mdash; {item.title}
                    </div>
                    <div className="mt-0.5 text-xs text-slate-500">
                      {item.source} &bull; {item.location} &bull; Match {item.match_score}%
                    </div>
                  </div>
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-blue-600 hover:bg-blue-50"
                  >
                    Open Application Link
                  </a>
                </div>
                <div className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800">
                  <strong>Escalation reason:</strong> {item.reason}
                </div>
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <input
                    type="text"
                    placeholder="Enter submission confirmation ID, text, or URL..."
                    value={confirmTextMap[item.id] || ""}
                    onChange={(e) => setConfirmTextMap((p) => ({ ...p, [item.id]: e.target.value }))}
                    className="min-w-[240px] flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs outline-none focus:border-blue-500"
                  />
                  <button
                    type="button"
                    onClick={() =>
                      onResolvePending(item.id, "submitted", confirmTextMap[item.id] || "", item.url)
                    }
                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Verify &amp; Mark Applied
                  </button>
                  <button
                    type="button"
                    onClick={() => onResolvePending(item.id, "skipped", "Skipped by user", "")}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
                  >
                    <SkipForward className="h-3.5 w-3.5" />
                    Skip
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  if (mode === "interviews") {
    return (
      <div className="space-y-4 p-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Calendar className="h-5 w-5 text-blue-600" />
            Interview Center ({interviews.length})
          </h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!ivForm.company.trim() || !ivForm.role.trim()) return;
              onCreateInterview(ivForm);
              setIvForm({ company: "", role: "", scheduled_at: "", round_name: "Technical Round 1", prep_notes: "" });
            }}
            className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2"
          >
            <input
              placeholder="Company"
              value={ivForm.company}
              onChange={(e) => setIvForm((p) => ({ ...p, company: e.target.value }))}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
            />
            <input
              placeholder="Role"
              value={ivForm.role}
              onChange={(e) => setIvForm((p) => ({ ...p, role: e.target.value }))}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
            />
            <input
              placeholder="Date & Time (e.g. 14 Dec, 11:00 AM)"
              value={ivForm.scheduled_at}
              onChange={(e) => setIvForm((p) => ({ ...p, scheduled_at: e.target.value }))}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
            />
            <input
              placeholder="Round (e.g. Technical Round 1)"
              value={ivForm.round_name}
              onChange={(e) => setIvForm((p) => ({ ...p, round_name: e.target.value }))}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
            />
            <textarea
              rows={2}
              placeholder="Prep notes / topics to revise..."
              value={ivForm.prep_notes}
              onChange={(e) => setIvForm((p) => ({ ...p, prep_notes: e.target.value }))}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs sm:col-span-2"
            />
            <button
              type="submit"
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 sm:col-span-2"
            >
              Schedule / Track Interview
            </button>
          </form>
        </div>

        <div className="space-y-2.5">
          {interviews.map((iv) => (
            <div key={iv.id} className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-sm font-bold text-slate-900">
                  {iv.company} &mdash; {iv.role}
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
                    {iv.round_name}
                  </span>
                  <button
                    type="button"
                    onClick={() => onGenerateInterviewPrep?.(iv.id)}
                    className="rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                  >
                    Generate AI Prep
                  </button>
                </div>
              </div>
              {iv.scheduled_at && <div className="mt-1 text-xs text-slate-500">Scheduled: {iv.scheduled_at}</div>}
              {iv.prep_notes && (
                <div className="mt-2 whitespace-pre-line rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-700">
                  {iv.prep_notes}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (mode === "auto_settings") {
    const toggleSource = (src) => {
      const cur = localSettings.allowed_sources || [];
      const next = cur.includes(src) ? cur.filter((x) => x !== src) : [...cur, src];
      setLocalSettings((p) => ({ ...p, allowed_sources: next }));
    };

    return (
      <div className="space-y-4 p-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Settings className="h-5 w-5 text-blue-600" />
            Auto Apply Settings
          </h2>
          <div className="mt-4 space-y-4 text-xs">
            <div>
              <label className="font-semibold text-slate-700">Automation Level</label>
              <select
                value={localSettings.automation_level}
                onChange={(e) => setLocalSettings((p) => ({ ...p, automation_level: e.target.value }))}
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option value="level1">Level 1 — Assisted (Prepare &amp; confirm every submission)</option>
                <option value="level2">Level 2 — Conditional Auto-Apply (Recommended)</option>
                <option value="level3">Level 3 — Autonomous Job Agent</option>
              </select>
            </div>

            <div>
              <label className="font-semibold text-slate-700">
                Daily Application Limit (0 = No fixed limit, respect platform limits)
              </label>
              <input
                type="number"
                min={0}
                value={localSettings.daily_limit}
                onChange={(e) => setLocalSettings((p) => ({ ...p, daily_limit: Number(e.target.value || 0) }))}
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </div>

            <label className="flex items-center gap-2 font-medium text-slate-700">
              <input
                type="checkbox"
                checked={Boolean(localSettings.ask_before_email)}
                onChange={(e) => setLocalSettings((p) => ({ ...p, ask_before_email: e.target.checked }))}
              />
              Ask me before sending every recruiter email
            </label>

            <label className="flex items-center gap-2 font-medium text-slate-700">
              <input
                type="checkbox"
                checked={Boolean(localSettings.include_freelance)}
                onChange={(e) => setLocalSettings((p) => ({ ...p, include_freelance: e.target.checked }))}
              />
              Include freelance opportunities and gigs
            </label>

            <div>
              <div className="mb-1.5 font-semibold text-slate-700">Authorized Sources</div>
              <div className="flex flex-wrap gap-2">
                {ALL_SOURCES.map((src) => (
                  <label key={src} className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5">
                    <input
                      type="checkbox"
                      checked={(localSettings.allowed_sources || []).includes(src)}
                      onChange={() => toggleSource(src)}
                    />
                    {src}
                  </label>
                ))}
              </div>
            </div>

            <button
              type="button"
              onClick={() => onSaveSettings(localSettings)}
              className="rounded-lg bg-blue-600 px-4 py-2 font-semibold text-white hover:bg-blue-700"
            >
              Save Automation Settings
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-3 p-4">
      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <Activity className="h-5 w-5 text-blue-600" />
          Agent Activity Log ({events.length})
        </h2>
      </div>
      {events.map((ev) => (
        <div key={ev.id} className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="rounded bg-slate-100 px-2 py-0.5 font-semibold text-slate-700">{ev.event_type}</span>
            <span className="text-slate-400">{ev.created_at}</span>
          </div>
          <div className="mt-1.5 text-slate-700">{ev.message}</div>
        </div>
      ))}
    </div>
  );
}
