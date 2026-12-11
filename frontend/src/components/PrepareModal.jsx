import React from "react";
import { CheckCircle2, Loader2, Send, ShieldCheck, X } from "lucide-react";

export function PrepareModal({
  activeOpp,
  preparing,
  pdfUrl,
  coverLetter,
  verified,
  onChangeCoverLetter,
  onClose,
  onVerifyAndApply,
  onMarkApplied,
}) {
  if (!activeOpp) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
    >
      <div className="flex max-h-[92vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <h3 id="modal-title" className="text-base font-bold text-slate-900">
              Verify Resume &amp; Proposal — {activeOpp.title}
            </h3>
            <p className="text-xs text-slate-500">
              {activeOpp.company_or_client} &bull; Inspect your tailored 1-page ATS PDF before launching guided apply.
            </p>
          </div>
          <button
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {preparing ? (
          <div className="flex flex-1 items-center justify-center py-24 text-sm text-slate-600">
            <Loader2 className="mr-2.5 h-6 w-6 animate-spin text-blue-600" />
            Generating tailored 1-page ATS Resume PDF &amp; proposal...
          </div>
        ) : (
          <div className="grid flex-1 gap-5 overflow-y-auto bg-slate-50 p-6 md:grid-cols-2">
            <div className="flex flex-col">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-700">
                  Tailored Resume PDF Preview
                </span>
                {pdfUrl && (
                  <a href={pdfUrl} target="_blank" rel="noreferrer" className="text-xs font-medium text-blue-600 hover:underline">
                    Open PDF in new tab
                  </a>
                )}
              </div>
              {pdfUrl ? (
                <iframe
                  src={pdfUrl}
                  title="Resume PDF Preview"
                  className="h-[540px] w-full rounded-xl border border-slate-200 bg-white shadow-xs"
                />
              ) : (
                <div className="flex h-[540px] items-center justify-center rounded-xl border border-slate-200 bg-white text-xs text-slate-500">
                  PDF not available
                </div>
              )}
            </div>

            <div className="flex flex-col">
              <label htmlFor="cover-letter-input" className="mb-2 text-xs font-semibold text-slate-700">
                Cover Letter / Freelance Proposal (Editable)
              </label>
              <textarea
                id="cover-letter-input"
                value={coverLetter}
                onChange={(e) => onChangeCoverLetter(e.target.value)}
                className="h-[440px] w-full rounded-xl border border-slate-200 bg-white p-3.5 text-xs leading-relaxed text-slate-800 shadow-xs focus:border-blue-500 focus:outline-none"
              />

              <div className="mt-4 flex flex-wrap items-center gap-3">
                <button
                  onClick={onVerifyAndApply}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-blue-700"
                >
                  <ShieldCheck className="h-4 w-4" />
                  Verify PDF &amp; Proceed to Apply
                </button>

                <button
                  onClick={() => onMarkApplied(activeOpp.id)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-700 transition-colors hover:bg-emerald-100"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  Mark as Applied
                </button>

                {verified && (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700">
                    <Send className="h-3.5 w-3.5" /> Verified &amp; Browser Launched
                  </span>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
