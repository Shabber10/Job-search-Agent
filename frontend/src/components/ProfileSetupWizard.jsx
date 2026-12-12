import React, { useState } from "react";
import { Github, CheckCircle2, Plus, Trash2, ArrowRight, ArrowLeft, Sparkles } from "lucide-react";

const STEPS = [
  "Identity & GitHub",
  "Education",
  "Skills & Preferences",
  "Internship & Projects",
  "Certs & Achievements",
];

export default function ProfileSetupWizard({ initialProfile, onSaved, onCancel }) {
  const base = initialProfile || {};
  const [step, setStep] = useState(0);
  const [ghUser, setGhUser] = useState((base.github_short || "").replace("github.com/", ""));
  const [importing, setImporting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  const [profile, setProfile] = useState({
    name: base.name || "",
    email: base.email || "",
    phone: base.phone || "",
    location: base.location || "",
    relocation: base.relocation || "Open to relocation within India",
    github: base.github || "",
    github_short: base.github_short || "",
    linkedin: base.linkedin || "",
    linkedin_short: base.linkedin_short || "",
    portfolio: base.portfolio || "",
    credly: base.credly || "",
    education: Array.isArray(base.education) && base.education.length
      ? base.education
      : [{ institution: "", degree: "", year: "2022 – 2026" }],
    skills: {
      languages: base.skills?.languages || "",
      frontend: base.skills?.frontend || "",
      backend: base.skills?.backend || "",
      databases: base.skills?.databases || "",
      ai_automation: base.skills?.ai_automation || "",
      tools: base.skills?.tools || "",
    },
    preferences: {
      graduation_year: base.preferences?.graduation_year || "2026",
      cgpa: base.preferences?.cgpa || "",
      min_lpa_home: base.preferences?.min_lpa_home ?? 3.5,
      min_lpa_metro: base.preferences?.min_lpa_metro ?? 4.0,
      min_lpa_any: base.preferences?.min_lpa_any ?? 6.0,
      home_city: base.preferences?.home_city || "",
    },
    internship: {
      role: base.internship?.role || "",
      company: base.internship?.company || "",
      location: base.internship?.location || "",
      duration: base.internship?.duration || "",
      tools: base.internship?.tools || [],
      bullets: Array.isArray(base.internship?.bullets) && base.internship.bullets.length
        ? base.internship.bullets
        : ["", "", ""],
    },
    projects: Array.isArray(base.projects) && base.projects.length ? base.projects : [],
    certifications: base.certifications || "",
    achievements: base.achievements || "",
  });

  async function handleGitHubImport() {
    if (!ghUser.trim()) return;
    setImporting(true);
    setMsg("");
    try {
      const res = await fetch("/api/profiles/import-github", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: ghUser.trim() }),
      });
      const data = await res.json();
      if (!res.ok || data.ok === false) {
        setMsg(data.error || data.detail || "GitHub import failed.");
        return;
      }
      setProfile((p) => ({
        ...p,
        name: p.name || data.name || "",
        location: p.location || data.location || "",
        github: data.github || p.github,
        github_short: data.github_short || p.github_short,
        portfolio: p.portfolio || data.portfolio || "",
        projects: p.projects.length ? p.projects : (data.projects || []),
      }));
      setMsg(`Imported ${data.projects?.length || 0} repositories from GitHub (@${ghUser.trim()}).`);
    } catch {
      setMsg("Could not reach GitHub API.");
    } finally {
      setImporting(false);
    }
  }

  async function handleSave() {
    setSaving(true);
    setMsg("");
    try {
      const cleaned = {
        ...profile,
        name: (profile.name || "").toUpperCase(),
        internship: {
          ...profile.internship,
          bullets: (profile.internship.bullets || []).filter((b) => b.trim()),
        },
      };
      const res = await fetch("/api/profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile: cleaned, is_complete: true }),
      });
      const data = await res.json();
      if (!res.ok) {
        setMsg(data.detail || "Failed to save profile.");
        return;
      }
      onSaved(data.facts);
    } catch {
      setMsg("Network error saving profile.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8 px-4 sm:px-8">
      <div className="max-w-4xl mx-auto bg-white rounded-3xl border border-slate-200/80 shadow-xl shadow-slate-200/60 overflow-hidden">
        {/* Header */}
        <div className="relative overflow-hidden bg-gradient-to-r from-[#0b1120] via-slate-900 to-indigo-950 text-white px-6 py-6 flex flex-wrap items-center justify-between gap-4">
          <div className="relative z-10">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-indigo-300 mb-1">
              Step {step + 1} of {STEPS.length} &bull; {Math.round(((step + 1) / STEPS.length) * 100)}% Complete
            </div>
            <h1 className="font-display text-xl font-bold tracking-tight">Candidate Profile Setup</h1>
            <p className="text-xs text-slate-300 mt-0.5">
              All resumes, match scores, and recruiter emails are generated strictly from these verified details.
            </p>
          </div>
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              className="relative z-10 px-3.5 py-2 rounded-xl border border-white/15 bg-white/10 hover:bg-white/20 text-xs font-semibold cursor-pointer transition"
            >
              Back to Portal
            </button>
          )}
        </div>
        <div className="h-1 w-full bg-slate-200">
          <div
            className="h-full bg-gradient-to-r from-indigo-600 to-blue-500 transition-all duration-300"
            style={{ width: `${((step + 1) / STEPS.length) * 100}%` }}
          />
        </div>

        {/* Stepper */}
        <div className="thin-scroll px-4 sm:px-6 py-3 bg-slate-50 border-b border-slate-200 flex flex-nowrap overflow-x-auto gap-2">
          {STEPS.map((label, idx) => (
            <button
              key={label}
              type="button"
              onClick={() => setStep(idx)}
              className={`shrink-0 whitespace-nowrap px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition cursor-pointer ${
                step === idx
                  ? "bg-blue-600 text-white"
                  : idx < step
                  ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                  : "bg-white text-slate-600 border border-slate-200"
              }`}
            >
              {idx < step ? <CheckCircle2 className="w-3.5 h-3.5" /> : <span>{idx + 1}.</span>}
              {label}
            </button>
          ))}
        </div>

        <div className="p-6 space-y-5">
          {msg && (
            <div className="rounded-xl bg-blue-50 border border-blue-200 px-4 py-2.5 text-sm text-blue-800">
              {msg}
            </div>
          )}

          {step === 0 && (
            <div className="space-y-4">
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 flex flex-wrap items-center gap-3">
                <Github className="w-5 h-5 text-slate-800 shrink-0" />
                <div className="flex-1 min-w-[200px]">
                  <p className="text-xs font-semibold text-slate-800">Auto-Import from GitHub</p>
                  <p className="text-xs text-slate-500">Pull your name, portfolio, and top repositories with dates.</p>
                </div>
                <div className="w-full sm:w-auto flex items-center gap-2">
                  <input
                    type="text"
                    value={ghUser}
                    onChange={(e) => setGhUser(e.target.value)}
                    placeholder="GitHub username"
                    className="min-w-0 flex-1 sm:w-44 px-3 py-1.5 text-sm rounded-lg border border-slate-300 bg-white"
                  />
                  <button
                    type="button"
                    disabled={importing}
                    onClick={handleGitHubImport}
                    className="shrink-0 px-3.5 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    {importing ? "Importing..." : "Import"}
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {[
                  ["Full Name", "name", "e.g. PRIYA SHARMA"],
                  ["Email", "email", "you@example.com"],
                  ["Phone", "phone", "+91 9876543210"],
                  ["Current Location", "location", "Hyderabad, Telangana, India"],
                  ["GitHub URL", "github", "https://github.com/username"],
                  ["LinkedIn URL", "linkedin", "https://linkedin.com/in/username"],
                  ["Portfolio URL", "portfolio", "https://yourportfolio.app"],
                  ["Relocation Preference", "relocation", "Open to relocation within India"],
                ].map(([label, key, ph]) => (
                  <div key={key}>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">{label}</label>
                    <input
                      type="text"
                      value={profile[key] || ""}
                      onChange={(e) => {
                        const val = e.target.value;
                        setProfile((p) => {
                          const next = { ...p, [key]: val };
                          if (key === "github") next.github_short = val.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "");
                          if (key === "linkedin") next.linkedin_short = val.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "");
                          return next;
                        });
                      }}
                      placeholder={ph}
                      className="w-full px-3 py-2 text-sm rounded-xl border border-slate-300"
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          {step === 1 && (
            <div className="space-y-4">
              {profile.education.map((edu, idx) => (
                <div key={idx} className="p-4 rounded-xl border border-slate-200 bg-slate-50 grid grid-cols-1 sm:grid-cols-3 gap-3 relative">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Institution</label>
                    <input
                      type="text"
                      value={edu.institution}
                      onChange={(e) => {
                        const next = [...profile.education];
                        next[idx] = { ...next[idx], institution: e.target.value };
                        setProfile({ ...profile, education: next });
                      }}
                      placeholder="University / College"
                      className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 bg-white"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Degree &amp; CGPA</label>
                    <input
                      type="text"
                      value={edu.degree}
                      onChange={(e) => {
                        const next = [...profile.education];
                        next[idx] = { ...next[idx], degree: e.target.value };
                        setProfile({ ...profile, education: next });
                      }}
                      placeholder="B.Tech CSE (CGPA: 8.2 / 10)"
                      className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 bg-white"
                    />
                  </div>
                  <div className="flex gap-2 items-end">
                    <div className="flex-1">
                      <label className="block text-xs font-semibold text-slate-700 mb-1">Years</label>
                      <input
                        type="text"
                        value={edu.year}
                        onChange={(e) => {
                          const next = [...profile.education];
                          next[idx] = { ...next[idx], year: e.target.value };
                          setProfile({ ...profile, education: next });
                        }}
                        placeholder="2022 – 2026"
                        className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 bg-white"
                      />
                    </div>
                    {profile.education.length > 1 && (
                      <button
                        type="button"
                        onClick={() => setProfile({ ...profile, education: profile.education.filter((_, i) => i !== idx) })}
                        className="p-2 text-rose-600 hover:bg-rose-50 rounded-lg cursor-pointer"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
              <button
                type="button"
                onClick={() => setProfile({ ...profile, education: [...profile.education, { institution: "", degree: "", year: "" }] })}
                className="px-3.5 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50 inline-flex items-center gap-1.5 cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5" /> Add Education
              </button>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {[
                  ["Programming Languages", "languages", "Python, JavaScript, SQL"],
                  ["Frontend", "frontend", "React.js, HTML5, CSS3, Tailwind CSS"],
                  ["Backend & APIs", "backend", "Node.js, Express.js, Flask, REST APIs"],
                  ["Databases", "databases", "PostgreSQL, MySQL, SQLite"],
                  ["AI / Automation", "ai_automation", "Generative AI, Gemini API, Pytest"],
                  ["Tools & Platforms", "tools", "Git, GitHub, VS Code, Postman"],
                ].map(([label, key, ph]) => (
                  <div key={key}>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">{label}</label>
                    <input
                      type="text"
                      value={profile.skills[key] || ""}
                      onChange={(e) => setProfile({ ...profile, skills: { ...profile.skills, [key]: e.target.value } })}
                      placeholder={ph}
                      className="w-full px-3 py-2 text-sm rounded-xl border border-slate-300"
                    />
                  </div>
                ))}
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-slate-200">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Grad Year</label>
                  <input
                    type="text"
                    value={profile.preferences.graduation_year}
                    onChange={(e) => setProfile({ ...profile, preferences: { ...profile.preferences, graduation_year: e.target.value } })}
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-300"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">CGPA / %</label>
                  <input
                    type="text"
                    value={profile.preferences.cgpa}
                    onChange={(e) => setProfile({ ...profile, preferences: { ...profile.preferences, cgpa: e.target.value } })}
                    placeholder="7.5 / 10"
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-300"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Min Metro LPA</label>
                  <input
                    type="number"
                    step="0.5"
                    value={profile.preferences.min_lpa_metro}
                    onChange={(e) => setProfile({ ...profile, preferences: { ...profile.preferences, min_lpa_metro: Number(e.target.value) } })}
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-300"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Min Any-India LPA</label>
                  <input
                    type="number"
                    step="0.5"
                    value={profile.preferences.min_lpa_any}
                    onChange={(e) => setProfile({ ...profile, preferences: { ...profile.preferences, min_lpa_any: Number(e.target.value) } })}
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-300"
                  />
                </div>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-5">
              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-3">
                <h3 className="text-sm font-bold text-slate-800">Internship / Experience</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <input
                    type="text"
                    placeholder="Role (e.g. Software Intern)"
                    value={profile.internship.role}
                    onChange={(e) => setProfile({ ...profile, internship: { ...profile.internship, role: e.target.value } })}
                    className="px-3 py-2 text-sm rounded-lg border border-slate-300 bg-white"
                  />
                  <input
                    type="text"
                    placeholder="Company"
                    value={profile.internship.company}
                    onChange={(e) => setProfile({ ...profile, internship: { ...profile.internship, company: e.target.value } })}
                    className="px-3 py-2 text-sm rounded-lg border border-slate-300 bg-white"
                  />
                  <input
                    type="text"
                    placeholder="Location"
                    value={profile.internship.location}
                    onChange={(e) => setProfile({ ...profile, internship: { ...profile.internship, location: e.target.value } })}
                    className="px-3 py-2 text-sm rounded-lg border border-slate-300 bg-white"
                  />
                  <input
                    type="text"
                    placeholder="Duration (e.g. Jan 2026 – Apr 2026)"
                    value={profile.internship.duration}
                    onChange={(e) => setProfile({ ...profile, internship: { ...profile.internship, duration: e.target.value } })}
                    className="px-3 py-2 text-sm rounded-lg border border-slate-300 bg-white"
                  />
                </div>
                <div className="space-y-2">
                  <label className="block text-xs font-semibold text-slate-600">Impact Bullets (with metrics)</label>
                  {(profile.internship.bullets || []).map((b, bi) => (
                    <input
                      key={bi}
                      type="text"
                      value={b}
                      placeholder={`Bullet ${bi + 1}`}
                      onChange={(e) => {
                        const nextB = [...profile.internship.bullets];
                        nextB[bi] = e.target.value;
                        setProfile({ ...profile, internship: { ...profile.internship, bullets: nextB } });
                      }}
                      className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 bg-white"
                    />
                  ))}
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-slate-800">Projects ({profile.projects.length})</h3>
                  <button
                    type="button"
                    onClick={() =>
                      setProfile({
                        ...profile,
                        projects: [
                          ...profile.projects,
                          { id: `proj-${Date.now()}`, name: "", date: "2026", stack: "", url: "", demo: "", tags: [], bullets: ["", "", ""] },
                        ],
                      })
                    }
                    className="px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700 text-xs font-semibold inline-flex items-center gap-1 cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add Project
                  </button>
                </div>
                {profile.projects.map((proj, pi) => (
                  <div key={proj.id || pi} className="p-4 rounded-xl border border-slate-200 space-y-2">
                    <div className="flex items-center gap-2">
                      <input
                        type="text"
                        placeholder="Project Name – Short Subtitle"
                        value={proj.name}
                        onChange={(e) => {
                          const next = [...profile.projects];
                          next[pi] = { ...next[pi], name: e.target.value };
                          setProfile({ ...profile, projects: next });
                        }}
                        className="flex-1 px-3 py-1.5 text-sm rounded-lg border border-slate-300"
                      />
                      <input
                        type="text"
                        placeholder="Date (e.g. July 2026)"
                        value={proj.date || ""}
                        onChange={(e) => {
                          const next = [...profile.projects];
                          next[pi] = { ...next[pi], date: e.target.value };
                          setProfile({ ...profile, projects: next });
                        }}
                        className="w-36 px-3 py-1.5 text-sm rounded-lg border border-slate-300"
                      />
                      <button
                        type="button"
                        onClick={() => setProfile({ ...profile, projects: profile.projects.filter((_, i) => i !== pi) })}
                        className="p-1.5 text-rose-600 hover:bg-rose-50 rounded-lg cursor-pointer"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                      <input
                        type="text"
                        placeholder="Tech Stack"
                        value={proj.stack || ""}
                        onChange={(e) => {
                          const next = [...profile.projects];
                          next[pi] = { ...next[pi], stack: e.target.value };
                          setProfile({ ...profile, projects: next });
                        }}
                        className="px-3 py-1.5 text-xs rounded-lg border border-slate-300"
                      />
                      <input
                        type="text"
                        placeholder="GitHub URL"
                        value={proj.url || ""}
                        onChange={(e) => {
                          const next = [...profile.projects];
                          next[pi] = { ...next[pi], url: e.target.value };
                          setProfile({ ...profile, projects: next });
                        }}
                        className="px-3 py-1.5 text-xs rounded-lg border border-slate-300"
                      />
                      <input
                        type="text"
                        placeholder="Live Demo URL"
                        value={proj.demo || ""}
                        onChange={(e) => {
                          const next = [...profile.projects];
                          next[pi] = { ...next[pi], demo: e.target.value };
                          setProfile({ ...profile, projects: next });
                        }}
                        className="px-3 py-1.5 text-xs rounded-lg border border-slate-300"
                      />
                    </div>
                    {(proj.bullets || []).map((b, bi) => (
                      <input
                        key={bi}
                        type="text"
                        placeholder={`Project bullet ${bi + 1}`}
                        value={b}
                        onChange={(e) => {
                          const next = [...profile.projects];
                          const nextB = [...(next[pi].bullets || [])];
                          nextB[bi] = e.target.value;
                          next[pi] = { ...next[pi], bullets: nextB };
                          setProfile({ ...profile, projects: next });
                        }}
                        className="w-full px-3 py-1.5 text-xs rounded-lg border border-slate-300"
                      />
                    ))}
                  </div>
                ))}
              </div>
            </div>
          )}

          {step === 4 && (
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Certifications (comma-separated)</label>
                <textarea
                  rows={3}
                  value={profile.certifications}
                  onChange={(e) => setProfile({ ...profile, certifications: e.target.value })}
                  placeholder="e.g. Cisco Python Essentials 1 & 2, Infosys Database & SQL"
                  className="w-full px-3 py-2 text-sm rounded-xl border border-slate-300"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Achievements &amp; Leadership</label>
                <textarea
                  rows={3}
                  value={profile.achievements}
                  onChange={(e) => setProfile({ ...profile, achievements: e.target.value })}
                  placeholder="e.g. Team Lead — Hackathon Winner; Open-Source Contributor"
                  className="w-full px-3 py-2 text-sm rounded-xl border border-slate-300"
                />
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 flex items-center justify-between">
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            className="px-4 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700 disabled:opacity-40 inline-flex items-center gap-1.5 cursor-pointer"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Previous
          </button>
          <div className="flex items-center gap-2">
            {step < STEPS.length - 1 ? (
              <button
                type="button"
                onClick={() => setStep((s) => Math.min(STEPS.length - 1, s + 1))}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
              >
                Next <ArrowRight className="w-3.5 h-3.5" />
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={handleSave}
                className="px-5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
              >
                <CheckCircle2 className="w-4 h-4" />
                {saving ? "Saving..." : "Save Profile & Enter Portal"}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
