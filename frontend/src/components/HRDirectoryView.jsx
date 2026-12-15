import React, { useMemo, useState } from "react";
import {
  Building2,
  Check,
  Copy,
  ExternalLink,
  Mail,
  MapPin,
  Plus,
  Search,
  Send,
  Users,
  X,
} from "lucide-react";

const REGIONS = ["All", "Hyderabad", "India MNC", "North India"];

const STATUS_OPTIONS = [
  { value: "not_contacted", label: "Not Contacted", cls: "bg-slate-100 text-slate-700 border-slate-200" },
  { value: "request_sent", label: "Request Sent", cls: "bg-blue-50 text-blue-700 border-blue-200" },
  { value: "connected", label: "Connected", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  { value: "replied", label: "Replied", cls: "bg-indigo-50 text-indigo-700 border-indigo-200" },
];

export function HRDirectoryView({ hrContacts = [], onUpdateStatus, onAddContact, showToast }) {
  const [region, setRegion] = useState("All");
  const [query, setQuery] = useState("");
  const [copiedId, setCopiedId] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    name: "",
    role: "",
    company: "",
    company_founded: "2008",
    region: "Hyderabad",
    city: "Hyderabad, Telangana",
    linkedin_url: "",
    email: "",
  });

  const regionCounts = useMemo(() => {
    const counts = { All: hrContacts.length, Hyderabad: 0, "India MNC": 0, "North India": 0 };
    for (const hr of hrContacts) {
      if (counts[hr.region] !== undefined) counts[hr.region] += 1;
    }
    return counts;
  }, [hrContacts]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return hrContacts.filter((hr) => {
      if (region !== "All" && hr.region !== region) return false;
      if (!q) return true;
      const hay = `${hr.name} ${hr.role} ${hr.company} ${hr.city} ${hr.email || ""}`.toLowerCase();
      return hay.includes(q);
    });
  }, [hrContacts, region, query]);

  const handleCopy = async (text, key, label = "Connection note") => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(key);
      showToast?.(`${label} copied to clipboard`, "success");
      setTimeout(() => setCopiedId((prev) => (prev === key ? null : prev)), 1800);
    } catch {
      showToast?.("Copy failed — please copy manually", "error");
    }
  };

  const handleConnect = async (hr) => {
    if (hr.connection_note) {
      try {
        await navigator.clipboard.writeText(hr.connection_note);
        showToast?.(`Connection note copied! Paste it in LinkedIn for ${hr.name}.`, "success");
      } catch {
        // ignore clipboard error if blocked
      }
    }
    window.open(hr.linkedin_url, "_blank", "noopener,noreferrer");
    if (hr.status === "not_contacted") {
      onUpdateStatus?.(hr.id, "request_sent");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name.trim() || !form.company.trim()) return;
    setSaving(true);
    try {
      await onAddContact?.({
        ...form,
        company_founded: parseInt(form.company_founded, 10) || 2005,
      });
      setForm({
        name: "",
        role: "",
        company: "",
        company_founded: "2008",
        region: "Hyderabad",
        city: "Hyderabad, Telangana",
        linkedin_url: "",
        email: "",
      });
      setShowAdd(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-5 p-4 pb-24 sm:p-6">
      {/* Header */}
      <div className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white">
              <Users className="h-4.5 w-4.5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">HRs &amp; Recruiting Contacts</h1>
              <p className="text-xs text-slate-500">
                Hyderabad, India MNCs &amp; North India companies established before 2015 • Ready-to-send LinkedIn connection notes
              </p>
            </div>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setShowAdd((v) => !v)}
          className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-blue-700 cursor-pointer"
        >
          {showAdd ? <X className="h-3.5 w-3.5" /> : <Plus className="h-3.5 w-3.5" />}
          {showAdd ? "Cancel" : "Add HR Contact"}
        </button>
      </div>

      {/* Add HR Form */}
      {showAdd && (
        <form
          onSubmit={handleSubmit}
          className="grid grid-cols-1 gap-3 rounded-2xl border border-blue-200 bg-blue-50/40 p-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <input
            required
            placeholder="HR / Recruiter Name *"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          />
          <input
            placeholder="Role (e.g. Talent Acquisition Lead)"
            value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          />
          <input
            required
            placeholder="Company Name *"
            value={form.company}
            onChange={(e) => setForm({ ...form, company: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          />
          <input
            type="number"
            max="2014"
            placeholder="Founded Year (<2015)"
            value={form.company_founded}
            onChange={(e) => setForm({ ...form, company_founded: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          />
          <select
            value={form.region}
            onChange={(e) => setForm({ ...form, region: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            <option value="Hyderabad">Hyderabad</option>
            <option value="India MNC">India MNC</option>
            <option value="North India">North India</option>
          </select>
          <input
            placeholder="City (e.g. Gurugram, Haryana)"
            value={form.city}
            onChange={(e) => setForm({ ...form, city: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          />
          <input
            placeholder="LinkedIn URL (optional — auto-generated if blank)"
            value={form.linkedin_url}
            onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          />
          <div className="flex gap-2">
            <input
              placeholder="Email (optional)"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
            />
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
            >
              {saving ? "Saving..." : "Save"}
            </button>
          </div>
        </form>
      )}

      {/* Region Filters & Search */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-2">
          {REGIONS.map((r) => {
            const active = region === r;
            return (
              <button
                key={r}
                type="button"
                onClick={() => setRegion(r)}
                className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors cursor-pointer ${
                  active
                    ? "border-blue-600 bg-blue-600 text-white"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <span>{r}</span>
                <span
                  className={`rounded-md px-1.5 py-0.5 text-[10px] tabular-nums ${
                    active ? "bg-white/20 text-white" : "bg-slate-100 text-slate-600"
                  }`}
                >
                  {regionCounts[r] ?? 0}
                </span>
              </button>
            );
          })}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
          <input
            type="text"
            placeholder="Filter by HR name, company, city..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none"
          />
        </div>
      </div>

      {/* Cards Grid */}
      {filtered.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-500">
          No HR contacts match your filter.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {filtered.map((hr) => {
            const currentStatus =
              STATUS_OPTIONS.find((s) => s.value === hr.status) || STATUS_OPTIONS[0];
            return (
              <div
                key={hr.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs transition-shadow hover:shadow-sm"
              >
                <div className="space-y-3">
                  {/* Top Row */}
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h2 className="truncate text-sm font-bold text-slate-900">{hr.name}</h2>
                      <p className="text-xs font-medium text-slate-600">{hr.role}</p>
                      <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[11px]">
                        <span className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 font-semibold text-slate-800">
                          <Building2 className="h-3 w-3 text-slate-500" />
                          {hr.company}
                        </span>
                        <span className="rounded-md bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700">
                          Est. {hr.company_founded}
                        </span>
                        <span className="inline-flex items-center gap-1 rounded-md bg-blue-50 px-2 py-0.5 font-medium text-blue-700">
                          <MapPin className="h-3 w-3" />
                          {hr.city || hr.region}
                        </span>
                      </div>
                    </div>

                    <select
                      aria-label={`Connection status for ${hr.name}`}
                      value={hr.status || "not_contacted"}
                      onChange={(e) => onUpdateStatus?.(hr.id, e.target.value)}
                      className={`shrink-0 rounded-lg border px-2 py-1 text-[11px] font-semibold cursor-pointer ${currentStatus.cls}`}
                    >
                      {STATUS_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  {/* Email Row (if verified official email available) */}
                  {hr.email && (
                    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200/80 bg-slate-50 px-3 py-2 text-xs">
                      <Mail className="h-3.5 w-3.5 shrink-0 text-slate-500" />
                      <a
                        href={`mailto:${hr.email}`}
                        className="truncate font-medium text-blue-700 hover:underline"
                      >
                        {hr.email}
                      </a>
                      <button
                        type="button"
                        onClick={() => handleCopy(hr.email, `email-${hr.id}`, "Email")}
                        className="ml-auto inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[11px] font-medium text-slate-700 hover:bg-slate-100 cursor-pointer"
                      >
                        {copiedId === `email-${hr.id}` ? (
                          <Check className="h-3 w-3 text-emerald-600" />
                        ) : (
                          <Copy className="h-3 w-3" />
                        )}
                        {copiedId === `email-${hr.id}` ? "Copied" : "Copy"}
                      </button>
                    </div>
                  )}

                  {/* LinkedIn Connection Message */}
                  <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                    <div className="mb-1 flex items-center justify-between text-[11px] font-semibold text-slate-600">
                      <span>LinkedIn Connection Message</span>
                      <span className="tabular-nums text-slate-400">
                        {(hr.connection_note || "").length}/300 chars
                      </span>
                    </div>
                    <p className="text-xs leading-relaxed text-slate-800">{hr.connection_note}</p>
                  </div>
                </div>

                {/* Actions */}
                <div className="mt-3 flex flex-wrap items-center gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => handleConnect(hr)}
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-blue-600 px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-blue-700 cursor-pointer"
                  >
                    <Send className="h-3.5 w-3.5" />
                    Copy Note &amp; Open LinkedIn
                    <ExternalLink className="h-3 w-3 opacity-80" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleCopy(hr.connection_note, `note-${hr.id}`, "Connection note")}
                    className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
                  >
                    {copiedId === `note-${hr.id}` ? (
                      <Check className="h-3.5 w-3.5 text-emerald-600" />
                    ) : (
                      <Copy className="h-3.5 w-3.5" />
                    )}
                    {copiedId === `note-${hr.id}` ? "Copied" : "Copy Note"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
