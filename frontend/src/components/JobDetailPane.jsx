import React, { useEffect, useState } from "react";
import {
  Building2,
  CheckCircle2,
  ExternalLink,
  FileText,
  Globe,
  Loader2,
  Mail,
  MapPin,
  Send,
  ShieldCheck,
  SkipForward,
  Sparkles,
  UserSearch,
} from "lucide-react";

const SALARY_BADGE = {
  "Disclosed — meets target": "border-emerald-200 bg-emerald-50 text-emerald-700",
  "Disclosed — secondary": "border-amber-200 bg-amber-50 text-amber-800",
  "Disclosed — below target": "border-rose-200 bg-rose-50 text-rose-700",
  "Not disclosed — verify with recruiter": "border-slate-200 bg-slate-100 text-slate-600",
};

export function JobDetailPane({
  opp,
  details,
  isEnriching,
  preparing,
  pdfUrl,
  coverLetter,
  verified,
  onChangeCoverLetter,
  onEnrich,
  onPrepare,
  onVerifyAndApply,
  onMarkApplied,
  onSkip,
  onEmailRecruiter,
}) {
  const [recruiterEmailInput, setRecruiterEmailInput] = useState("");
  const [jdFullMatch, setJdFullMatch] = useState(false);

  useEffect(() => {
    setRecruiterEmailInput(details?.recruiter_contact?.email || "");
    const src = (opp?.source || "").toLowerCase();
    setJdFullMatch(src.includes("codegnan"));
  }, [opp?.id, opp?.source, details?.recruiter_contact?.email]);
  if (!opp) {
    return (
      <div className="flex h-full flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
        <Building2 className="mb-3 h-10 w-10 text-slate-300" />
        <h2 className="text-base font-semibold text-slate-800">Select an opportunity</h2>
        <p className="mt-1 max-w-sm text-xs text-slate-500">
          Click any job or post in the list to inspect full eligibility, interview rounds, and your tailored 1-page ATS PDF resume.
        </p>
      </div>
    );
  }

  const initials = (opp.company_or_client || "CO")
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() || "")
    .join("");

  return (
    <div className="flex flex-col overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
      {/* Top Banner Header */}
      <div className="relative overflow-hidden border-b border-slate-200 bg-gradient-to-r from-[#0b1120] via-slate-900 to-indigo-950 p-4 sm:p-6 text-white">
        <div
          className="pointer-events-none absolute inset-0 opacity-35"
          style={{
            background: "radial-gradient(circle at 85% 20%, rgba(99,102,241,0.45), transparent 45%)",
          }}
        />
        <div className="relative z-10 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
          <div className="flex items-start justify-between gap-3 sm:flex-1 sm:justify-start sm:gap-4">
            <div className="flex items-center gap-3 sm:items-start sm:gap-4">
              <div className="flex h-10 w-10 sm:h-13 sm:w-13 shrink-0 items-center justify-center rounded-xl sm:rounded-2xl bg-gradient-to-br from-indigo-500 to-blue-600 text-sm sm:text-base font-bold text-white shadow-lg shadow-indigo-600/30">
                {initials || "CO"}
              </div>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-1.5 sm:gap-2 text-[10px] sm:text-[11px] font-medium">
                  <span className="rounded-md bg-white/15 px-2 py-0.5 sm:px-2.5 text-indigo-100">
                    {opp.source}
                  </span>
                  <span className="rounded-md bg-white/10 px-2 py-0.5 sm:px-2.5 capitalize text-slate-200">
                    {opp.post_type.replace("_", " ")}
                  </span>
                  <span className="rounded-md bg-white/10 px-2 py-0.5 sm:px-2.5 capitalize text-slate-200">
                    Status: {opp.status}
                  </span>
                </div>
                <div className="hidden sm:block">
                  <h2 className="font-display mt-2.5 text-2xl font-bold tracking-tight text-white">{opp.title}</h2>
                  <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-300">
                    <span className="flex items-center gap-1.5 font-semibold text-white">
                      <Building2 className="h-3.5 w-3.5 text-indigo-300" />
                      {opp.company_or_client}
                    </span>
                    <span className="flex items-center gap-1.5">
                      <MapPin className="h-3.5 w-3.5 text-indigo-300" />
                      {opp.location} ({opp.work_mode})
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <div className="sm:hidden shrink-0 rounded-xl border border-white/20 bg-white/10 px-2.5 py-1.5 text-center backdrop-blur-sm tabular-nums">
              <div className="font-display text-lg font-extrabold leading-tight text-white">{opp.match_score}%</div>
              <div className="text-[10px] font-medium text-indigo-200">Match</div>
            </div>
          </div>

          {/* Full-width Title & Meta on Mobile */}
          <div className="sm:hidden">
            <h2 className="font-display text-lg font-bold leading-snug tracking-tight text-white">{opp.title}</h2>
            <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-300">
              <span className="flex items-center gap-1.5 font-semibold text-white">
                <Building2 className="h-3.5 w-3.5 shrink-0 text-indigo-300" />
                {opp.company_or_client}
              </span>
              <span className="flex items-center gap-1.5">
                <MapPin className="h-3.5 w-3.5 shrink-0 text-indigo-300" />
                {opp.location} ({opp.work_mode})
              </span>
            </div>
          </div>

          <div className="hidden sm:block shrink-0 rounded-2xl border border-white/20 bg-white/10 px-4 py-2.5 text-center backdrop-blur-sm tabular-nums">
            <div className="font-display text-2xl font-extrabold text-white">{opp.match_score}%</div>
            <div className="text-[11px] font-medium text-indigo-200">Profile Match</div>
          </div>
        </div>

        {/* Action Toolbar */}
        <div className="relative z-10 mt-4 grid grid-cols-2 gap-2 sm:mt-5 sm:flex sm:flex-wrap sm:items-center sm:gap-2.5">
          <button
            onClick={() => onPrepare(opp, jdFullMatch)}
            disabled={preparing}
            className="col-span-2 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 px-4 py-2.5 text-xs font-semibold text-white shadow-md shadow-indigo-600/25 transition-all hover:from-indigo-500 hover:to-blue-500 disabled:opacity-60 cursor-pointer sm:w-auto"
          >
            {preparing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileText className="h-3.5 w-3.5" />}
            {opp.resume_pdf_path ? "Regenerate / Preview PDF" : "Generate Tailored PDF"}
          </button>

          <button
            type="button"
            onClick={() => setJdFullMatch((v) => !v)}
            title="Switch between strict Verified Profile facts and full JD keyword match (for Codegnan ATS)"
            className={`col-span-2 inline-flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-[11px] font-semibold transition-colors cursor-pointer sm:col-span-1 sm:w-auto ${
              jdFullMatch
                ? "border-amber-300/60 bg-amber-400/20 text-amber-100 hover:bg-amber-400/30"
                : "border-white/20 bg-white/10 text-slate-200 hover:bg-white/20"
            }`}
          >
            <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
            {jdFullMatch ? "Mode: JD Full-Match (Codegnan)" : "Mode: Verified Profile"}
          </button>

          {!details && (
            <button
              onClick={() => onEnrich(opp)}
              disabled={isEnriching}
              className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3 py-2.5 text-xs font-medium text-white backdrop-blur-sm transition-colors hover:bg-white/20 disabled:opacity-60 cursor-pointer sm:px-3.5"
            >
              {isEnriching ? <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin" /> : <Sparkles className="h-3.5 w-3.5 shrink-0" />}
              <span className="truncate">Fetch Job &amp; Rounds</span>
            </button>
          )}

          <a
            href={opp.url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3 py-2.5 text-xs font-medium text-white backdrop-blur-sm transition-colors hover:bg-white/20 sm:px-3.5"
          >
            <Globe className="h-3.5 w-3.5 shrink-0" />
            <span className="truncate">Open Post</span>
            <ExternalLink className="h-3 w-3 shrink-0" />
          </a>

          {opp.status !== "applied" && (
            <button
              onClick={() => onMarkApplied(opp.id)}
              className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2.5 text-xs font-semibold text-white shadow-sm transition-colors hover:bg-emerald-500 cursor-pointer sm:px-3.5"
            >
              <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
              Mark Applied
            </button>
          )}

          {opp.status !== "skipped" && opp.status !== "applied" && (
            <button
              onClick={() => onSkip(opp.id)}
              className="inline-flex items-center justify-center gap-1 rounded-xl border border-white/15 bg-white/5 px-3 py-2.5 text-xs text-slate-300 transition-colors hover:bg-white/10 hover:text-white cursor-pointer sm:ml-auto sm:border-0 sm:bg-transparent sm:py-2"
            >
              <SkipForward className="h-3.5 w-3.5" />
              Skip
            </button>
          )}
        </div>
      </div>

      {/* Content Body (no inner scrollbar) */}
      <div className="space-y-4 bg-slate-50/70 p-4">
        {/* Salary, Eligibility & Match Summary */}
        <div className="grid gap-3 md:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Compensation &amp; Eligibility
            </div>
            <div className="mt-2 flex flex-wrap gap-2">
              <span
                className={`rounded-md border px-2.5 py-1 text-xs font-medium ${
                  SALARY_BADGE[opp.salary_label] || SALARY_BADGE["Not disclosed — verify with recruiter"]
                }`}
              >
                {opp.salary_label}
                {opp.salary_raw ? ` (${opp.salary_raw})` : ""}
              </span>
            </div>
            <p className="mt-2 text-xs font-medium text-slate-700">{opp.eligibility_status}</p>
            {opp.deadline && (
              <p className="mt-1 text-xs font-semibold text-rose-700">
                Apply Before / Deadline: {opp.deadline}
              </p>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Matched Skills
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {(opp.required_skills || []).length > 0 ? (
                opp.required_skills.map((s) => (
                  <span key={s} className="rounded-md border border-blue-200 bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-700">
                    {s}
                  </span>
                ))
              ) : (
                <span className="text-xs text-slate-500">Click "Fetch Full Job &amp; Rounds" to extract skills</span>
              )}
            </div>
          </div>
        </div>

        {/* Recruiter Contact, LinkedIn & Direct Email */}
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Recruiter Contact &amp; LinkedIn Outreach
            </div>
            <a
              href={`https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(
                `${opp.company_or_client || ""} recruiter OR HR`
              )}`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-blue-600 hover:underline"
            >
              <UserSearch className="h-3.5 w-3.5" />
              Find Recruiter / HR on LinkedIn
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>

          <div className="mt-2.5 flex flex-wrap items-center gap-3 text-xs text-slate-700">
            {details?.recruiter_contact?.name && (
              <span><strong>Contact:</strong> {details.recruiter_contact.name}</span>
            )}
            {details?.recruiter_contact?.phone && (
              <span><strong>Phone:</strong> {details.recruiter_contact.phone}</span>
            )}
            {details?.recruiter_contact?.linkedin_url && (
              <a
                href={details.recruiter_contact.linkedin_url}
                target="_blank"
                rel="noreferrer"
                className="font-medium text-blue-600 underline"
              >
                Recruiter LinkedIn Profile
              </a>
            )}
          </div>

          <div className="mt-2.5 flex flex-col gap-2 sm:flex-row sm:items-center">
            <div className="relative min-w-0 flex-1">
              <Mail className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <input
                type="email"
                placeholder="Recruiter email (auto-extracted if in post, or enter manually)"
                value={recruiterEmailInput}
                onChange={(e) => setRecruiterEmailInput(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-slate-50 py-2 pl-8 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:outline-none"
              />
            </div>
            <button
              onClick={() => onEmailRecruiter(opp.id, recruiterEmailInput)}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-slate-800 sm:w-auto"
            >
              <Send className="h-3.5 w-3.5" />
              Send Email + PDF
            </button>
          </div>
        </div>

        {/* Why it Matches & Gaps */}
        {(opp.match_reasons?.length > 0 || opp.skill_gaps?.length > 0) && (
          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 text-xs text-slate-800">
              <div className="mb-1 font-semibold text-emerald-900">Why It Matches</div>
              <ul className="list-disc space-y-1 pl-4">
                {(opp.match_reasons || []).map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 text-xs text-slate-800">
              <div className="mb-1 font-semibold text-amber-900">Gaps / Things to Verify</div>
              {opp.skill_gaps?.length > 0 ? (
                <ul className="list-disc space-y-1 pl-4">
                  {opp.skill_gaps.map((g, i) => (
                    <li key={i}>{g}</li>
                  ))}
                </ul>
              ) : (
                <p className="text-slate-600">No major gaps flagged.</p>
              )}
            </div>
          </div>
        )}

        {/* Enriched Job & Company Details */}
        {details && (
          <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 text-xs leading-relaxed text-slate-700">
            <div>
              <h3 className="mb-1 text-sm font-bold text-slate-900">Job Overview</h3>
              <p>{details.overview}</p>
            </div>

            {details.responsibilities?.length > 0 && (
              <div>
                <h3 className="mb-1 text-sm font-bold text-slate-900">Key Responsibilities</h3>
                <ul className="list-disc space-y-1 pl-5">
                  {details.responsibilities.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                <h4 className="mb-1.5 font-bold text-slate-900">Eligibility Criteria</h4>
                <p><span className="text-slate-500">Education:</span> {details.eligibility?.education || "Not mentioned"}</p>
                <p><span className="text-slate-500">Graduation Years:</span> {details.eligibility?.graduation_years || "Not mentioned"}</p>
                <p><span className="text-slate-500">Cutoff:</span> {details.eligibility?.percentage_cutoff || "Not mentioned"}</p>
                <p><span className="text-slate-500">Experience:</span> {details.eligibility?.experience || "Not mentioned"}</p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                <h4 className="mb-1.5 font-bold text-slate-900">Job &amp; Bond Details</h4>
                <p><span className="text-slate-500">Work Mode:</span> {details.job_details?.work_mode || "Not mentioned"}</p>
                <p><span className="text-slate-500">Interview Mode:</span> {details.job_details?.interview_mode || "Not mentioned"}</p>
                <p><span className="text-slate-500">Bond / Agreement:</span> {details.job_details?.bond_or_agreement || "Not mentioned"}</p>
                <p><span className="text-slate-500">Drive / Note:</span> {details.job_details?.drive_or_deadline_note || "Not mentioned"}</p>
              </div>
            </div>

            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5">
              <h4 className="mb-1 font-bold text-slate-900">Company &amp; Hiring Process</h4>
              {details.company_info?.website && (
                <p className="mb-1">
                  <span className="text-slate-500">Website: </span>
                  <a href={details.company_info.website} target="_blank" rel="noreferrer" className="font-medium text-blue-600 underline">
                    {details.company_info.website}
                  </a>
                </p>
              )}
              <p>{details.company_info?.hiring_process || "Not mentioned"}</p>
              {details.company_info?.interview_rounds?.length > 0 && details.company_info.interview_rounds[0] !== "Not mentioned" && (
                <ul className="mt-1 list-disc pl-5">
                  {details.company_info.interview_rounds.map((rd, i) => (
                    <li key={i}>{rd}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

        {/* Inline Tailored Resume PDF + Cover Letter & Apply Gate */}
        {(pdfUrl || opp.resume_pdf_path) && (
          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900">
                Tailored ATS Resume PDF &amp; Application Proposal
              </h3>
              {pdfUrl && (
                <a href={pdfUrl} target="_blank" rel="noreferrer" className="text-xs font-medium text-blue-600 hover:underline">
                  Open PDF in full tab
                </a>
              )}
            </div>

            <div className="grid gap-4 xl:grid-cols-2">
              <iframe
                src={pdfUrl}
                title="Tailored Resume PDF Preview"
                className="h-[460px] w-full rounded-xl border border-slate-200 bg-white"
              />
              <div className="flex flex-col">
                <label htmlFor="cover-letter-inline" className="mb-1.5 text-xs font-semibold text-slate-700">
                  Cover Letter / Proposal (Editable)
                </label>
                <textarea
                  id="cover-letter-inline"
                  value={coverLetter}
                  onChange={(e) => onChangeCoverLetter(e.target.value)}
                  className="h-[395px] w-full rounded-xl border border-slate-300 bg-slate-50 p-3 text-xs leading-relaxed text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
                />
                <div className="mt-3 flex flex-wrap items-center gap-3">
                  <button
                    onClick={onVerifyAndApply}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-blue-700"
                  >
                    <ShieldCheck className="h-4 w-4" />
                    Verify PDF &amp; Launch Guided Apply
                  </button>
                  {verified && (
                    <span className="text-xs font-medium text-emerald-700">
                      Verified &amp; ready
                    </span>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
