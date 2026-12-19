import { useEffect, useState } from "react";
import { AlertTriangle, RefreshCw, TrendingUp } from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";

export default function SkillPredictionPage() {
  const [overview, setOverview] = useState(null);
  const [selectedSkill, setSelectedSkill] = useState("Python");
  const [detail, setDetail] = useState(null);
  const [retraining, setRetraining] = useState(false);
  const [error, setError] = useState("");

  const loadOverview = async () => {
    try {
      const res = await apiRequest("/api/predictions/overview");
      setOverview(res);
      if (res.skills?.length > 0 && !res.skills.some((s) => s.skill_name === selectedSkill)) {
        setSelectedSkill(res.skills[0].skill_name);
      }
    } catch (err) {
      setError(err.message || "Failed to load LSTM overview.");
    }
  };

  useEffect(() => {
    loadOverview();
  }, []);

  useEffect(() => {
    if (!selectedSkill) return;
    apiRequest(`/api/predictions/skill/${encodeURIComponent(selectedSkill)}`)
      .then(setDetail)
      .catch((err) => setError(err.message));
  }, [selectedSkill]);

  const handleRetrain = async () => {
    setRetraining(true);
    setError("");
    try {
      await apiRequest("/api/predictions/retrain?horizon=8", { method: "POST" });
      await loadOverview();
      const updated = await apiRequest(`/api/predictions/skill/${encodeURIComponent(selectedSkill)}`);
      setDetail(updated);
    } catch (err) {
      setError(err.message || "Retraining failed.");
    } finally {
      setRetraining(false);
    }
  };

  const overall = overview?.overall_metrics;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">LSTM Emerging Skill Forecasting</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            {overview?.model_architecture || "PyTorch 2-Layer LSTM"} • Chronological 80/20 evaluation vs. baseline forecasters
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={selectedSkill}
            onChange={(e) => setSelectedSkill(e.target.value)}
            className="input-field w-48"
          >
            {(overview?.skills || []).map((s) => (
              <option key={s.skill_name} value={s.skill_name}>
                {s.skill_name}
              </option>
            ))}
          </select>

          <button onClick={handleRetrain} disabled={retraining} className="btn-secondary">
            <RefreshCw className={`h-4 w-4 ${retraining ? "animate-spin" : ""}`} />
            {retraining ? "Training..." : "Retrain LSTM"}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 dark:border-rose-900 bg-rose-50 dark:bg-rose-950/40 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Provenance & Honesty Banner */}
      {detail && (
        <div
          className={`rounded-xl border px-4 py-3 text-xs flex items-center gap-2.5 ${
            detail.is_synthetic_input
              ? "border-amber-300 bg-amber-50 dark:border-amber-800 dark:bg-amber-950/30 text-amber-800 dark:text-amber-300"
              : "border-emerald-300 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950/30 text-emerald-800 dark:text-emerald-300"
          }`}
        >
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>
            <strong>Data Provenance:</strong> {detail.data_provenance} •{" "}
            {detail.is_synthetic_input
              ? "Contains synthetic/supplemental points."
              : "Trained strictly on real timestamped historical job postings (no synthetic series)."}
          </span>
        </div>
      )}

      {/* Metrics Comparison Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Selected Skill MAE (LSTM)</div>
          <div className="mt-1 text-2xl font-bold text-indigo-500">{detail?.mae ?? "—"}</div>
          <div className="mt-1 text-xs text-slate-500">
            Moving Avg MAE: {detail?.baseline_comparison?.moving_average_4w?.mae ?? "—"}
          </div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Selected Skill RMSE (LSTM)</div>
          <div className="mt-1 text-2xl font-bold text-cyan-500">{detail?.rmse ?? "—"}</div>
          <div className="mt-1 text-xs text-slate-500">
            Moving Avg RMSE: {detail?.baseline_comparison?.moving_average_4w?.rmse ?? "—"}
          </div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Global Mean MAE (All Skills)</div>
          <div className="mt-1 text-2xl font-bold">{overall?.lstm?.mean_mae ?? "—"}</div>
          <div className="mt-1 text-xs text-slate-500">
            MA Baseline: {overall?.moving_average_baseline?.mean_mae ?? "—"} | Linear:{" "}
            {overall?.linear_trend_baseline?.mean_mae ?? "—"}
          </div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Global Mean RMSE (All Skills)</div>
          <div className="mt-1 text-2xl font-bold">{overall?.lstm?.mean_rmse ?? "—"}</div>
          <div className="mt-1 text-xs text-slate-500">
            MA Baseline: {overall?.moving_average_baseline?.mean_rmse ?? "—"} | Linear:{" "}
            {overall?.linear_trend_baseline?.mean_rmse ?? "—"}
          </div>
        </div>
      </div>

      {/* Actual vs Predicted Chart */}
      <div className="card-surface p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-semibold flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-indigo-500" />
              Actual vs. LSTM Predicted Demand — {selectedSkill}
            </h2>
            <p className="text-xs text-slate-500">
              Historical actual weekly mentions, unseen validation predictions, and {overview?.forecast_horizon_weeks || 8}-week future forecast
            </p>
          </div>
        </div>
        <div className="h-96">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={detail?.series || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line
                type="monotone"
                dataKey="actual_demand"
                name="Actual Mentions"
                stroke="#10b981"
                strokeWidth={2}
                dot={{ r: 2 }}
                connectNulls={false}
              />
              <Line
                type="monotone"
                dataKey="predicted_demand"
                name="LSTM Predicted / Forecast"
                stroke="#6366f1"
                strokeWidth={2.5}
                strokeDasharray="5 3"
                dot={{ r: 3 }}
                connectNulls
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Forecast Table */}
      <div className="card-surface p-5 overflow-x-auto">
        <h2 className="text-base font-semibold mb-3">All Forecasted Skills Summary</h2>
        <table className="w-full text-sm text-left">
          <thead className="text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
            <tr>
              <th className="py-2.5 pr-4">Skill</th>
              <th className="py-2.5 pr-4">Latest Actual</th>
              <th className="py-2.5 pr-4">Forecast End</th>
              <th className="py-2.5 pr-4">Projected Delta</th>
              <th className="py-2.5 pr-4">MAE</th>
              <th className="py-2.5 pr-4">RMSE</th>
              <th className="py-2.5">Provenance</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
            {(overview?.skills || []).map((row) => (
              <tr
                key={row.skill_name}
                onClick={() => setSelectedSkill(row.skill_name)}
                className="cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50"
              >
                <td className="py-2.5 pr-4 font-medium">{row.skill_name}</td>
                <td className="py-2.5 pr-4">{row.latest_actual}</td>
                <td className="py-2.5 pr-4">{row.forecast_end}</td>
                <td className="py-2.5 pr-4">
                  <span
                    className={
                      row.forecast_change_pct >= 0
                        ? "text-emerald-600 dark:text-emerald-400 font-medium"
                        : "text-amber-600 dark:text-amber-400 font-medium"
                    }
                  >
                    {row.forecast_change_pct >= 0 ? "+" : ""}
                    {row.forecast_change_pct}%
                  </span>
                </td>
                <td className="py-2.5 pr-4">{row.mae}</td>
                <td className="py-2.5 pr-4">{row.rmse}</td>
                <td className="py-2.5 text-xs text-slate-500">
                  {row.is_synthetic_input ? "Synthetic" : "Real Historical"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

