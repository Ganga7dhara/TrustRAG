
import { useState } from "react";

import {
  BarChart3,
  Play,
  FileText,
  AlertTriangle,
  CheckCircle2,
  LoaderCircle,
  Download,
  RefreshCw,
  Clock3,
  Copy,
  Plus,
  Trash2,
  Save,
  ShieldCheck,
  Search,
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import { api, post } from "../api";

const blankQuestion = () => ({ query: "", reference_answer: "", supporting_pages: "1" });
const fieldStyle = { width: "100%", padding: 12, border: "1px solid #d5e0e8", borderRadius: 9, boxSizing: "border-box", fontSize: 14 };
const getDatasetQuestions = (value) => value?.dataset?.questions || value?.questions || [];

const SYSTEMS = [
  {
    key: "vanilla_llm",
    label: "Vanilla LLM",
  },
  {
    key: "dense_rag",
    label: "Dense RAG",
  },
  {
    key: "trustrag",
    label: "TrustRAG",
  },
];

function Research() {
  // Active document
  const [documentId, setDocumentId] = useState(
    localStorage.getItem("trustrag_document_id") || ""
  );

  // Evaluation questions
  const [questionsText, setQuestionsText] = useState(
    "What is the main objective of this research?"
  );

  // Existing evaluation run
  const [runId, setRunId] = useState(
    localStorage.getItem("trustrag_run_id") || ""
  );

  // API results
  const [researchRunning, setResearchRunning] = useState(false);
  const [researchRun, setResearchRun] = useState(null);
  const [researchTopK, setResearchTopK] = useState(3);
  const [reviews, setReviews] = useState(null);
  const [reviewsLoading, setReviewsLoading] = useState(false);
  const [comparison, setComparison] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [dataset, setDataset] = useState(null);

  // Human verification of reference answers against actual document chunks.
  const [evidence, setEvidence] = useState(null);
  const [evidenceLoading, setEvidenceLoading] = useState(false);
  const [evidenceSaving, setEvidenceSaving] = useState(false);
  const [selectedQuestionId, setSelectedQuestionId] = useState("");
  const [selectedChunkIds, setSelectedChunkIds] = useState([]);
  const [reviewerId, setReviewerId] = useState("");
  const [evidenceConfirmed, setEvidenceConfirmed] = useState(false);
  const [evidenceSearch, setEvidenceSearch] = useState("");

  const resetEvidenceSelection = () => {
    setEvidence(null);
    setSelectedQuestionId("");
    setSelectedChunkIds([]);
    setEvidenceConfirmed(false);
  };

  const chooseEvidenceQuestion = (questionId, sourceDataset = dataset) => {
    const item = getDatasetQuestions(sourceDataset).find((q) => q.question_id === questionId);
    setSelectedQuestionId(questionId);
    setSelectedChunkIds(Array.isArray(item?.relevant_chunk_ids) ? [...item.relevant_chunk_ids] : []);
    setEvidenceConfirmed(false);
  };

  const loadEvidence = async () => {
    const id = documentId.trim();
    if (!id || !dataset) {
      setError("Load the evaluation dataset before inspecting evidence.");
      return;
    }
    setEvidenceLoading(true);
    setError("");
    try {
      const result = await api(`/evaluation/evidence/${encodeURIComponent(id)}`);
      if (!Array.isArray(result.chunks)) throw new Error("Evidence API did not return a chunks list.");
      setEvidence(result);
      setSuccess(`${result.chunks.length} document chunks loaded for human evidence review.`);
    } catch (err) {
      setError(err.message || "Unable to load document evidence.");
    } finally {
      setEvidenceLoading(false);
    }
  };

  const toggleChunk = (chunkId) => {
    setSelectedChunkIds((current) => current.includes(chunkId)
      ? current.filter((id) => id !== chunkId)
      : [...current, chunkId]);
    setEvidenceConfirmed(false);
  };

  const saveEvidenceVerification = async () => {
    const id = documentId.trim();
    const question = getDatasetQuestions(dataset).find((q) => q.question_id === selectedQuestionId);
    if (!id || !question) { setError("Select a saved dataset question first."); return; }
    if (!evidence || !Array.isArray(evidence.chunks)) { setError("Load and inspect the document evidence first."); return; }
    if (!reviewerId.trim()) { setError("Enter the human reviewer's ID."); return; }
    if (!selectedChunkIds.length) { setError("Select at least one genuinely supporting chunk."); return; }
    if (!evidenceConfirmed) { setError("Confirm that you checked the reference answer against the PDF and selected chunks."); return; }
    const validIds = new Set(evidence.chunks.map((chunk) => chunk.chunk_id));
    if (selectedChunkIds.some((id) => !validIds.has(id))) { setError("One or more selected chunk IDs are invalid."); return; }
    setEvidenceSaving(true);
    setError("");
    setSuccess("");
    try {
      await post("/evaluation/evidence/labels", {
        document_id: id,
        question_id: selectedQuestionId,
        relevant_chunk_ids: [...selectedChunkIds].sort((a, b) => a - b),
        reviewer_id: reviewerId.trim(),
        verified: true,
      });
      const refreshed = await api(`/evaluation/dataset/${encodeURIComponent(id)}`);
      setDataset(refreshed);
      setDatasetMissing(false);
      setDatasetMessage("Dataset refreshed after evidence verification.");
      setEvidenceConfirmed(false);
      setSuccess("Human evidence verification saved successfully. Dataset status refreshed.");
    } catch (err) {
      setError(err.message || "Unable to save evidence verification.");
    } finally {
      setEvidenceSaving(false);
    }
  };

  // Ground-truth dataset editor (not auto-verified)
  const [datasetQuestions, setDatasetQuestions] = useState([blankQuestion()]);
  const [datasetSaving, setDatasetSaving] = useState(false);
  const [datasetMessage, setDatasetMessage] = useState("");
  const [datasetMissing, setDatasetMissing] = useState(false);

  const updateDatasetQuestion = (index, key, value) => {
    setDatasetQuestions((current) => current.map((item, i) => i === index ? { ...item, [key]: value } : item));
  };

  const useDatasetForComparison = (value = dataset) => {
    const entries = getDatasetQuestions(value);
    if (!entries.length) { setError("No questions found in this dataset."); return; }
    setQuestionsText(entries.map((item) => item.query).join("\n"));
    setSuccess(`${entries.length} dataset question(s) copied into the comparison form.`);
    setError("");
  };

  const saveDataset = async () => {
    const selectedDocument = documentId.trim();
    if (!selectedDocument) { setError("Enter a Document ID before saving the dataset."); return; }
    if (dataset) { setError("This document already has a dataset. Creation is disabled to protect existing reviews."); return; }
    const entries = datasetQuestions.map((item) => ({
      query: item.query.trim(),
      reference_answer: item.reference_answer.trim(),
      supporting_pages: item.supporting_pages.split(",").map((p) => Number(p.trim())),
    }));
    if (!entries.length || entries.some((item) => !item.query || !item.reference_answer || !item.supporting_pages.length || item.supporting_pages.some((p) => !Number.isInteger(p) || p < 1))) {
      setError("Every question needs a reference answer and valid positive page numbers (for example: 1,2).");
      return;
    }
    if (new Set(entries.map((item) => item.query.toLowerCase())).size !== entries.length) {
      setError("Remove duplicate evaluation questions before saving."); return;
    }
    setDatasetSaving(true); setError(""); setSuccess("");
    try {
      // Recheck the server to avoid accidentally creating a second dataset.
      try {
        const existing = await api(`/evaluation/dataset/${encodeURIComponent(selectedDocument)}`);
        setDataset(existing); resetEvidenceSelection(); setDatasetMissing(false);
        setError("A dataset already exists for this document. Loaded it instead; no changes were saved.");
        return;
      } catch (checkError) {
        const msg = String(checkError?.message || "");
        if (!/404|not found|no evaluation dataset/i.test(msg)) throw checkError;
      }
      const result = await post("/evaluation/dataset", { document_id: selectedDocument, questions: entries });
      const saved = result?.dataset ? result : await api(`/evaluation/dataset/${encodeURIComponent(selectedDocument)}`);
      setDataset(saved); setDatasetMissing(false);
      localStorage.setItem("trustrag_document_id", selectedDocument);
      setSuccess("Evaluation dataset saved. Reference answers still require human verification.");
      setDatasetMessage("Saved successfully. You can now run the comparison using these questions.");
    } catch (err) { setError(err.message || "Unable to save dataset."); }
    finally { setDatasetSaving(false); }
  };

  // Loading states
  const [loading, setLoading] = useState(false);
  const [metricsLoading, setMetricsLoading] = useState(false);
  const [datasetLoading, setDatasetLoading] = useState(false);

  // Messages
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // Prepare questions
  const questions = questionsText
    .split("\n")
    .map((question) => question.trim())
    .filter(Boolean);

  // Extract export details from nested response
  const exportDetails = comparison?.export || {};

  // Load human-reviewed research metrics
  const loadMetrics = async (
    selectedDocument = documentId.trim(),
    selectedRun = runId.trim()
  ) => {
    if (!selectedDocument) {
      setError("Please enter a Document ID.");
      return;
    }

    setMetricsLoading(true);
    setError("");

    try {
      const query = selectedRun
        ? `?run_id=${encodeURIComponent(selectedRun)}`
        : "";

      const data = await api(
        `/evaluation/metrics/${encodeURIComponent(
          selectedDocument
        )}${query}`
      );

      setMetrics(data);
    } catch (err) {
      setError(
        err.message || "Unable to load evaluation metrics."
      );
    } finally {
      setMetricsLoading(false);
    }
  };

  // Run a verified dataset experiment using the persistent research API.
  const runVerifiedExperiment = async () => {
    const selectedDocument = documentId.trim();
    if (!selectedDocument) {
      setError("Enter a Document ID before starting the verified experiment.");
      return;
    }
    setResearchRunning(true);
    setError("");
    setSuccess("");
    setResearchRun(null);
    setMetrics(null);
    setReviews(null);
    try {
      const data = await post("/evaluation/research/run", {
        document_id: selectedDocument,
        top_k: Number(researchTopK),
      });
      if (data.status !== "success" || !data.run_id) {
        throw new Error("Experiment did not return a successful run ID.");
      }
      setResearchRun(data);
      setRunId(data.run_id);
      localStorage.setItem("trustrag_document_id", selectedDocument);
      localStorage.setItem("trustrag_run_id", data.run_id);
      localStorage.setItem("trustrag_last_research_run", JSON.stringify(data));
      setSuccess(`Verified experiment saved. Run ID: ${data.run_id}. Independent review is required.`);
    } catch (err) {
      setError(err.message || "Verified experiment failed.");
    } finally {
      setResearchRunning(false);
    }
  };

  const restoreResearchRun = () => {
    setError("");
    try {
      const raw = localStorage.getItem("trustrag_last_research_run");
      if (!raw) throw new Error("No verified experiment is saved in this browser.");
      const saved = JSON.parse(raw);
      if (saved.document_id !== documentId.trim()) {
        throw new Error("The saved research run belongs to a different document.");
      }
      setResearchRun(saved);
      setRunId(saved.run_id);
      setSuccess("Previous research run metadata restored.");
    } catch (err) {
      setError(err.message || "Unable to restore research run.");
    }
  };

  const loadReviews = async () => {
    const selectedDocument = documentId.trim();
    const selectedRun = runId.trim();
    if (!selectedDocument || !selectedRun) {
      setError("Enter both Document ID and Run ID to load human reviews.");
      return;
    }
    setReviewsLoading(true);
    setError("");
    try {
      const data = await api(
        `/evaluation/reviews/${encodeURIComponent(selectedDocument)}?run_id=${encodeURIComponent(selectedRun)}`
      );
      setReviews(data);
      setSuccess("Human reviews loaded for the selected run.");
    } catch (err) {
      setError(err.message || "Unable to load human reviews.");
    } finally {
      setReviewsLoading(false);
    }
  };

  // Run three-system comparison
  const runComparison = async (event) => {
    event.preventDefault();

    const selectedDocument = documentId.trim();

    if (!selectedDocument) {
      setError("Please enter a Document ID.");
      return;
    }

    if (questions.length === 0) {
      setError("Please enter at least one question.");
      return;
    }

    setLoading(true);
    setError("");
    setSuccess("");
    setComparison(null);
    setMetrics(null);

    try {
      const data = await post(
        "/evaluation/compare/export",
        {
          document_id: selectedDocument,
          questions,
          top_k: 3,
        }
      );

      if (data.status !== "success") {
        throw new Error(
          "The comparison did not complete successfully."
        );
      }

      const details = data.export || {};

      if (
        details.status !== "success" ||
        !details.export_id
      ) {
        throw new Error(
          "Comparison completed, but export details are missing."
        );
      }

      // Save complete comparison response
      setComparison(data);

      // FIX: Export ID is inside data.export
      const newRunId = details.export_id;

      setRunId(newRunId);

      // Persist document and run IDs
      localStorage.setItem(
        "trustrag_document_id",
        selectedDocument
      );

      localStorage.setItem(
        "trustrag_run_id",
        newRunId
      );

      // Persist export details for page refresh
      localStorage.setItem(
        "trustrag_last_comparison",
        JSON.stringify(data)
      );

      setSuccess(
        "Comparison completed and results exported successfully."
      );

      // Load metrics for this evaluation run
      await loadMetrics(selectedDocument, newRunId);
    } catch (err) {
      setError(
        err.message || "Research comparison failed."
      );
    } finally {
      setLoading(false);
    }
  };

  // Load previously saved comparison
  const loadPreviousComparison = () => {
    setError("");
    setSuccess("");

    try {
      const saved = localStorage.getItem(
        "trustrag_last_comparison"
      );

      if (!saved) {
        setError(
          "No previous comparison is saved in this browser."
        );
        return;
      }

      const data = JSON.parse(saved);

      if (
        data.document_id &&
        documentId.trim() &&
        data.document_id !== documentId.trim()
      ) {
        setError(
          "The saved comparison belongs to a different document."
        );
        return;
      }

      setComparison(data);

      const previousRunId =
        data.export?.export_id || "";

      if (previousRunId) {
        setRunId(previousRunId);

        localStorage.setItem(
          "trustrag_run_id",
          previousRunId
        );
      }

      setSuccess(
        "Previous comparison details restored."
      );
    } catch {
      setError(
        "Unable to restore the previous comparison."
      );
    }
  };

  // Load ground-truth dataset
  const loadDataset = async () => {
    if (!documentId.trim()) {
      setError("Please enter a Document ID.");
      return;
    }

    setDatasetLoading(true);
    setError("");

    try {
      const data = await api(
        `/evaluation/dataset/${encodeURIComponent(
          documentId.trim()
        )}`
      );

      setDataset(data);
      setDatasetMissing(false);
      setDatasetMessage("Dataset loaded from the backend.");
    } catch (err) {
      const message = String(err.message || "");
      if (/404|not found|no evaluation dataset/i.test(message)) {
        setDataset(null); setDatasetMissing(true);
        setDatasetMessage("No dataset exists for this document. Create one below.");
      } else { setError(message || "Unable to load the evaluation dataset."); }
    } finally {
      setDatasetLoading(false);
    }
  };

  // Copy text to clipboard
  const copyText = async (value) => {
    try {
      await navigator.clipboard.writeText(value);
      setSuccess("Copied to clipboard.");
    } catch {
      setError("Unable to copy automatically.");
    }
  };

  // Research metrics
  const metricSystems = metrics?.systems || {};

  const getMetric = (key) =>
    metricSystems[key] || {};

  // Accuracy chart
  const accuracyData = SYSTEMS.map((system) => {
    const item = getMetric(system.key);

    return {
      name: system.label,
      accuracy:
        typeof item.accuracy_percent === "number"
          ? item.accuracy_percent
          : null,
      reviewed: item.total_reviewed || 0,
    };
  });

  const hasReviewedAccuracy = accuracyData.some(
    (item) => item.accuracy !== null
  );

  // Latency chart from comparison response
  const latencyData = SYSTEMS.map((system) => {
    const summary =
      comparison?.summary?.[system.key] || {};

    return {
      name: system.label,
      seconds:
        typeof summary.average_latency_ms === "number"
          ? Number(
              (
                summary.average_latency_ms / 1000
              ).toFixed(2)
            )
          : null,
    };
  });

  const hasLatency = latencyData.some(
    (item) => item.seconds !== null
  );

  return (
    <div className="documents-page">
      {/* Page heading */}
      <div className="section-heading">
        <h2>Research Evaluation</h2>

        <p>
          Compare Vanilla LLM, Dense RAG, and TrustRAG
          using your uploaded research documents.
        </p>
      </div>

      {/* Verified research experiment */}
      <div className="document-panel">
        <div className="document-panel-header">
          <div className="module-icon"><ShieldCheck size={25} /></div>
          <div>
            <h3>Run Verified Research Experiment</h3>
            <p>Use verified dataset questions automatically and save all three system outputs.</p>
          </div>
        </div>
        <label className="document-label">Active Document ID</label>
        <input
          style={fieldStyle}
          value={documentId}
          onChange={(event) => {
            setDocumentId(event.target.value);
            setDataset(null);
            resetEvidenceSelection();
            setResearchRun(null);
            setMetrics(null);
            setReviews(null);
          }}
          placeholder="Document UUID"
          disabled={researchRunning}
        />
        <label className="document-label" style={{ display: "block", marginTop: 14 }}>Retrieval top_k (1–5)</label>
        <select
          style={fieldStyle}
          value={researchTopK}
          onChange={(event) => setResearchTopK(Number(event.target.value))}
          disabled={researchRunning}
        >
          {[1, 2, 3, 4, 5].map((value) => <option key={value} value={value}>{value}</option>)}
        </select>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginTop: 16 }}>
          <button type="button" className="primary-button" onClick={runVerifiedExperiment} disabled={researchRunning || loading}>
            {researchRunning ? <LoaderCircle size={18} className="spin" /> : <Play size={18} />}
            {researchRunning ? "Running verified experiment..." : "Run Verified Experiment"}
          </button>
          <button type="button" className="document-secondary-button" onClick={restoreResearchRun} disabled={researchRunning}>
            <RefreshCw size={17} /> Restore Last Research Run
          </button>
        </div>
        {researchRunning && <p className="upload-hint" style={{ marginTop: 12 }}>Ollama may take several minutes. Keep this page open.</p>}
        {researchRun && (
          <div style={{ marginTop: 18, padding: 16, background: "#f3f7fa", borderRadius: 10 }}>
            <p><strong>Run ID:</strong> {researchRun.run_id}</p>
            <p><strong>Questions evaluated:</strong> {researchRun.questions_evaluated}</p>
            <p><strong>Systems:</strong> {(researchRun.systems || []).join(", ")}</p>
            <p><strong>Execution time:</strong> {typeof researchRun.processing_time_ms === "number" ? `${(researchRun.processing_time_ms / 1000).toFixed(2)} seconds` : "Not available"}</p>
            <p style={{ overflowWrap: "anywhere" }}><strong>Saved JSON:</strong> {researchRun.json_path || "Not available"}</p>
            <p className="upload-hint">The JSON file is stored on the backend machine. Human review is required before reporting accuracy.</p>
            <button type="button" className="document-secondary-button" onClick={() => copyText(researchRun.run_id)}>
              <Copy size={16} /> Copy Run ID
            </button>
          </div>
        )}
      </div>

      {/* Run comparison */}
      <div className="document-panel">
        <div className="document-panel-header">
          <div className="module-icon">
            <BarChart3 size={26} />
          </div>

          <div>
            <h3>Manual Question Comparison</h3>

            <p>
              Each question will be evaluated by all
              three systems.
            </p>
          </div>
        </div>

        <form onSubmit={runComparison}>
          <label className="document-label">
            Active Document ID
          </label>

          <div className="document-id-row">
            <input
              value={documentId}
              onChange={(event) =>
                (setDocumentId(event.target.value), setDataset(null), resetEvidenceSelection(), setDatasetMissing(false), setDatasetMessage(""))
              }
              placeholder="Enter Document ID"
              disabled={loading}
            />
          </div>

          <label className="document-label">
            Evaluation Questions
          </label>

          <textarea
            value={questionsText}
            onChange={(event) =>
              setQuestionsText(event.target.value)
            }
            rows={5}
            placeholder="Enter one question per line"
            disabled={loading}
            style={{
              width: "100%",
              padding: 14,
              border: "1px solid #d5e0e8",
              borderRadius: 9,
              resize: "vertical",
              lineHeight: 1.7,
            }}
          />

          <p className="upload-hint">
            Enter one question per line. You currently
            have {questions.length} question(s).
          </p>

          <button
            className="primary-button"
            type="submit"
            disabled={loading}
          >
            {loading ? (
              <LoaderCircle
                size={18}
                className="spin"
              />
            ) : (
              <Play size={18} />
            )}

            {loading
              ? "Running Comparison..."
              : "Run Comparison"}
          </button>
        </form>

        {loading && (
          <p className="upload-hint">
            Ollama is generating answers for all three
            systems. This can take several minutes.
            Please keep the page open.
          </p>
        )}

        {error && (
          <div className="document-alert error">
            <AlertTriangle size={19} />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div
            className="document-alert"
            style={{
              background: "#eaf8f4",
              color: "#168675",
              border: "1px solid #ccebe2",
              marginTop: 16,
            }}
          >
            <CheckCircle2 size={19} />
            <span>{success}</span>
          </div>
        )}
      </div>

      {/* Evaluation run */}
      <div className="document-panel">
        <h3>Evaluation Run</h3>

        <label className="document-label">
          Run ID
        </label>

        <div className="document-id-row">
          <input
            value={runId}
            onChange={(event) => {
              setRunId(event.target.value);
              setReviews(null);
              setMetrics(null);

              localStorage.setItem(
                "trustrag_run_id",
                event.target.value
              );
            }}
            placeholder="Enter an existing Run ID"
          />

          <button
            type="button"
            className="document-secondary-button"
            onClick={() => loadMetrics()}
            disabled={metricsLoading}
          >
            {metricsLoading ? (
              <LoaderCircle
                size={17}
                className="spin"
              />
            ) : (
              <RefreshCw size={17} />
            )}

            Load Metrics
          </button>
        </div>

        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginTop: 14 }}>
          <button type="button" className="document-secondary-button" onClick={loadReviews} disabled={reviewsLoading}>
            {reviewsLoading ? <LoaderCircle size={17} className="spin" /> : <ShieldCheck size={17} />}
            {reviewsLoading ? "Loading Reviews..." : "Load Human Reviews"}
          </button>
        </div>
        {reviews && (
          <div style={{ marginTop: 16 }}>
            <h4>Human Reviews — Run {runId}</h4>
            <p className="upload-hint">{reviews.total_reviews ?? (reviews.reviews || []).length} saved review(s)</p>
            {(reviews.reviews || []).length === 0 ? (
              <p className="upload-hint">No reviews for this run yet. Submit reviews through the Human Review page.</p>
            ) : (reviews.reviews || []).map((review, index) => (
              <div key={review.review_id || index} style={{ padding: 12, border: "1px solid #dce7ec", borderRadius: 9, marginTop: 10 }}>
                <strong>{SYSTEMS.find((item) => item.key === review.system)?.label || review.system}</strong>
                <p>Correctness: {review.correctness_label || "Not assessed"}</p>
                <p>Evidence: {review.evidence_label || "Not assessed"}</p>
                <p style={{ overflowWrap: "anywhere" }}>Question: {review.query || review.question_id || "N/A"}</p>
              </div>
            ))}
          </div>
        )}

        <button
          type="button"
          className="document-secondary-button"
          onClick={loadPreviousComparison}
          style={{ marginTop: 14 }}
        >
          <RefreshCw size={17} />
          Restore Previous Comparison
        </button>

        {comparison && (
          <div style={{ marginTop: 22 }}>
            <p>
              <strong>Export ID:</strong>{" "}
              {exportDetails.export_id ||
                "Not available"}
            </p>

            {exportDetails.export_id && (
              <button
                type="button"
                className="document-secondary-button"
                onClick={() =>
                  copyText(exportDetails.export_id)
                }
                style={{ marginBottom: 14 }}
              >
                <Copy size={16} />
                Copy Export ID
              </button>
            )}

            <p
              style={{
                overflowWrap: "anywhere",
                marginBottom: 12,
              }}
            >
              <strong>JSON Results:</strong>{" "}
              {exportDetails.json_path ||
                "Not available"}
            </p>

            <p
              style={{
                overflowWrap: "anywhere",
                marginBottom: 12,
              }}
            >
              <strong>CSV Results:</strong>{" "}
              {exportDetails.csv_path ||
                "Not available"}
            </p>

            <p className="upload-hint">
              These files are saved on your backend
              computer.
            </p>

            <p className="upload-hint">
              Questions evaluated:{" "}
              {comparison.questions_evaluated ?? "N/A"}
            </p>
          </div>
        )}
      </div>

      {/* Research metrics */}
      {metrics && (
        <>
          <div
            className="stats-grid"
            style={{ marginBottom: 24 }}
          >
            {SYSTEMS.map((system) => {
              const item = getMetric(system.key);

              return (
                <div
                  className="stat-card"
                  key={system.key}
                >
                  <h3>{system.label}</h3>

                  <strong
                    style={{
                      display: "block",
                      fontSize: 26,
                      color: "#159b8a",
                      marginTop: 10,
                    }}
                  >
                    {typeof item.accuracy_percent ===
                    "number"
                      ? `${item.accuracy_percent.toFixed(
                          1
                        )}%`
                      : "N/A"}
                  </strong>

                  <p>
                    Reviewed answers:{" "}
                    {item.total_reviewed ?? 0}
                  </p>
                </div>
              );
            })}
          </div>

          {/* Accuracy chart */}
          <div className="document-panel">
            <h3>
              Human-Reviewed Accuracy Comparison
            </h3>

            <p className="upload-hint">
              Accuracy is calculated only after
              independent human review.
            </p>

            {hasReviewedAccuracy ? (
              <div
                style={{
                  width: "100%",
                  height: 320,
                }}
              >
                <ResponsiveContainer
                  width="100%"
                  height="100%"
                >
                  <BarChart data={accuracyData}>
                    <CartesianGrid
                      strokeDasharray="3 3"
                    />

                    <XAxis dataKey="name" />

                    <YAxis
                      domain={[0, 100]}
                      unit="%"
                    />

                    <Tooltip />

                    <Bar
                      dataKey="accuracy"
                      fill="#159b8a"
                      radius={[6, 6, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="upload-hint">
                No reviewed accuracy data is available
                yet. Complete human reviews to populate
                this chart.
              </p>
            )}
          </div>

          {/* Review coverage */}
          <div className="document-panel">
            <h3>Review Coverage</h3>

            {SYSTEMS.map((system) => {
              const item = getMetric(system.key);

              return (
                <p key={system.key}>
                  <strong>
                    {system.label}:
                  </strong>{" "}
                  {item.total_reviewed ?? 0} reviewed
                  answers
                </p>
              );
            })}
          </div>
        </>
      )}

      {/* Latency comparison */}
      {comparison && hasLatency && (
        <div className="document-panel">
          <h3>
            <Clock3
              size={19}
              style={{ marginRight: 8 }}
            />
            Average Response Time
          </h3>

          <p className="upload-hint">
            Average latency per answer, measured in
            seconds. Lower values indicate faster
            responses.
          </p>

          <div
            style={{
              width: "100%",
              height: 320,
            }}
          >
            <ResponsiveContainer
              width="100%"
              height="100%"
            >
              <BarChart data={latencyData}>
                <CartesianGrid
                  strokeDasharray="3 3"
                />

                <XAxis dataKey="name" />

                <YAxis unit="s" />

                <Tooltip />

                <Bar
                  dataKey="seconds"
                  fill="#159b8a"
                  radius={[6, 6, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Ground-truth dataset manager */}
      <div className="document-panel">
        <div className="document-panel-header">
          <div className="module-icon"><FileText size={24} /></div>
          <div><h3>Evaluation Dataset Manager</h3><p>Create or load reference questions without Swagger; verification is separate.</p></div>
        </div>
        <p className="upload-hint">Uses the Active Document ID entered above. First load the dataset to check whether it already exists.</p>
        <button type="button" className="document-secondary-button" onClick={loadDataset} disabled={datasetLoading || datasetSaving}>
          {datasetLoading ? <LoaderCircle size={17} className="spin" /> : <RefreshCw size={17} />} Check / Load Dataset
        </button>
        {datasetMessage && <p className="upload-hint" style={{marginTop:12}}>{datasetMessage}</p>}
        {dataset && (
          <div style={{marginTop:18}}>
            <p><strong>Existing dataset:</strong> {getDatasetQuestions(dataset).length} question(s)</p>
            {getDatasetQuestions(dataset).map((item, index) => (
              <div key={item.question_id || index} style={{background:"#f3f7fa",padding:14,borderRadius:9,marginTop:10}}>
                <strong>{index + 1}. {item.query}</strong>
                <p style={{marginTop:8}}><strong>Reference answer:</strong> {item.reference_answer}</p>
                <p style={{marginTop:8}}><strong>Supporting pages:</strong> {(item.supporting_pages || []).join(", ")}</p>
                <p style={{marginTop:8,fontSize:12}}>Verified: {item.verified ? "Yes" : "Pending human verification"}</p>
              </div>
            ))}
            <button type="button" className="primary-button" style={{marginTop:16}} onClick={() => useDatasetForComparison()}>
              <Copy size={17} /> Use Dataset Questions for Comparison
            </button>
            <p className="upload-hint">Existing datasets are read-only because the backend does not currently support safe dataset editing.</p>
            <div style={{ marginTop: 22, padding: 18, border: "1px solid #dce7ec", borderRadius: 12 }}>
              <h3 style={{ marginTop: 0 }}>Human Evidence Verification</h3>
              <p className="upload-hint">Review the reference answer against the original PDF and select every document chunk that genuinely supports it. This labels ground truth; it is not automated answer verification.</p>
              <label className="document-label" style={{ display: "block", marginTop: 12 }}>Dataset question</label>
              <select
                style={fieldStyle}
                value={selectedQuestionId}
                onChange={(event) => chooseEvidenceQuestion(event.target.value)}
                disabled={evidenceSaving}
              >
                <option value="">Select a question</option>
                {getDatasetQuestions(dataset).map((q) => (
                  <option key={q.question_id} value={q.question_id}>{q.query}</option>
                ))}
              </select>
              {getDatasetQuestions(dataset).filter((q) => q.question_id === selectedQuestionId).map((q) => (
                <div key={q.question_id} style={{ background: "#f3f7fa", borderRadius: 9, padding: 14, marginTop: 12 }}>
                  <p><strong>Reference answer:</strong> {q.reference_answer}</p>
                  <p><strong>Supporting PDF pages:</strong> {(q.supporting_pages || []).join(", ") || "Not specified"}</p>
                  <p><strong>Current status:</strong> {q.verified ? "Verified" : "Pending"}</p>
                  <p><strong>Existing relevant chunk IDs:</strong> {(q.relevant_chunk_ids || []).join(", ") || "None"}</p>
                </div>
              ))}
              <button type="button" className="document-secondary-button" onClick={loadEvidence}
                disabled={!selectedQuestionId || evidenceLoading || evidenceSaving} style={{ marginTop: 14 }}>
                {evidenceLoading ? <LoaderCircle size={17} className="spin" /> : <Search size={17} />}
                {evidenceLoading ? "Loading evidence..." : "Load Document Evidence Chunks"}
              </button>
              {evidence && selectedQuestionId && (
                <>
                  <p className="upload-hint" style={{ marginTop: 12 }}>
                    {evidence.chunks.length} chunks available. Select chunks by their actual content, not page number alone.
                  </p>
                  <input style={fieldStyle} value={evidenceSearch}
                    onChange={(event) => setEvidenceSearch(event.target.value)}
                    placeholder="Filter chunks by text, page, or chunk ID" />
                  <div style={{ maxHeight: 380, overflowY: "auto", marginTop: 12, border: "1px solid #dce7ec", borderRadius: 9 }}>
                    {evidence.chunks.filter((chunk) => {
                      const query = evidenceSearch.trim().toLowerCase();
                      return !query || `${chunk.chunk_id} ${chunk.page_number ?? chunk.page ?? ""} ${chunk.text ?? chunk.content ?? ""}`.toLowerCase().includes(query);
                    }).map((chunk) => (
                      <label key={chunk.chunk_id} style={{ display: "block", padding: 12, borderBottom: "1px solid #e4edf2", cursor: "pointer" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                          <input type="checkbox" checked={selectedChunkIds.includes(chunk.chunk_id)}
                            onChange={() => toggleChunk(chunk.chunk_id)} disabled={evidenceSaving} />
                          <strong>Chunk {chunk.chunk_id}</strong>
                          <span style={{ color: "#586c79", fontSize: 12 }}>Page {chunk.page_number ?? chunk.page ?? "N/A"}</span>
                        </div>
                        <p style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", margin: "8px 0 0 26px", fontSize: 13 }}>
                          {chunk.text ?? chunk.content ?? "No chunk text available"}
                        </p>
                      </label>
                    ))}
                  </div>
                  <p className="upload-hint">Selected chunk IDs: {selectedChunkIds.length ? [...selectedChunkIds].sort((a, b) => a - b).join(", ") : "None"}</p>
                  <label className="document-label" style={{ display: "block", marginTop: 12 }}>Human reviewer ID</label>
                  <input style={fieldStyle} value={reviewerId} onChange={(event) => setReviewerId(event.target.value)}
                    placeholder="researcher_01" disabled={evidenceSaving} />
                  <label style={{ display: "flex", gap: 10, alignItems: "flex-start", marginTop: 14, fontSize: 13 }}>
                    <input type="checkbox" checked={evidenceConfirmed} onChange={(event) => setEvidenceConfirmed(event.target.checked)}
                      disabled={evidenceSaving} />
                    I independently checked the reference answer against the original PDF and confirmed that the selected chunks support it.
                  </label>
                  <button type="button" className="primary-button" onClick={saveEvidenceVerification}
                    disabled={evidenceSaving || !selectedChunkIds.length || !reviewerId.trim() || !evidenceConfirmed}
                    style={{ marginTop: 16 }}>
                    {evidenceSaving ? <LoaderCircle size={17} className="spin" /> : <ShieldCheck size={17} />}
                    {evidenceSaving ? "Saving verification..." : "Save Human Verification"}
                  </button>
                </>
              )}
            </div>

          </div>
        )}
        {!dataset && (
          <div style={{marginTop:20}}>
            <h3>Create Evaluation Dataset</h3>
            <p className="upload-hint">Check the PDF and enter an accurate reference answer and real supporting page number for each question. Creating the dataset does not mark it as verified.</p>
            {datasetQuestions.map((item, index) => (
              <div key={index} style={{padding:16,border:"1px solid #dce7ec",borderRadius:12,marginTop:14}}>
                <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",gap:10}}>
                  <strong>Question {index + 1}</strong>
                  <button type="button" className="document-secondary-button" disabled={datasetQuestions.length === 1 || datasetSaving} onClick={() => setDatasetQuestions((items) => items.filter((_, i) => i !== index))}><Trash2 size={16} /> Remove</button>
                </div>
                <label className="document-label" style={{display:"block",marginTop:12}}>Evaluation question</label>
                <input style={fieldStyle} value={item.query} onChange={(e) => updateDatasetQuestion(index,"query",e.target.value)} placeholder="What is a computer network?" />
                <label className="document-label" style={{display:"block",marginTop:12}}>Verified reference answer</label>
                <textarea style={{...fieldStyle,resize:"vertical"}} rows={3} value={item.reference_answer} onChange={(e) => updateDatasetQuestion(index,"reference_answer",e.target.value)} placeholder="Answer based on the uploaded PDF" />
                <label className="document-label" style={{display:"block",marginTop:12}}>Supporting PDF pages (comma separated)</label>
                <input style={fieldStyle} value={item.supporting_pages} onChange={(e) => updateDatasetQuestion(index,"supporting_pages",e.target.value)} placeholder="1,2" />
              </div>
            ))}
            <div style={{display:"flex",gap:12,flexWrap:"wrap",marginTop:16}}>
              <button type="button" className="document-secondary-button" onClick={() => setDatasetQuestions((items) => [...items,blankQuestion()])} disabled={datasetSaving}><Plus size={17}/> Add Question</button>
              <button type="button" className="primary-button" onClick={saveDataset} disabled={datasetSaving || datasetLoading}>
                {datasetSaving ? <LoaderCircle size={17} className="spin"/> : <Save size={17}/>} {datasetSaving ? "Saving..." : "Save Evaluation Dataset"}
              </button>
            </div>
            {datasetMissing && <p className="upload-hint" style={{marginTop:12}}>No existing dataset was found. You can create one using this form.</p>}
          </div>
        )}
      </div>

      {/* Export information */}
      <div className="document-panel">
        <h3>
          <Download
            size={19}
            style={{ marginRight: 8 }}
          />
          Research Results
        </h3>

        <p>
          Comparison results are exported as JSON and
          CSV files by the FastAPI backend.
        </p>

        <p className="upload-hint">
          Results can be used for statistical analysis
          after independent human review.
        </p>
      </div>
    </div>
  );
}

export default Research;
