import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { BookOpen, CheckCircle2, Compass, Download, TrendingUp, AlertCircle } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";

export default function PerformanceReportPage() {
  const { sessionId } = useParams();
  const [reports, setReports] = useState([]);
  const [activeReport, setActiveReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        if (sessionId) {
          const rep = await apiRequest(`/api/reports/session/${sessionId}`);
          setActiveReport(rep);
        }
        const list = await apiRequest("/api/reports");
        setReports(list);
        if (!sessionId && list.length > 0) {
          setActiveReport(list[0]);
        }
      } catch (err) {
        setError(err.message || "Failed to load performance report.");
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [sessionId]);

  const exportJson = () => {
    if (!activeReport) return;
    const blob = new Blob([JSON.stringify(activeReport, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `skillpulse-report-session-${activeReport.session_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) {
    return <div className="card-surface p-6 text-sm text-slate-500">Loading performance report...</div>;
  }

  if (error) {
    return <div className="card-surface p-6 text-sm text-rose-500">{error}</div>;
  }

  if (!activeReport) {
    return (
      <div className="card-surface p-10 text-center space-y-3">
        <BookOpen className="h-8 w-8 mx-auto text-indigo-500" />
        <h2 className="text-lg font-semibold">No Performance Reports Generated Yet</h2>
        <p className="text-sm text-slate-500 max-w-md mx-auto">
          Complete an adaptive technical interview to unlock your skill-gap breakdown, missing concepts, and personalized learning roadmap.
        </p>
        <Link to="/interview/setup" className="btn-primary inline-flex mt-2">
          Start Adaptive Interview
        </Link>
      </div>
    );
  }

  const skillChartData = Object.entries(activeReport.skill_breakdown || {}).map(([skill, score]) => ({
    skill,
    score,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Candidate Performance Report</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Session #{activeReport.session_id} • Generated{" "}
            {new Date(activeReport.created_at).toLocaleString()}
          </p>
        </div>

        <div className="flex items-center gap-3">
          {reports.length > 1 && (
            <select
              value={activeReport.session_id}
              onChange={(e) => {
                const found = reports.find((r) => r.session_id === Number(e.target.value));
                if (found) setActiveReport(found);
              }}
              className="input-field w-48"
            >
              {reports.map((r) => (
                <option key={r.id} value={r.session_id}>
                  Session #{r.session_id} ({r.overall_score}%)
                </option>
              ))}
            </select>
          )}
          <button onClick={exportJson} className="btn-secondary">
            <Download className="h-4 w-4" />
            Export JSON
          </button>
        </div>
      </div>

      {/* Top Summary Row */}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Overall Score</div>
          <div className="mt-1 text-3xl font-bold text-indigo-500">{activeReport.overall_score}%</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Strong Areas (≥72%)</div>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {activeReport.strong_areas.length > 0 ? (
              activeReport.strong_areas.map((s) => (
                <span key={s} className="px-2.5 py-0.5 rounded-full text-xs bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                  {s}
                </span>
              ))
            ) : (
              <span className="text-xs text-slate-500">Keep practicing to reach ≥72%</span>
            )}
          </div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Focus Areas (&lt;65%)</div>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {activeReport.weak_areas.length > 0 ? (
              activeReport.weak_areas.map((s) => (
                <span key={s} className="px-2.5 py-0.5 rounded-full text-xs bg-amber-500/15 text-amber-600 dark:text-amber-400">
                  {s}
                </span>
              ))
            ) : (
              <span className="text-xs text-emerald-500">No critical weak skills detected</span>
            )}
          </div>
        </div>
      </div>

      {/* Skill Breakdown + Missing Concepts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <h2 className="text-base font-semibold mb-4">Skill-Wise Performance</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={skillChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="skill" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="score" name="Score %" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5 space-y-4">
          <div className="flex items-center gap-2 font-semibold text-base">
            <AlertCircle className="h-4 w-4 text-amber-500" />
            Missing Technical Concepts &amp; Suggested Topics
          </div>
          {activeReport.missing_concepts.length > 0 ? (
            <ul className="space-y-2 text-sm">
              {activeReport.missing_concepts.map((c) => (
                <li
                  key={c}
                  className="px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800"
                >
                  {c}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-emerald-500">
              Great conceptual coverage across all evaluated questions!
            </p>
          )}
        </div>
      </div>

      {/* Recommended Emerging Skills */}
      <div className="card-surface p-5">
        <div className="flex items-center gap-2 font-semibold text-base mb-4">
          <TrendingUp className="h-4 w-4 text-indigo-500" />
          Recommended Emerging Market Skills to Learn
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {(activeReport.recommended_emerging_skills || []).map((rec) => (
            <div
              key={rec.skill}
              className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 p-4"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm">{rec.skill}</span>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-500">
                  {rec.domain}
                </span>
              </div>
              <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-400">{rec.reason}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Personalized Learning Roadmap */}
      <div className="card-surface p-5 space-y-4">
        <div className="flex items-center gap-2 font-semibold text-base">
          <Compass className="h-4 w-4 text-emerald-500" />
          Personalized 6-Week Learning Roadmap
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {(activeReport.learning_roadmap || []).map((step) => (
            <div
              key={step.phase}
              className="rounded-xl border border-slate-200 dark:border-slate-800 p-4 space-y-2.5"
            >
              <div className="text-sm font-semibold text-indigo-500">{step.phase}</div>
              <div className="text-xs text-slate-500">
                Focus: {(step.focus_skills || []).join(", ")}
              </div>
              <ul className="space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                {(step.action_items || []).map((act, i) => (
                  <li key={i} className="flex items-start gap-1.5">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500 mt-0.5 shrink-0" />
                    <span>{act}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

