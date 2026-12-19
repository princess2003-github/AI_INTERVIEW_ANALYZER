import { useEffect, useState } from "react";
import { CheckCircle2, KeyRound, Save, UserCheck } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const { theme, setTheme } = useTheme();
  const [form, setForm] = useState({
    full_name: "",
    target_role: "",
    experience_level: "beginner",
    preferred_languages: "",
    target_skills: "",
    bio: "",
    theme_preference: "dark",
  });
  const [historySummary, setHistorySummary] = useState(null);
  const [statusMsg, setStatusMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [saving, setSaving] = useState(false);

  const [pwdForm, setPwdForm] = useState({ current_password: "", new_password: "" });
  const [pwdMsg, setPwdMsg] = useState("");

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name || "",
        target_role: user.target_role || "",
        experience_level: user.experience_level || "beginner",
        preferred_languages: (user.preferred_languages || []).join(", "),
        target_skills: (user.target_skills || []).join(", "),
        bio: user.bio || "",
        theme_preference: user.theme_preference || theme,
      });
    }
  }, [user, theme]);

  useEffect(() => {
    apiRequest("/api/auth/history-summary")
      .then(setHistorySummary)
      .catch(() => {});
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setStatusMsg("");
    setErrorMsg("");
    try {
      await updateProfile({
        full_name: form.full_name,
        target_role: form.target_role,
        experience_level: form.experience_level,
        preferred_languages: form.preferred_languages
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        target_skills: form.target_skills
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        bio: form.bio,
        theme_preference: form.theme_preference,
      });
      setTheme(form.theme_preference);
      setStatusMsg("Profile and preferences saved.");
    } catch (err) {
      setErrorMsg(err.message || "Failed to update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwdMsg("");
    try {
      await apiRequest("/api/auth/change-password", {
        method: "POST",
        body: JSON.stringify(pwdForm),
      });
      setPwdForm({ current_password: "", new_password: "" });
      setPwdMsg("Password updated successfully.");
    } catch (err) {
      setPwdMsg(err.message || "Password update failed.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Profile &amp; Settings</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Manage candidate profile, target skills, theme preferences, and account security.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={handleSave} className="lg:col-span-2 card-surface p-6 space-y-4">
          <div className="flex items-center gap-2 font-semibold text-base">
            <UserCheck className="h-4 w-4 text-indigo-500" />
            Candidate Profile
          </div>

          {statusMsg && (
            <div className="flex items-center gap-2 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900 px-3.5 py-2 text-sm text-emerald-700 dark:text-emerald-300">
              <CheckCircle2 className="h-4 w-4" />
              {statusMsg}
            </div>
          )}
          {errorMsg && (
            <div className="rounded-lg bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 px-3.5 py-2 text-sm text-rose-700 dark:text-rose-300">
              {errorMsg}
            </div>
          )}

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1.5">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1.5">Target Role</label>
              <input
                type="text"
                value={form.target_role}
                onChange={(e) => setForm({ ...form, target_role: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1.5">Experience Level</label>
              <select
                value={form.experience_level}
                onChange={(e) => setForm({ ...form, experience_level: e.target.value })}
                className="input-field"
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1.5">Theme Preference</label>
              <select
                value={form.theme_preference}
                onChange={(e) => setForm({ ...form, theme_preference: e.target.value })}
                className="input-field"
              >
                <option value="dark">Dark Mode</option>
                <option value="light">Light Mode</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1.5">
              Preferred Programming Languages (comma-separated)
            </label>
            <input
              type="text"
              value={form.preferred_languages}
              onChange={(e) => setForm({ ...form, preferred_languages: e.target.value })}
              placeholder="Python, JavaScript, SQL"
              className="input-field"
            />
          </div>

          <div>
            <label className="block text-xs font-medium mb-1.5">
              Target Technical Skills (comma-separated)
            </label>
            <input
              type="text"
              value={form.target_skills}
              onChange={(e) => setForm({ ...form, target_skills: e.target.value })}
              placeholder="PyTorch, FastAPI, Docker, Kubernetes"
              className="input-field"
            />
          </div>

          <div>
            <label className="block text-xs font-medium mb-1.5">Academic / Career Bio</label>
            <textarea
              rows={3}
              value={form.bio}
              onChange={(e) => setForm({ ...form, bio: e.target.value })}
              placeholder="Final-year CS student focusing on NLP and distributed ML systems."
              className="input-field"
            />
          </div>

          <button type="submit" disabled={saving} className="btn-primary">
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Profile"}
          </button>
        </form>

        <div className="space-y-6">
          <div className="card-surface p-6">
            <h2 className="text-base font-semibold">Interview Activity Summary</h2>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-3 border border-slate-200 dark:border-slate-800">
                <div className="text-xs text-slate-500">Total Sessions</div>
                <div className="mt-1 text-xl font-bold">
                  {historySummary?.total_sessions ?? 0}
                </div>
              </div>
              <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-3 border border-slate-200 dark:border-slate-800">
                <div className="text-xs text-slate-500">Avg. Score</div>
                <div className="mt-1 text-xl font-bold">
                  {historySummary?.average_score ?? 0}%
                </div>
              </div>
            </div>
          </div>

          <form onSubmit={handlePasswordChange} className="card-surface p-6 space-y-3">
            <div className="flex items-center gap-2 font-semibold text-base">
              <KeyRound className="h-4 w-4 text-indigo-500" />
              Update Password
            </div>
            {pwdMsg && <p className="text-xs text-indigo-500">{pwdMsg}</p>}
            <input
              type="password"
              required
              placeholder="Current password"
              value={pwdForm.current_password}
              onChange={(e) => setPwdForm({ ...pwdForm, current_password: e.target.value })}
              className="input-field"
            />
            <input
              type="password"
              required
              minLength={6}
              placeholder="New password"
              value={pwdForm.new_password}
              onChange={(e) => setPwdForm({ ...pwdForm, new_password: e.target.value })}
              className="input-field"
            />
            <button type="submit" className="btn-secondary w-full">
              Change Password
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

