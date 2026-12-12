import React, { useState } from "react";
import {
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Eye,
  EyeOff,
  FileCheck2,
  KeyRound,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  User,
} from "lucide-react";

export default function LoginPage({ onAuthenticated }) {
  const [mode, setMode] = useState("login"); // "login" | "register" | "forgot" | "reset"
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [otp, setOtp] = useState("");
  const [demoOtp, setDemoOtp] = useState("");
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
        setInfo(data.message || "Reset code issued.");
        if (data.demo_otp) {
          setDemoOtp(data.demo_otp);
          setOtp(data.demo_otp);
        } else {
          setDemoOtp("");
        }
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
        setDemoOtp("");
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
    } catch {
      setError("Network error. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col lg:flex-row">
      {/* Left Executive Brand Panel (below auth card on mobile, left split on desktop) */}
      <div className="order-2 lg:order-1 relative lg:w-[48%] overflow-hidden bg-[#0b1120] text-white p-7 sm:p-12 lg:p-16 flex flex-col justify-between">
        <div
          className="pointer-events-none absolute inset-0 opacity-40"
          style={{
            background:
              "radial-gradient(circle at 15% 20%, rgba(79,70,229,0.45), transparent 45%), radial-gradient(circle at 85% 80%, rgba(16,185,129,0.22), transparent 45%)",
          }}
        />

        <div className="relative z-10">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3.5 py-1.5 text-xs font-medium text-indigo-200 backdrop-blur-sm">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Verified Career &amp; Application Workspace
          </div>

          <div className="mt-8 flex items-center gap-3.5">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-blue-600 shadow-lg shadow-indigo-600/30">
              <Briefcase className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="font-display text-2xl font-extrabold tracking-tight text-white">
                CareerPilot AI
              </h1>
              <p className="text-xs font-medium text-slate-400">
                Autonomous Job Discovery &amp; ATS Resume Portal
              </p>
            </div>
          </div>

          <h2 className="font-display mt-8 text-3xl sm:text-4xl font-extrabold leading-[1.15] tracking-tight text-white">
            Land better interviews with tailored, fact-verified applications.
          </h2>
          <p className="mt-4 max-w-lg text-sm leading-relaxed text-slate-300">
            Every candidate receives a private Supabase-backed workspace: import your GitHub repositories in one click,
            generate 1-page ATS PDFs grounded in your real experience, and manage applications end-to-end.
          </p>

          <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 gap-3.5 max-w-lg">
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-sm">
              <FileCheck2 className="h-5 w-5 text-indigo-400 mb-2" />
              <div className="text-xs font-semibold text-white">1-Page ATS PDFs</div>
              <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                Tailored per role with zero fabricated skills or generic fluff.
              </p>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-sm">
              <Sparkles className="h-5 w-5 text-emerald-400 mb-2" />
              <div className="text-xs font-semibold text-white">Multi-Source Discovery</div>
              <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                Salary, location &amp; fresher eligibility scored automatically.
              </p>
            </div>
          </div>
        </div>

        <div className="relative z-10 mt-10 flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-white/10 pt-6 text-xs text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" /> Isolated per-user data
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" /> GitHub auto-import
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" /> AI Copilot included
          </span>
        </div>
      </div>

      {/* Right Auth Panel (first above-the-fold on mobile) */}
      <div className="order-1 lg:order-2 flex-1 flex flex-col items-center justify-center p-4 sm:p-10 lg:p-14">
        <div className="mb-4 flex items-center gap-2.5 lg:hidden">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-blue-600 shadow-md">
            <Briefcase className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="font-display text-base font-extrabold text-slate-900">CareerPilot AI</div>
            <div className="text-[11px] text-slate-500">Official Career &amp; ATS Portal</div>
          </div>
        </div>
        <div className="w-full max-w-md rounded-3xl border border-slate-200/80 bg-white p-6 sm:p-9 shadow-xl shadow-slate-200/60">
          {(mode === "login" || mode === "register") && (
            <div className="grid grid-cols-2 rounded-2xl bg-slate-100 p-1.5 mb-7">
              <button
                type="button"
                onClick={() => { setMode("login"); setError(""); setInfo(""); }}
                className={`py-2.5 text-xs font-semibold rounded-xl transition cursor-pointer ${
                  mode === "login"
                    ? "bg-white text-slate-900 shadow-sm"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => { setMode("register"); setError(""); setInfo(""); }}
                className={`py-2.5 text-xs font-semibold rounded-xl transition cursor-pointer ${
                  mode === "register"
                    ? "bg-white text-slate-900 shadow-sm"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                Create Account
              </button>
            </div>
          )}

          <div className="mb-6">
            <h3 className="font-display text-2xl font-bold tracking-tight text-slate-900">
              {mode === "login"
                ? "Welcome back"
                : mode === "register"
                ? "Create your account"
                : mode === "forgot"
                ? "Reset your password"
                : "Verify recovery code"}
            </h3>
            <p className="mt-1.5 text-sm text-slate-500">
              {mode === "login"
                ? "Sign in to access your opportunities, ATS resumes, and applications."
                : mode === "register"
                ? "Set up your private workspace in under 2 minutes."
                : mode === "forgot"
                ? "Enter your account email to receive a 6-digit reset code."
                : "Enter the 6-digit recovery code and choose a new password."}
            </p>
          </div>

          {info && (
            <div className="mb-4 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
              {info}
            </div>
          )}

          {demoOtp && mode === "reset" && (
            <div className="mb-4 flex items-center justify-between rounded-2xl border border-indigo-200 bg-indigo-50 px-4 py-3">
              <div className="flex items-center gap-2 text-xs font-semibold text-indigo-900">
                <KeyRound className="h-4 w-4 text-indigo-600" />
                One-time recovery code:
              </div>
              <span className="rounded-lg bg-white px-2.5 py-1 font-mono text-sm font-bold tracking-widest text-indigo-700 shadow-xs">
                {demoOtp}
              </span>
            </div>
          )}

          {error && (
            <div className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700">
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
                    className="w-full pl-10 pr-3.5 py-2.5 text-sm rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30 focus:border-indigo-500 transition"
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
                  className="w-full pl-10 pr-3.5 py-2.5 text-sm rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30 focus:border-indigo-500 transition"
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
                      onClick={() => { setMode("forgot"); setError(""); setInfo(""); setDemoOtp(""); }}
                      className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 cursor-pointer"
                    >
                      Forgot password?
                    </button>
                  )}
                </div>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full pl-10 pr-10 py-2.5 text-sm rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30 focus:border-indigo-500 transition"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label="Toggle password visibility"
                    className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600 cursor-pointer"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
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
                    className="w-full px-3.5 py-2.5 font-mono text-sm tracking-widest rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30 focus:border-indigo-500 transition"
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
                    className="w-full px-3.5 py-2.5 text-sm rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30 focus:border-indigo-500 transition"
                  />
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-700 hover:to-blue-700 disabled:opacity-60 text-white text-sm font-semibold shadow-md shadow-indigo-600/20 flex items-center justify-center gap-2 transition cursor-pointer"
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
                onClick={() => { setMode("login"); setError(""); setInfo(""); setDemoOtp(""); }}
                className="w-full text-center text-xs font-semibold text-slate-500 hover:text-slate-800 pt-1 cursor-pointer"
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
