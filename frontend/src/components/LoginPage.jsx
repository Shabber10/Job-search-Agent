import React, { useState } from "react";
import { Briefcase, CheckCircle2, Lock, Mail, ShieldCheck, User, ArrowRight } from "lucide-react";

export default function LoginPage({ onAuthenticated }) {
  const [mode, setMode] = useState("login"); // "login" | "register" | "forgot" | "reset"
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      if (mode === "forgot") {
        const res = await fetch("/api/auth/forgot-password", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email }),
        });
        const data = await res.json();
        if (!res.ok) {
          setError(data.detail || "Could not send reset code.");
          return;
        }
        setInfo(data.message || "Reset code sent.");
        setMode("reset");
        return;
      }

      if (mode === "reset") {
        const res = await fetch("/api/auth/reset-password", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, otp, new_password: newPassword }),
        });
        const data = await res.json();
        if (!res.ok) {
          setError(data.detail || "Invalid or expired reset code.");
          return;
        }
        setInfo(data.message || "Password updated. Please sign in.");
        setOtp("");
        setNewPassword("");
        setMode("login");
        return;
      }

      const endpoint = mode === "login" ? "/api/auth/login" : "/api/auth/register";
      const body = mode === "login" ? { email, password } : { email, password, full_name: fullName };
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.detail || "Authentication failed");
        return;
      }
      onAuthenticated(data);
    } catch (err) {
      setError("Network error. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col lg:flex-row">
      {/* Left executive brand panel */}
      <div className="lg:w-[46%] bg-[#0f172a] text-white p-8 lg:p-14 flex flex-col justify-between">
        <div>
          <div className="inline-flex items-center gap-2.5 px-3 py-1.5 rounded-full bg-white/10 border border-white/15 text-xs font-medium text-blue-200 mb-8">
            <ShieldCheck className="w-4 h-4 text-blue-400" />
            Official Career &amp; Application Portal
          </div>
          <div className="flex items-center gap-3 mb-5">
            <div className="w-11 h-11 rounded-xl bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-600/30">
              <Briefcase className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">CareerPilot AI</h1>
              <p className="text-xs text-slate-400">Autonomous Job Search &amp; ATS Resume Workspace</p>
            </div>
          </div>
          <h2 className="text-3xl lg:text-4xl font-bold leading-tight text-white mt-6 mb-4">
            Your private workspace for verified job discovery &amp; tailored applications.
          </h2>
          <p className="text-slate-300 text-sm leading-relaxed max-w-md">
            Each candidate gets an isolated workspace backed by Supabase: import your GitHub projects, build
            1-page ATS resumes grounded strictly in your verified facts, and track every application and interview.
          </p>
        </div>

        <div className="mt-10 space-y-3 border-t border-white/10 pt-8">
          {[
            "Private per-user opportunities, resumes, chats & interview prep",
            "One-click GitHub import & guided 5-step profile onboarding",
            "Truthful 1-page ATS PDFs with zero fabricated skills or claims",
          ].map((item) => (
            <div key={item} className="flex items-start gap-2.5 text-sm text-slate-200">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              <span>{item}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Right auth card */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md bg-white rounded-2xl border border-slate-200 shadow-sm p-8">
          <div className="flex rounded-xl bg-slate-100 p-1 mb-6">
            <button
              type="button"
              onClick={() => { setMode("login"); setError(""); }}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition ${
                mode === "login" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-700"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode("register"); setError(""); }}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition ${
                mode === "register" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-700"
              }`}
            >
              Create Account
            </button>
          </div>

          <h3 className="text-xl font-bold text-slate-900 mb-1">
            {mode === "login"
              ? "Welcome back"
              : mode === "register"
              ? "Create your candidate account"
              : mode === "forgot"
              ? "Reset your password"
              : "Enter 6-digit reset code"}
          </h3>
          <p className="text-sm text-slate-500 mb-6">
            {mode === "login"
              ? "Sign in to access your jobs, tailored resumes, and applications."
              : mode === "register"
              ? "Set up your private workspace in under 2 minutes."
              : mode === "forgot"
              ? "We will send a 6-digit verification code to your email."
              : "Check your inbox for the 6-digit code and choose a new password."}
          </p>

          {info && (
            <div className="mb-4 rounded-xl bg-emerald-50 border border-emerald-200 px-3.5 py-2.5 text-sm text-emerald-700">
              {info}
            </div>
          )}

          {error && (
            <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-sm text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Full Name</label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Priya Sharma"
                    className="w-full pl-10 pr-3.5 py-2.5 text-sm rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Email Address</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full pl-10 pr-3.5 py-2.5 text-sm rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>

            {(mode === "login" || mode === "register") && (
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-xs font-semibold text-slate-700">Password</label>
                  {mode === "login" && (
                    <button
                      type="button"
                      onClick={() => { setMode("forgot"); setError(""); setInfo(""); }}
                      className="text-xs font-semibold text-blue-600 hover:text-blue-700 cursor-pointer"
                    >
                      Forgot password?
                    </button>
                  )}
                </div>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full pl-10 pr-3.5 py-2.5 text-sm rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
            )}

            {mode === "reset" && (
              <>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">6-Digit Code</label>
                  <input
                    type="text"
                    required
                    value={otp}
                    onChange={(e) => setOtp(e.target.value)}
                    placeholder="123456"
                    className="w-full px-3.5 py-2.5 text-sm rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">New Password</label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full px-3.5 py-2.5 text-sm rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-semibold flex items-center justify-center gap-2 transition cursor-pointer"
            >
              {loading
                ? "Please wait..."
                : mode === "login"
                ? "Sign In to Portal"
                : mode === "register"
                ? "Create Account & Continue"
                : mode === "forgot"
                ? "Send 6-Digit Reset Code"
                : "Update Password"}
              {!loading && <ArrowRight className="w-4 h-4" />}
            </button>

            {(mode === "forgot" || mode === "reset") && (
              <button
                type="button"
                onClick={() => { setMode("login"); setError(""); setInfo(""); }}
                className="w-full text-center text-xs font-semibold text-slate-500 hover:text-slate-700 pt-1 cursor-pointer"
              >
                Back to Sign In
              </button>
            )}
          </form>
        </div>
      </div>
    </div>
  );
}
