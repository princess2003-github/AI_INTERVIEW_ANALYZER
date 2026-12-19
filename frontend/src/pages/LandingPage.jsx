import { Link } from "react-router-dom";
import {
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  LineChart,
  MessageSquareCode,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext";
import { useAuth } from "../context/AuthContext";

const features = [
  {
    icon: BrainCircuit,
    title: "BERT Semantic Skill Extraction",
    desc: "Maps synonyms and contextual phrases from real job descriptions into canonical technical skill domains with Precision/Recall/F1 benchmarks.",
  },
  {
    icon: LineChart,
    title: "LSTM Demand Forecasting",
    desc: "Predicts emerging skill demand trajectories with PyTorch sequence modeling, evaluated against Moving Average and Linear baselines via MAE & RMSE.",
  },
  {
    icon: MessageSquareCode,
    title: "Adaptive Technical Interviews",
    desc: "Generates coding, conceptual, and scenario questions dynamically while adjusting difficulty in real time based on candidate mastery.",
  },
  {
    icon: ShieldCheck,
    title: "Conceptual Answer Evaluation",
    desc: "Evaluates candidate responses against expected technical concepts, surfaces missing fundamentals, and builds personalized learning roadmaps.",
  },
];

export default function LandingPage() {
  const { theme, toggleTheme } = useTheme();
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      <header className="border-b border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/80 backdrop-blur sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-lg bg-indigo-600 flex items-center justify-center text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="font-bold tracking-tight text-lg">SkillPulse AI</span>
          </div>

          <div className="flex items-center gap-3">
            <button onClick={toggleTheme} className="btn-secondary py-1.5 px-2.5" aria-label="Toggle theme">
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            {user ? (
              <Link to="/dashboard" className="btn-primary">
                Open Dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn-secondary">
                  Sign In
                </Link>
                <Link to="/register" className="btn-primary">
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-16 sm:py-24">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 dark:bg-indigo-500/10 border border-indigo-200 dark:border-indigo-500/30 px-3 py-1 text-xs font-medium text-indigo-700 dark:text-indigo-300">
            Final-Year Research &amp; Engineering Platform
          </span>
          <h1 className="mt-5 text-4xl sm:text-5xl font-bold tracking-tight leading-tight">
            Emerging Skill Intelligence &amp; Adaptive Technical Interview Generation
          </h1>
          <p className="mt-5 text-lg text-slate-600 dark:text-slate-400 leading-relaxed">
            Analyze real job market descriptions with BERT semantic embeddings, forecast skill
            demand trajectories with LSTM neural networks, and practice adaptive AI-evaluated
            technical interviews tailored to industry skill gaps.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link to={user ? "/dashboard" : "/register"} className="btn-primary px-6 py-3 text-base">
              {user ? "Go to Analytics Dashboard" : "Create Student Account"}
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/login" className="btn-secondary px-6 py-3 text-base">
              Sign In to Workspace
            </Link>
          </div>

          <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-600 dark:text-slate-400">
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              BERT vs. TF-IDF Evaluation
            </span>
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              PyTorch LSTM MAE/RMSE Metrics
            </span>
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              Dynamic Difficulty &amp; Conceptual Grading
            </span>
          </div>
        </div>

        <div className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="card-surface p-6">
                <div className="h-10 w-10 rounded-lg bg-indigo-50 dark:bg-indigo-500/15 flex items-center justify-center text-indigo-600 dark:text-indigo-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-semibold">{item.title}</h3>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                  {item.desc}
                </p>
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}

