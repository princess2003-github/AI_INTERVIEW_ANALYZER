import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Award,
  BrainCircuit,
  Briefcase,
  FileBarChart,
  MessageSquareCode,
  TrendingUp,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";

const COLORS = ["#6366f1", "#10b981", "#f59e0b", "#06b6d4", "#ec4899", "#8b5cf6", "#64748b"];

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/api/analytics/dashboard")
      .then(setData)
      .catch((err) => setError(err.message || "Failed to load dashboard analytics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-8 w-56 rounded bg-slate-200 dark:bg-slate-800 animate-pulse" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-xl bg-slate-200 dark:bg-slate-800 animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card-surface p-6 text-sm text-rose-600 dark:text-rose-400">{error}</div>
    );
  }

  const kpis = data?.kpis || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Analytics Dashboard</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Real-time overview of analyzed job postings, emerging skills, LSTM trends, and your interview readiness.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/skills" className="btn-secondary">
            Explore Skills
          </Link>
          <Link to="/interview/setup" className="btn-primary">
            <MessageSquareCode className="h-4 w-4" />
            Start Interview
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>Analyzed Job Descriptions</span>
            <Briefcase className="h-4 w-4 text-indigo-500" />
          </div>
          <div className="mt-2 text-2xl font-bold">{kpis.total_job_descriptions ?? 0}</div>
          <div className="mt-1 text-xs text-slate-500">Real corpus + user uploads</div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>Extracted Skill Mentions</span>
            <BrainCircuit className="h-4 w-4 text-emerald-500" />
          </div>
          <div className="mt-2 text-2xl font-bold">{kpis.total_extracted_skills ?? 0}</div>
          <div className="mt-1 text-xs text-slate-500">
            {kpis.unique_skills ?? 0} canonical skills identified
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>Completed Interviews</span>
            <FileBarChart className="h-4 w-4 text-amber-500" />
          </div>
          <div className="mt-2 text-2xl font-bold">{kpis.completed_interviews ?? 0}</div>
          <div className="mt-1 text-xs text-slate-500">Adaptive difficulty sessions</div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>Average Interview Score</span>
            <Award className="h-4 w-4 text-cyan-500" />
          </div>
          <div className="mt-2 text-2xl font-bold">{kpis.average_interview_score ?? 0}%</div>
          <div className="mt-1 text-xs text-slate-500">Conceptual evaluation average</div>
        </div>
      </div>

      {/* Charts Row 1 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <h2 className="text-base font-semibold">Top Demanded Technical Skills</h2>
          <p className="text-xs text-slate-500 mb-4">
            Extracted from analyzed job descriptions via BERT semantic matching
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.top_demanded_skills || []} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="canonical_skill" width={110} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="mention_count" name="Job Mentions" radius={[0, 4, 4, 0]}>
                  {(data?.top_demanded_skills || []).map((_, idx) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-base font-semibold">Domain Skill Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">
            Categorized across Programming, AI/ML, Cloud, Cybersecurity, Data Science &amp; Web Dev
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.domain_breakdown || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="domain" tick={{ fontSize: 10 }} interval={0} angle={-15} textAnchor="end" height={50} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="skill_mentions" name="Skill Mentions" fill="#6366f1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="job_count" name="Job Postings" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2: Skill Gap & Emerging Trends */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <h2 className="text-base font-semibold">Candidate Skill-Gap Analysis</h2>
          <p className="text-xs text-slate-500 mb-4">
            Your evaluated interview proficiency (%) vs. market demand share (%)
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.skill_gaps || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="skill" tick={{ fontSize: 10 }} interval={0} angle={-15} textAnchor="end" height={50} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="market_demand_pct" name="Market Demand %" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="candidate_score" name="Your Score %" fill="#06b6d4" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold">Interview Score Trajectory</h2>
              <p className="text-xs text-slate-500">Performance across completed sessions</p>
            </div>
            <Link to="/predictions" className="text-xs text-indigo-500 hover:underline flex items-center gap-1">
              <TrendingUp className="h-3.5 w-3.5" />
              View LSTM Forecasts
            </Link>
          </div>
          {data?.interview_trend?.length > 0 ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.interview_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="score" name="Overall Score %" stroke="#6366f1" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-72 flex flex-col items-center justify-center text-center border border-dashed border-slate-300 dark:border-slate-700 rounded-lg p-6">
              <p className="text-sm font-medium">No completed interviews yet</p>
              <p className="text-xs text-slate-500 mt-1">
                Complete your first adaptive interview to populate your score trajectory and skill-gap chart.
              </p>
              <Link to="/interview/setup" className="btn-primary mt-4 text-xs">
                Start First Interview
              </Link>
            </div>
          )}
        </div>
      </div>

      {/* Bottom Row: Emerging Forecasts & Recent Interview History */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-base font-semibold">Emerging Technology Trends (LSTM)</h2>
            <Link to="/predictions" className="text-xs text-indigo-500 hover:underline">
              Full Forecast Explorer
            </Link>
          </div>
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {(data?.emerging_forecasts || []).map((item) => (
              <div key={item.skill_name} className="py-2.5 flex items-center justify-between text-sm">
                <div>
                  <span className="font-medium">{item.skill_name}</span>
                  <span className="ml-2 text-xs text-slate-500">
                    MAE {item.mae} • RMSE {item.rmse}
                  </span>
                </div>
                <span
                  className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                    item.forecast_change_pct >= 0
                      ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400"
                      : "bg-amber-500/15 text-amber-600 dark:text-amber-400"
                  }`}
                >
                  {item.forecast_change_pct >= 0 ? "+" : ""}
                  {item.forecast_change_pct}% projected
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-base font-semibold">Recent Interview History</h2>
            <Link to="/reports" className="text-xs text-indigo-500 hover:underline">
              All Reports
            </Link>
          </div>
          {data?.recent_interviews?.length > 0 ? (
            <div className="divide-y divide-slate-200 dark:divide-slate-800">
              {data.recent_interviews.map((s) => (
                <div key={s.id} className="py-2.5 flex items-center justify-between text-sm">
                  <div>
                    <div className="font-medium">
                      {s.domain} ({s.programming_language})
                    </div>
                    <div className="text-xs text-slate-500">
                      {s.experience_level} • {new Date(s.started_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-semibold">
                      {s.overall_score !== null ? `${s.overall_score}%` : s.status}
                    </span>
                    <Link
                      to={
                        s.status === "completed"
                          ? `/interview/${s.id}/results`
                          : `/interview/${s.id}`
                      }
                      className="text-xs text-indigo-500 hover:underline"
                    >
                      {s.status === "completed" ? "Results" : "Resume"}
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-6 text-center">
              Your interview sessions will appear here.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

