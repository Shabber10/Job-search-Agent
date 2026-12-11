import React from "react";
import {
  Building2,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  FileText,
  Loader2,
  MapPin,
  SkipForward,
} from "lucide-react";

const SALARY_BADGE = {
  "Disclosed — meets target": "border-emerald-200 bg-emerald-50 text-emerald-700",
  "Disclosed — secondary": "border-amber-200 bg-amber-50 text-amber-800",
  "Disclosed — below target": "border-rose-200 bg-rose-50 text-rose-700",
  "Not disclosed — verify with recruiter": "border-slate-200 bg-slate-100 text-slate-600",
};

const STATUS_BADGE = {
  new: "border-blue-200 bg-blue-50 text-blue-700",
  prepared: "border-indigo-200 bg-indigo-50 text-indigo-700",
  applied: "border-emerald-200 bg-emerald-50 text-emerald-700",
  skipped: "border-slate-200 bg-slate-100 text-slate-500",
};

export function OpportunityCard({
  opp,
  details,
  isEnriching,
  onPrepare,
  onToggleDetails,
  onMarkApplied,
  onSkip,
}) {
  const scoreStyle =
    opp.match_score >= 80
      ? "border-emerald-200 bg-emerald-50 text-emerald-700"
      : opp.match_score >= 60
      ? "border-blue-200 bg-blue-50 text-blue-700"
      : "border-slate-200 bg-slate-100 text-slate-700";

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-colors hover:border-slate-300">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="rounded-md bg-slate-100 px-2.5 py-0.5 font-semibold text-slate-700">
              {opp.source}
            </span>
            <span className="rounded-md bg-slate-100 px-2 py-0.5 capitalize text-slate-600">
              {opp.post_type.replace("_", " ")}
            </span>
            <span
              className={`rounded-md border px-2 py-0.5 font-medium ${
                SALARY_BADGE[opp.salary_label] || SALARY_BADGE["Not disclosed — verify with recruiter"]
              }`}
            >
              {opp.salary_label}
              {opp.salary_raw ? ` (${opp.salary_raw})` : ""}
            </span>
            <span
              className={`rounded-md border px-2 py-0.5 font-medium capitalize ${
                STATUS_BADGE[opp.status] || STATUS_BADGE.new
              }`}
            >
              {opp.status}
            </span>
          </div>

          <h2 className="text-lg font-semibold tracking-tight text-slate-900">{opp.title}</h2>

          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-600">
            <span className="flex items-center gap-1.5 font-medium text-slate-800">
              <Building2 className="h-3.5 w-3.5 text-slate-400" />
              {opp.company_or_client}
            </span>
            <span className="flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5 text-slate-400" />
              {opp.location} ({opp.work_mode})
            </span>
            <span className="text-slate-600">{opp.eligibility_status}</span>
          </div>
        </div>

        <div className={`shrink-0 rounded-xl border px-3.5 py-2 text-center tabular-nums ${scoreStyle}`}>
          <div className="text-xl font-bold leading-none">{opp.match_score}%</div>
          <div className="mt-1 text-[11px] font-medium">Match</div>
        </div>
      </div>

      {opp.required_skills?.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {opp.required_skills.map((s) => (
            <span key={s} className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs font-medium text-slate-700">
              {s}
            </span>
          ))}
        </div>
      )}

      {(opp.match_reasons?.length > 0 || opp.skill_gaps?.length > 0) && (
        <div className="mt-3 grid gap-2 rounded-lg border border-slate-200/80 bg-slate-50 p-3 text-xs md:grid-cols-2">
          {opp.match_reasons?.length > 0 && (
            <div className="text-slate-700">
              <span className="font-semibold text-slate-900">Why it matches: </span>
              {opp.match_reasons.join(" • ")}
            </div>
          )}
          {opp.skill_gaps?.length > 0 && (
            <div className="text-amber-800">
              <span className="font-semibold">Verify / gaps: </span>
              {opp.skill_gaps.join(" • ")}
            </div>
          )}
        </div>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
        <button
          onClick={() => onPrepare(opp)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-blue-700"
        >
          <FileText className="h-3.5 w-3.5" />
          {opp.resume_pdf_path ? "Review PDF & Apply" : "Prepare Resume & Apply"}
        </button>

        <button
          onClick={() => onToggleDetails(opp)}
          disabled={isEnriching}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-60"
        >
          {isEnriching ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin text-blue-600" />
          ) : details ? (
            <ChevronUp className="h-3.5 w-3.5 text-slate-500" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
          )}
          {details ? "Hide Details" : "Full Details & Rounds"}
        </button>

        <a
          href={opp.url}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50"
        >
          Open Post
          <ExternalLink className="h-3 w-3 text-slate-400" />
        </a>

        {opp.status !== "applied" && (
          <button
            onClick={() => onMarkApplied(opp.id)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-700 transition-colors hover:bg-emerald-100"
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            Mark Applied
          </button>
        )}

        {opp.status !== "skipped" && opp.status !== "applied" && (
          <button
            onClick={() => onSkip(opp.id)}
            className="ml-auto inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-700"
          >
            <SkipForward className="h-3.5 w-3.5" />
            Skip
          </button>
        )}
      </div>

      {details && (
        <div className="mt-4 space-y-3 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed text-slate-700">
          <div>
            <h3 className="mb-1 font-semibold text-slate-900">Job Overview</h3>
            <p>{details.overview}</p>
          </div>

          {details.responsibilities?.length > 0 && (
            <div>
              <h3 className="mb-1 font-semibold text-slate-900">Key Responsibilities</h3>
              <ul className="list-disc space-y-0.5 pl-5">
                {details.responsibilities.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-lg border border-slate-200 bg-white p-3">
              <h3 className="mb-1.5 font-semibold text-slate-900">Eligibility Criteria</h3>
              <p><span className="text-slate-500">Education:</span> {details.eligibility?.education || "Not mentioned"}</p>
              <p><span className="text-slate-500">Graduation Years:</span> {details.eligibility?.graduation_years || "Not mentioned"}</p>
              <p><span className="text-slate-500">Cutoff:</span> {details.eligibility?.percentage_cutoff || "Not mentioned"}</p>
              <p><span className="text-slate-500">Experience:</span> {details.eligibility?.experience || "Not mentioned"}</p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-3">
              <h3 className="mb-1.5 font-semibold text-slate-900">Job &amp; Bond Details</h3>
              <p><span className="text-slate-500">Work Mode:</span> {details.job_details?.work_mode || "Not mentioned"}</p>
              <p><span className="text-slate-500">Interview Mode:</span> {details.job_details?.interview_mode || "Not mentioned"}</p>
              <p><span className="text-slate-500">Bond / Agreement:</span> {details.job_details?.bond_or_agreement || "Not mentioned"}</p>
              <p><span className="text-slate-500">Drive / Note:</span> {details.job_details?.drive_or_deadline_note || "Not mentioned"}</p>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <h3 className="mb-1 font-semibold text-slate-900">Company &amp; Hiring Process</h3>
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
    </article>
  );
}
