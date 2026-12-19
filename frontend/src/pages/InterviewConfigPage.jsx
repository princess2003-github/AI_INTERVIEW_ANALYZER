import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Play, Sliders, Sparkles } from "lucide-react";
import { apiRequest } from "../api/client";
import InterviewMediaPreview from "../components/InterviewMediaPreview";
import { useAuth } from "../context/AuthContext";

const DOMAINS = ["AI/ML", "Data Science", "Cloud", "Web Development", "Cybersecurity", "Programming"];
const LANGUAGES = ["Python", "JavaScript", "TypeScript", "Java", "SQL", "Go", "C++"];
const SUGGESTED_SKILLS = [
  "Python",
  "PyTorch",
  "BERT",
  "Large Language Models",
  "RAG",
  "LSTM",
  "SQL",
  "FastAPI",
  "React",
  "Docker",
  "Kubernetes",
  "AWS",
  "REST APIs",
  "Cryptography",
  "Penetration Testing",
  "Network Security",
];

export default function InterviewConfigPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [domain, setDomain] = useState("AI/ML");
  const [language, setLanguage] = useState(user?.preferred_languages?.[0] || "Python");
  const [selectedSkills, setSelectedSkills] = useState(
    user?.target_skills?.length ? user.target_skills.slice(0, 4) : ["Python", "PyTorch", "RAG"]
  );
  const [customSkill, setCustomSkill] = useState("");
  const [experienceLevel, setExperienceLevel] = useState(user?.experience_level || "intermediate");
  const [durationMinutes, setDurationMinutes] = useState(20);
  const [maxQuestions, setMaxQuestions] = useState(5);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");

  const toggleSkill = (skill) => {
    setSelectedSkills((prev) =>
      prev.includes(skill) ? prev.filter((s) => s !== skill) : [...prev, skill]
    );
  };

  const addCustomSkill = () => {
    const trimmed = customSkill.trim();
    if (trimmed && !selectedSkills.includes(trimmed)) {
      setSelectedSkills((prev) => [...prev, trimmed]);
    }
    setCustomSkill("");
  };

  const handleStart = async (e) => {
    e.preventDefault();
    setStarting(true);
    setError("");
    try {
      const session = await apiRequest("/api/interviews/start", {
        method: "POST",
        body: JSON.stringify({
          domain,
          programming_language: language,
          target_skills: selectedSkills,
          experience_level: experienceLevel,
          duration_minutes: Number(durationMinutes),
          max_questions: Number(maxQuestions),
        }),
      });
      navigate(`/interview/${session.id}`);
    } catch (err) {
      setError(err.message || "Could not start interview session.");
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Configure Adaptive Technical Interview</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Questions adapt dynamically in difficulty (Basic → Intermediate → Advanced) based on your conceptual mastery.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 dark:border-rose-900 bg-rose-50 dark:bg-rose-950/40 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}

      <form onSubmit={handleStart} className="card-surface p-6 space-y-6">
        <div className="flex items-center gap-2 text-sm font-semibold text-indigo-500">
          <Sliders className="h-4 w-4" />
          Interview Parameters
        </div>

        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium mb-1.5">Technical Domain</label>
            <select value={domain} onChange={(e) => setDomain(e.target.value)} className="input-field">
              {DOMAINS.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1.5">Primary Programming Language</label>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="input-field"
            >
              {LANGUAGES.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1.5">Experience / Proficiency Level</label>
            <select
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value)}
              className="input-field"
            >
              <option value="beginner">Beginner (Starts at Basic)</option>
              <option value="intermediate">Intermediate (Starts at Intermediate)</option>
              <option value="advanced">Advanced (Starts at Advanced)</option>
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1.5">Duration (mins)</label>
              <select
                value={durationMinutes}
                onChange={(e) => setDurationMinutes(e.target.value)}
                className="input-field"
              >
                <option value={10}>10 min</option>
                <option value={20}>20 min</option>
                <option value={30}>30 min</option>
                <option value={45}>45 min</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1.5">Questions</label>
              <select
                value={maxQuestions}
                onChange={(e) => setMaxQuestions(e.target.value)}
                className="input-field"
              >
                <option value={3}>3 questions</option>
                <option value={5}>5 questions</option>
                <option value={6}>6 questions</option>
                <option value={8}>8 questions</option>
              </select>
            </div>
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium mb-2">
            Target Technical Skills ({selectedSkills.length} selected)
          </label>
          <div className="flex flex-wrap gap-2">
            {SUGGESTED_SKILLS.map((skill) => {
              const active = selectedSkills.includes(skill);
              return (
                <button
                  type="button"
                  key={skill}
                  onClick={() => toggleSkill(skill)}
                  className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                    active
                      ? "bg-indigo-600 text-white border-indigo-600"
                      : "bg-slate-50 dark:bg-slate-950 border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:border-indigo-400"
                  }`}
                >
                  {skill}
                </button>
              );
            })}
          </div>

          <div className="mt-3 flex gap-2">
            <input
              type="text"
              value={customSkill}
              onChange={(e) => setCustomSkill(e.target.value)}
              placeholder="Add custom skill (e.g., LangChain, Terraform)..."
              className="input-field"
            />
            <button type="button" onClick={addCustomSkill} className="btn-secondary shrink-0">
              Add Skill
            </button>
          </div>
        </div>

        <div className="rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 p-4 text-xs text-slate-600 dark:text-slate-400 flex items-start gap-2.5">
          <Sparkles className="h-4 w-4 text-indigo-500 mt-0.5 shrink-0" />
          <div>
            Questions blend <strong>Conceptual</strong>, <strong>Coding</strong>, and{" "}
            <strong>Scenario-based</strong> prompts. Answers scoring ≥75% elevate difficulty; scores
            below 45% reinforce foundational concepts. Anti-repetition filtering prevents duplicate prompts.
          </div>
        </div>

        <InterviewMediaPreview compact />

        <button type="submit" disabled={starting} className="btn-primary w-full py-3">
          <Play className="h-4 w-4" />
          {starting ? "Generating Adaptive Question 1..." : "Launch Adaptive Interview"}
        </button>
      </form>
    </div>
  );
}

