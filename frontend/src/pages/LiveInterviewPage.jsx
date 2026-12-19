import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  Clock,
  Flag,
  Send,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { apiRequest } from "../api/client";
import InterviewMediaPreview from "../components/InterviewMediaPreview";

const DIFF_BADGES = {
  basic: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400",
  intermediate: "bg-amber-500/15 text-amber-600 dark:text-amber-400",
  advanced: "bg-rose-500/15 text-rose-600 dark:text-rose-400",
};

export default function LiveInterviewPage() {
  const { sessionId } = useParams();
  const navigate = useNavigate();

  const [session, setSession] = useState(null);
  const [answerText, setAnswerText] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [lastFeedback, setLastFeedback] = useState(null);
  const [pendingNextQ, setPendingNextQ] = useState(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest(`/api/interviews/${sessionId}`)
      .then((res) => {
        setSession(res);
        if (res.status === "completed") {
          navigate(`/interview/${sessionId}/results`);
        }
      })
      .catch((err) => setError(err.message || "Failed to load interview session."));
  }, [sessionId, navigate]);

  useEffect(() => {
    const timer = setInterval(() => setElapsedSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  if (error) {
    return <div className="card-surface p-6 text-sm text-rose-500">{error}</div>;
  }
  if (!session) {
    return <div className="card-surface p-6 text-sm text-slate-500">Loading interview session...</div>;
  }

  const currentQuestion =
    pendingNextQ ||
    session.questions.find((q) => !q.answer) ||
    session.questions[session.questions.length - 1];

  const answeredCount = session.questions.filter((q) => q.answer).length;

  const handleSubmitAnswer = async (e) => {
    e.preventDefault();
    if (!answerText.trim() || !currentQuestion) return;
    setSubmitting(true);
    setError("");
    try {
      const res = await apiRequest(`/api/interviews/${sessionId}/answer`, {
        method: "POST",
        body: JSON.stringify({
          question_id: currentQuestion.id,
          answer_text: answerText,
          time_taken_seconds: elapsedSeconds,
        }),
      });
      setLastFeedback(res);
      setAnswerText("");
      setElapsedSeconds(0);

      if (res.session_status === "completed") {
        setPendingNextQ(null);
      } else if (res.next_question) {
        setPendingNextQ(res.next_question);
      }
      // Refresh full session quietly
      const refreshed = await apiRequest(`/api/interviews/${sessionId}`);
      setSession(refreshed);
    } catch (err) {
      setError(err.message || "Failed to submit answer.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleFinishEarly = async () => {
    try {
      await apiRequest(`/api/interviews/${sessionId}/finish`, { method: "POST" });
      navigate(`/interview/${sessionId}/results`);
    } catch (err) {
      setError(err.message);
    }
  };

  const proceedToNext = () => {
    if (lastFeedback?.session_status === "completed") {
      navigate(`/interview/${sessionId}/results`);
      return;
    }
    setLastFeedback(null);
    setPendingNextQ(null);
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header Bar */}
      <div className="card-surface p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-xs text-slate-500 uppercase tracking-wider font-semibold">
            {session.domain} • {session.programming_language}
          </div>
          <div className="mt-1 flex items-center gap-3">
            <span className="text-lg font-bold">
              Question {Math.min(answeredCount + (lastFeedback ? 0 : 1), session.max_questions)} of{" "}
              {session.max_questions}
            </span>
            <span className="text-xs px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 font-medium">
              Mastery: {Math.round((session.mastery_score || 0.5) * 100)}%
            </span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 text-xs font-mono text-slate-500 bg-slate-100 dark:bg-slate-800 px-3 py-1.5 rounded-lg">
            <Clock className="h-3.5 w-3.5" />
            {Math.floor(elapsedSeconds / 60)}:{String(elapsedSeconds % 60).padStart(2, "0")}
          </div>
          <button onClick={handleFinishEarly} className="btn-secondary text-xs py-1.5">
            <Flag className="h-3.5 w-3.5" />
            Finish Early
          </button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3 items-start">
        <div className="lg:col-span-2">
          {/* Feedback Panel (shown right after grading an answer) */}
          {lastFeedback ? (
            <div className="card-surface p-6 space-y-5 border-l-4 border-l-indigo-500">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="h-5 w-5 text-indigo-500" />
                  <h2 className="text-lg font-bold">Answer Evaluation Feedback</h2>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                    Mode: {lastFeedback.evaluation.evaluation_mode}
                  </span>
                  <span className="text-base font-bold text-indigo-500">
                    {lastFeedback.evaluation.score}% ({lastFeedback.evaluation.correctness_label})
                  </span>
                </div>
              </div>

              <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
                {lastFeedback.evaluation.feedback_summary}
              </p>

              <div className="grid sm:grid-cols-2 gap-4 text-xs">
                <div className="rounded-lg bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 p-3.5">
                  <div className="font-semibold text-emerald-700 dark:text-emerald-300 mb-1.5">
                    Addressed Concepts
                  </div>
                  {lastFeedback.evaluation.matched_concepts.length > 0 ? (
                    <ul className="list-disc list-inside space-y-1">
                      {lastFeedback.evaluation.matched_concepts.map((c) => (
                        <li key={c}>{c}</li>
                      ))}
                    </ul>
                  ) : (
                    <span className="text-slate-500">None detected clearly.</span>
                  )}
                </div>

                <div className="rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 p-3.5">
                  <div className="font-semibold text-amber-700 dark:text-amber-300 mb-1.5">
                    Missing Concepts
                  </div>
                  {lastFeedback.evaluation.missing_concepts.length > 0 ? (
                    <ul className="list-disc list-inside space-y-1">
                      {lastFeedback.evaluation.missing_concepts.map((c) => (
                        <li key={c}>{c}</li>
                      ))}
                    </ul>
                  ) : (
                    <span className="text-emerald-600 dark:text-emerald-400">
                      All expected concepts covered!
                    </span>
                  )}
                </div>
              </div>

              <div className="flex justify-end">
                <button onClick={proceedToNext} className="btn-primary">
                  {lastFeedback.session_status === "completed"
                    ? "View Interview Results & Report"
                    : "Proceed to Next Adaptive Question"}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          ) : (
            /* Active Question Card */
            currentQuestion && (
              <form onSubmit={handleSubmitAnswer} className="card-surface p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`text-xs font-semibold px-2.5 py-0.5 rounded-full capitalize ${
                        DIFF_BADGES[currentQuestion.difficulty_level] || DIFF_BADGES.intermediate
                      }`}
                    >
                      {currentQuestion.difficulty_level}
                    </span>
                    <span className="text-xs font-medium px-2.5 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 capitalize">
                      {currentQuestion.question_type}
                    </span>
                    <span className="text-xs font-medium px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-indigo-600 dark:text-indigo-300">
                      Skill: {currentQuestion.skill_tag}
                    </span>
                  </div>

                  <span className="text-[11px] text-slate-500 flex items-center gap-1">
                    {currentQuestion.generation_mode === "llm" ? (
                      <>
                        <Sparkles className="h-3 w-3 text-indigo-500" /> Live LLM Generated
                      </>
                    ) : (
                      <>
                        <ShieldAlert className="h-3 w-3 text-amber-500" /> Curated Fallback Bank
                      </>
                    )}
                  </span>
                </div>

                <div className="text-base sm:text-lg font-medium leading-relaxed text-slate-900 dark:text-slate-100">
                  {currentQuestion.question_text}
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-2">
                    Your Technical Answer (explain concepts, trade-offs, or write code)
                  </label>
                  <textarea
                    rows={8}
                    required
                    value={answerText}
                    onChange={(e) => setAnswerText(e.target.value)}
                    placeholder="Write a clear, structured technical explanation..."
                    className="input-field font-sans leading-relaxed"
                  />
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-xs text-slate-500">
                    Evaluated conceptually against {currentQuestion.expected_concepts?.length || 3} core criteria.
                  </span>
                  <button type="submit" disabled={submitting} className="btn-primary">
                    <Send className="h-4 w-4" />
                    {submitting ? "Evaluating Answer..." : "Submit Answer"}
                  </button>
                </div>
              </form>
            )
          )}
        </div>

        <div className="lg:col-span-1">
          <InterviewMediaPreview autoStart compact />
        </div>
      </div>
    </div>
  );
}

