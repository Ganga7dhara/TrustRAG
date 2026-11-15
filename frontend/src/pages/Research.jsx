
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
  const [comparison, setComparison] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [dataset, setDataset] = useState(null);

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
        setDataset(existing); setDatasetMissing(false);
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

      {/* Run comparison */}
      <div className="document-panel">
        <div className="document-panel-header">
          <div className="module-icon">
            <BarChart3 size={26} />
          </div>

          <div>
            <h3>Run Research Comparison</h3>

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
                (setDocumentId(event.target.value), setDataset(null), setDatasetMissing(false), setDatasetMessage(""))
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
          <div><h3>Evaluation Dataset Manager</h3><p>Create or load verified reference questions without Swagger.</p></div>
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
