import { useEffect, useState } from "react";
import { BrainCircuit, Search, Sparkles, Upload } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";

export default function EmergingSkillsPage() {
  const [domain, setDomain] = useState("All");
  const [domains, setDomains] = useState(["All"]);
  const [analysis, setAnalysis] = useState(null);
  const [historySkills, setHistorySkills] = useState([]);
  const [selectedHistSkill, setSelectedHistSkill] = useState("Python");
  const [historySeries, setHistorySeries] = useState([]);
  const [loading, setLoading] = useState(true);

  // Upload state
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState("");
  const [uploadErr, setUploadErr] = useState("");

  // BERT Semantic Explorer & Live Comparison state
  const [querySkill, setQuerySkill] = useState("Kubernetes");
  const [relatedSkills, setRelatedSkills] = useState([]);
  const [sampleJdText, setSampleJdText] = useState(
    "We are hiring an AI Engineer experienced in retrieval augmented generation over vector databases, container orchestration, foundation models, and FastAPI microservices."
  );
  const [previewResult, setPreviewResult] = useState(null);

  const loadAnalysis = async (targetDomain = domain) => {
    setLoading(true);
    try {
      const qs = targetDomain && targetDomain !== "All" ? `?domain=${encodeURIComponent(targetDomain)}` : "";
      const res = await apiRequest(`/api/skills/analysis${qs}`);
      setAnalysis(res);
    } catch (err) {
      setUploadErr(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    apiRequest("/api/skills/domains")
      .then((res) => setDomains(["All", ...(res.domains || [])]))
      .catch(() => {});
    apiRequest("/api/skills/available-history")
      .then((res) => {
        const list = res.skills || [];
        setHistorySkills(list);
        if (list.length > 0 && !list.includes("Python")) {
          setSelectedHistSkill(list[0]);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadAnalysis(domain);
  }, [domain]);

  useEffect(() => {
    if (!selectedHistSkill) return;
    apiRequest(`/api/skills/history/${encodeURIComponent(selectedHistSkill)}`)
      .then(setHistorySeries)
      .catch(() => setHistorySeries([]));
  }, [selectedHistSkill]);

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setUploadMsg("");
    setUploadErr("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("extraction_method", "bert_semantic");
      const res = await apiRequest("/api/jobs/upload", {
        method: "POST",
        body: formData,
      });
      setUploadMsg(
        `Ingested ${res.jobs_ingested} job description(s) and extracted ${res.skills_extracted} technical skill mentions via BERT.`
      );
      loadAnalysis(domain);
    } catch (err) {
      setUploadErr(err.message || "File upload failed.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleFindRelated = async (e) => {
    e.preventDefault();
    if (!querySkill.trim()) return;
    try {
      const res = await apiRequest(`/api/skills/related?query=${encodeURIComponent(querySkill)}&top_k=6`);
      setRelatedSkills(res);
    } catch {
      setRelatedSkills([]);
    }
  };

  const handleExtractPreview = async () => {
    try {
      const res = await apiRequest("/api/skills/extract-preview", {
        method: "POST",
        body: JSON.stringify({ text: sampleJdText }),
      });
      setPreviewResult(res);
    } catch (err) {
      setUploadErr(err.message);
    }
  };

  const bertMetrics = analysis?.evaluation_metrics?.bert_semantic;
  const baseMetrics = analysis?.evaluation_metrics?.keyword_baseline;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Emerging Skill Analysis &amp; BERT NLP</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Upload CSV/JSON job postings, inspect domain distributions, and explore BERT semantic skill normalization.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            className="input-field w-44"
          >
            {domains.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>

          <label className="btn-primary cursor-pointer">
            <Upload className="h-4 w-4" />
            {uploading ? "Processing..." : "Upload CSV / JSON"}
            <input
              type="file"
              accept=".csv,.json"
              onChange={handleFileUpload}
              className="hidden"
              disabled={uploading}
            />
          </label>
        </div>
      </div>

      {uploadMsg && (
        <div className="rounded-lg border border-emerald-200 dark:border-emerald-900 bg-emerald-50 dark:bg-emerald-950/40 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
          {uploadMsg}
        </div>
      )}
      {uploadErr && (
        <div className="rounded-lg border border-rose-200 dark:border-rose-900 bg-rose-50 dark:bg-rose-950/40 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
          {uploadErr}
        </div>
      )}

      {/* BERT Purpose + Evaluation Metrics Banner */}
      <div className="card-surface p-5 grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-indigo-600 dark:text-indigo-400">
            <BrainCircuit className="h-4 w-4" />
            BERT Model Role ({analysis?.bert_model_info?.model_name})
          </div>
          <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            {analysis?.bert_model_info?.purpose}
          </p>
        </div>

        <div className="rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 p-3.5 text-xs space-y-1">
          <div className="font-semibold text-slate-700 dark:text-slate-200">
            Benchmark Evaluation (BERT vs. Keyword Baseline)
          </div>
          {bertMetrics && baseMetrics ? (
            <>
              <div>
                BERT Micro F1: <span className="font-bold text-indigo-500">{bertMetrics.micro_f1}</span>{" "}
                (P: {bertMetrics.micro_precision}, R: {bertMetrics.micro_recall})
              </div>
              <div>
                Keyword Micro F1: <span className="font-semibold">{baseMetrics.micro_f1}</span>{" "}
                (P: {baseMetrics.micro_precision}, R: {baseMetrics.micro_recall})
              </div>
              <div className="text-slate-500">
                Avg Latency: {bertMetrics.avg_latency_ms} ms/doc • Gain:{" "}
                {analysis.evaluation_metrics.f1_gain >= 0 ? "+" : ""}
                {analysis.evaluation_metrics.f1_gain}
              </div>
            </>
          ) : (
            <div className="text-slate-500">Run evaluation script to populate metrics.</div>
          )}
        </div>
      </div>

      {/* Top Skills Chart + Historical Demand */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <h2 className="text-base font-semibold">Top Demanded Skills ({domain})</h2>
          <p className="text-xs text-slate-500 mb-4">
            {loading ? "Loading..." : `${analysis?.total_jobs || 0} jobs • ${analysis?.total_extracted_skills || 0} mentions`}
          </p>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={(analysis?.top_skills || []).slice(0, 12)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="canonical_skill" tick={{ fontSize: 10 }} interval={0} angle={-25} textAnchor="end" height={60} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="mention_count" name="Mentions" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between gap-3 mb-4">
            <div>
              <h2 className="text-base font-semibold">Historical Skill Demand</h2>
              <p className="text-xs text-slate-500">Real weekly postings (`lukebarousse/data_jobs`)</p>
            </div>
            <select
              value={selectedHistSkill}
              onChange={(e) => setSelectedHistSkill(e.target.value)}
              className="input-field w-44 py-1.5 text-xs"
            >
              {historySkills.map((sk) => (
                <option key={sk} value={sk}>
                  {sk}
                </option>
              ))}
            </select>
          </div>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={historySeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="period_date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="mention_count"
                  name="Weekly Mentions"
                  stroke="#10b981"
                  fill="#10b981"
                  fillOpacity={0.2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Live BERT Semantic Sandbox & Related Skill Explorer */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5 space-y-4">
          <div className="flex items-center gap-2 font-semibold text-base">
            <Sparkles className="h-4 w-4 text-indigo-500" />
            Live BERT vs. Keyword Extraction Playground
          </div>
          <textarea
            rows={4}
            value={sampleJdText}
            onChange={(e) => setSampleJdText(e.target.value)}
            className="input-field"
          />
          <button onClick={handleExtractPreview} className="btn-primary text-xs">
            Extract &amp; Compare Skills
          </button>

          {previewResult && (
            <div className="space-y-2 text-xs pt-2 border-t border-slate-200 dark:border-slate-800">
              <div>
                <span className="font-semibold">BERT Semantic Extracted:</span>{" "}
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {previewResult.bert_skills.map((s) => (
                    <span
                      key={s.canonical_skill}
                      className="px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-600 dark:text-indigo-300"
                    >
                      {s.canonical_skill} ({Math.round(s.confidence_score * 100)}%)
                    </span>
                  ))}
                </div>
              </div>
              {previewResult.semantic_only_discoveries?.length > 0 && (
                <div className="text-emerald-600 dark:text-emerald-400">
                  Semantic-only discoveries missed by keywords:{" "}
                  {previewResult.semantic_only_discoveries.join(", ")}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="card-surface p-5 space-y-4">
          <div className="flex items-center gap-2 font-semibold text-base">
            <Search className="h-4 w-4 text-indigo-500" />
            Semantic Skill Similarity Search (BERT Cosine)
          </div>
          <form onSubmit={handleFindRelated} className="flex gap-2">
            <input
              type="text"
              value={querySkill}
              onChange={(e) => setQuerySkill(e.target.value)}
              placeholder="e.g., container orchestration, llm, react"
              className="input-field"
            />
            <button type="submit" className="btn-primary shrink-0 text-xs">
              Find Related
            </button>
          </form>

          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {relatedSkills.map((item) => (
              <div key={item.canonical_skill} className="py-2 flex items-center justify-between text-xs">
                <div>
                  <span className="font-semibold text-sm">{item.canonical_skill}</span>
                  <span className="ml-2 text-slate-500">({item.domain_category})</span>
                </div>
                <span className="font-mono font-semibold text-indigo-500">
                  sim {(item.similarity_score * 100).toFixed(1)}%
                </span>
              </div>
            ))}
            {relatedSkills.length === 0 && (
              <p className="text-xs text-slate-500 py-4">
                Enter any technology or descriptive phrase to view nearest canonical skills in BERT embedding space.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

