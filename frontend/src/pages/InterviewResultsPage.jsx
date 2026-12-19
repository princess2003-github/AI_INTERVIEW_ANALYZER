import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Award, CheckCircle2, FileText } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";

const DIFF_NUM = { basic: 1, intermediate: 2, advanced: 3 };

export default function InterviewResultsPage() {
  const { sessionId } = useParams();
  const [session, setSession] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest(`/api/interviews/${sessionId}`)
      .then(setSession)
      .catch((err) => setError(err.message || "Could not load interview results."));
  }, [sessionId]);

  if (error) return <div className="card-surface p-6 text-rose-500 text-sm">{error}</div>;
  if (!session) return <div className="card-surface p-6 text-slate-500 text-sm">Loading results...</div>;

  const chartData = (session.questions || [])
    .filter((q) => q.answer?.evaluation)
    .map((q) => ({
      question: `Q${q.sequence_order} (${q.skill_tag})`,
      score: q.answer.evaluation.score,
      difficulty: DIFF_NUM[q.difficulty_level] || 2,
    }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Interview Session Results</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            {session.domain} • {session.programming_language} • {session.experience_level}
          </p>
        </div>

        <Link to={`/reports/${session.id}`} className="btn-primary">
          <FileText className="h-4 w-4" />
          Open Personalized Learning Report
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Overall Interview Score</div>
          <div className="mt-1 text-3xl font-bold text-indigo-500 flex items-center gap-2">
            <Award className="h-6 w-6" />
            {session.overall_score ?? 0}%
          </div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Final Adaptive Mastery</div>
          <div className="mt-1 text-3xl font-bold">{Math.round((session.mastery_score || 0) * 100)}%</div>
        </div>
        <div className="card-surface p-5">
          <div className="text-xs text-slate-500">Questions Answered</div>
          <div className="mt-1 text-3xl font-bold">
            {chartData.length} / {session.max_questions}
          </div>
        </div>
      </div>

      {chartData.length > 0 && (
        <div className="card-surface p-5">
          <h2 className="text-base font-semibold mb-3">Question-by-Question Score Progression</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="question" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="score" name="Score %" stroke="#6366f1" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="space-y-4">
        {(session.questions || []).map((q) => {
          const ev = q.answer?.evaluation;
          return (
            <div key={q.id} className="card-surface p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-sm">Q{q.sequence_order}: {q.skill_tag}</span>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 capitalize">
                    {q.difficulty_level} • {q.question_type}
                  </span>
                </div>
                {ev && (
                  <span className="text-sm font-bold text-indigo-500 flex items-center gap-1">
                    <CheckCircle2 className="h-4 w-4" />
                    {ev.score}% ({ev.correctness_label})
                  </span>
                )}
              </div>

              <p className="text-sm font-medium">{q.question_text}</p>

              {q.answer && (
                <div className="rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 p-3 text-xs">
                  <div className="font-semibold text-slate-500 mb-1">Your Response</div>
                  <p className="whitespace-pre-wrap">{q.answer.answer_text}</p>
                </div>
              )}

              {ev && (
                <div className="text-xs space-y-1.5 text-slate-600 dark:text-slate-400">
                  <div>
                    <strong>Feedback ({ev.evaluation_mode}):</strong> {ev.feedback_summary}
                  </div>
                  {ev.missing_concepts?.length > 0 && (
                    <div className="text-amber-600 dark:text-amber-400">
                      <strong>Missing concepts:</strong> {ev.missing_concepts.join(", ")}
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

