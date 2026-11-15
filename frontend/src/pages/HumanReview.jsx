
import { useState } from "react";

import {
  ClipboardCheck,
  FileText,
  Search,
  Save,
  AlertTriangle,
  CheckCircle2,
  LoaderCircle,
  RefreshCw,
} from "lucide-react";

import { api, post } from "../api";

// Available research systems
const SYSTEMS = [
  { value: "vanilla_llm", label: "Vanilla LLM" },
  { value: "dense_rag", label: "Dense RAG" },
  { value: "trustrag", label: "TrustRAG" },
];

// Shared input styling
const inputStyle = {
  width: "100%",
  padding: "12px 14px",
  border: "1px solid #d5e0e8",
  borderRadius: "9px",
  fontSize: "14px",
  background: "#ffffff",
  boxSizing: "border-box",
};

// Extract questions from supported API response shapes
function extractQuestions(response) {
  if (Array.isArray(response)) {
    return response;
  }

  if (Array.isArray(response?.questions)) {
    return response.questions;
  }

  if (Array.isArray(response?.dataset?.questions)) {
    return response.dataset.questions;
  }

  if (Array.isArray(response?.dataset)) {
    return response.dataset;
  }

  if (Array.isArray(response?.data?.questions)) {
    return response.data.questions;
  }

  return [];
}

function HumanReview() {
  // Document and evaluation run
  const [documentId, setDocumentId] = useState(
    localStorage.getItem("trustrag_document_id") || ""
  );

  const [runId, setRunId] = useState(
    localStorage.getItem("trustrag_run_id") || ""
  );

  // Loaded API data
  const [dataset, setDataset] = useState(null);
  const [reviews, setReviews] = useState(null);

  // Review form
  const [questionId, setQuestionId] = useState("");
  const [system, setSystem] = useState("trustrag");

  const [correctnessLabel, setCorrectnessLabel] =
    useState("correct");

  const [evidenceLabel, setEvidenceLabel] =
    useState("supported");

  const [reviewerId, setReviewerId] =
    useState("reviewer_1");

  const [reviewerNotes, setReviewerNotes] =
    useState("");

  const [
    groundTruthConfirmed,
    setGroundTruthConfirmed,
  ] = useState(false);

  // UI state
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // Extract questions regardless of supported response shape
  const questions = extractQuestions(dataset);

  const selectedQuestion = questions.find(
    (item) => item.question_id === questionId
  );

  // Load dataset and existing reviews
  const loadReviewData = async () => {
    const cleanDocumentId = documentId.trim();
    const cleanRunId = runId.trim();

    if (!cleanDocumentId) {
      setError("Please enter a Document ID.");
      return;
    }

    if (!cleanRunId) {
      setError("Please enter an Evaluation Run ID.");
      return;
    }

    setLoading(true);
    setError("");
    setSuccess("");
    setDataset(null);
    setReviews(null);
    setQuestionId("");

    try {
      const encodedDocumentId =
        encodeURIComponent(cleanDocumentId);

      const [datasetResponse, reviewsResponse] =
        await Promise.all([
          api(
            `/evaluation/dataset/${encodedDocumentId}`
          ),
          api(
            `/evaluation/reviews/${encodedDocumentId}`
          ),
        ]);

      setDataset(datasetResponse);
      setReviews(reviewsResponse);

      // Remember selected document and run
      localStorage.setItem(
        "trustrag_document_id",
        cleanDocumentId
      );

      localStorage.setItem(
        "trustrag_run_id",
        cleanRunId
      );

      const loadedQuestions =
        extractQuestions(datasetResponse);

      if (loadedQuestions.length > 0) {
        setQuestionId(
          loadedQuestions[0].question_id || ""
        );

        setSuccess(
          `${loadedQuestions.length} evaluation question(s) loaded successfully.`
        );
      } else {
        setError(
          "The dataset endpoint responded, but no questions were found. Check the API response and confirm the dataset contains questions."
        );
      }
    } catch (err) {
      setError(
        err.message ||
          "Unable to load evaluation data."
      );
    } finally {
      setLoading(false);
    }
  };

  // Submit human review
  const submitReview = async (event) => {
    event.preventDefault();

    const cleanDocumentId = documentId.trim();
    const cleanRunId = runId.trim();

    if (!cleanDocumentId || !cleanRunId) {
      setError(
        "Document ID and Run ID are required."
      );
      return;
    }

    if (!questionId) {
      setError(
        "Please select an evaluation question."
      );
      return;
    }

    if (!groundTruthConfirmed) {
      setError(
        "Please verify the reference answer and generated answer before submitting."
      );
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      const payload = {
        document_id: cleanDocumentId,
        run_id: cleanRunId,
        question_id: questionId,
        system: system,
        correctness_label: correctnessLabel,
        evidence_label: evidenceLabel,
        reviewer_id:
          reviewerId.trim() || "reviewer_1",
        reviewer_notes: reviewerNotes.trim(),
        ground_truth_confirmed: true,
      };

      await post("/evaluation/review", payload);

      setSuccess(
        "Human review submitted successfully."
      );

      setReviewerNotes("");
      setGroundTruthConfirmed(false);

      // Refresh submitted reviews
      const updatedReviews = await api(
        `/evaluation/reviews/${encodeURIComponent(
          cleanDocumentId
        )}`
      );

      setReviews(updatedReviews);
    } catch (err) {
      setError(
        err.message ||
          "Unable to submit human review."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="documents-page">
      {/* Page heading */}
      <div className="section-heading">
        <h2>Human Review</h2>

        <p>
          Independently evaluate generated answers
          and record correctness and evidence labels.
        </p>
      </div>

      {/* Load evaluation data */}
      <div className="document-panel">
        <div className="document-panel-header">
          <div className="module-icon">
            <ClipboardCheck size={26} />
          </div>

          <div>
            <h3>Load Evaluation Run</h3>

            <p>
              Select an existing document and evaluation
              run before reviewing answers.
            </p>
          </div>
        </div>

        <label className="document-label">
          Document ID
        </label>

        <input
          style={inputStyle}
          value={documentId}
          onChange={(event) =>
            setDocumentId(event.target.value)
          }
          placeholder="Enter Document ID"
        />

        <label
          className="document-label"
          style={{
            display: "block",
            marginTop: 16,
          }}
        >
          Evaluation Run ID
        </label>

        <input
          style={inputStyle}
          value={runId}
          onChange={(event) =>
            setRunId(event.target.value)
          }
          placeholder="Enter Export ID / Run ID"
        />

        <button
          type="button"
          className="primary-button"
          onClick={loadReviewData}
          disabled={loading}
          style={{ marginTop: 18 }}
        >
          {loading ? (
            <LoaderCircle size={18} />
          ) : (
            <Search size={18} />
          )}

          {loading
            ? "Loading..."
            : "Load Review Data"}
        </button>

        {/* Error message */}
        {error && (
          <div
            className="document-alert error"
            style={{ marginTop: 18 }}
          >
            <AlertTriangle size={19} />
            <span>{error}</span>
          </div>
        )}

        {/* Success message */}
        {success && (
          <div
            className="document-alert"
            style={{
              marginTop: 18,
              background: "#eaf8f4",
              color: "#168675",
              border: "1px solid #ccebe2",
            }}
          >
            <CheckCircle2 size={19} />
            <span>{success}</span>
          </div>
        )}
      </div>

      {/* Review form */}
      {dataset && (
        <div className="document-panel">
          <div className="document-panel-header">
            <div className="module-icon">
              <FileText size={24} />
            </div>

            <div>
              <h3>Review Generated Answer</h3>

              <p>
                Select a question and research system,
                then assess its answer against the PDF.
              </p>
            </div>
          </div>

          {questions.length === 0 ? (
            <div>
              <p className="upload-hint">
                No evaluation questions were found.
              </p>

              <p className="upload-hint">
                Check the dataset API response below.
                If the questions array is empty,
                create a ground-truth dataset first.
              </p>

              <details style={{ marginTop: 16 }}>
                <summary
                  style={{
                    cursor: "pointer",
                    fontWeight: 600,
                  }}
                >
                  Show Dataset API Response
                </summary>

                <pre
                  style={{
                    marginTop: 12,
                    padding: 16,
                    background: "#f3f7fa",
                    borderRadius: 10,
                    overflowX: "auto",
                    fontSize: 12,
                  }}
                >
                  {JSON.stringify(
                    dataset,
                    null,
                    2
                  )}
                </pre>
              </details>
            </div>
          ) : (
            <form onSubmit={submitReview}>
              <div style={{padding:12,background:"#eaf8f4",borderRadius:9,marginBottom:16,fontSize:13}}>
                Review the actual generated answer in the exported comparison JSON before submitting a label. Loading a dataset alone does not prove this run contains the same question.
              </div>
              {/* Question selection */}
              <label className="document-label">
                Evaluation Question
              </label>

              <select
                style={inputStyle}
                value={questionId}
                onChange={(event) => {
                  setQuestionId(event.target.value);
                  setGroundTruthConfirmed(false);
                }}
              >
                {questions.map((item) => (
                  <option
                    key={item.question_id}
                    value={item.question_id}
                  >
                    {item.query}
                  </option>
                ))}
              </select>

              {/* Ground truth */}
              {selectedQuestion && (
                <div
                  style={{
                    marginTop: 16,
                    padding: 16,
                    borderRadius: 10,
                    background: "#f3f7fa",
                    lineHeight: 1.7,
                  }}
                >
                  <p>
                    <strong>Question:</strong>{" "}
                    {selectedQuestion.query}
                  </p>

                  <p style={{ marginTop: 10 }}>
                    <strong>
                      Reference Answer:
                    </strong>{" "}
                    {selectedQuestion.reference_answer ||
                      "Not provided"}
                  </p>

                  <p style={{ marginTop: 10 }}>
                    <strong>
                      Supporting Pages:
                    </strong>{" "}
                    {Array.isArray(
                      selectedQuestion.supporting_pages
                    )
                      ? selectedQuestion.supporting_pages.join(
                          ", "
                        )
                      : "Not specified"}
                  </p>
                </div>
              )}

              {/* System selection */}
              <label
                className="document-label"
                style={{
                  display: "block",
                  marginTop: 18,
                }}
              >
                System to Review
              </label>

              <select
                style={inputStyle}
                value={system}
                onChange={(event) => {
                  setSystem(event.target.value);
                  setGroundTruthConfirmed(false);
                }}
              >
                {SYSTEMS.map((item) => (
                  <option
                    key={item.value}
                    value={item.value}
                  >
                    {item.label}
                  </option>
                ))}
              </select>

              <div
                style={{
                  marginTop: 14,
                  padding: 14,
                  borderRadius: 9,
                  background: "#fff8e8",
                  color: "#805d12",
                  fontSize: 13,
                }}
              >
                Before assigning labels, open the
                exported JSON file and inspect the
                generated answer for the selected
                system and question.
              </div>

              {/* Correctness */}
              <label
                className="document-label"
                style={{
                  display: "block",
                  marginTop: 18,
                }}
              >
                Correctness Label
              </label>

              <select
                style={inputStyle}
                value={correctnessLabel}
                onChange={(event) =>
                  setCorrectnessLabel(
                    event.target.value
                  )
                }
              >
                <option value="correct">
                  Correct
                </option>

                <option value="incorrect">
                  Incorrect
                </option>
              </select>

              {/* Evidence */}
              <label
                className="document-label"
                style={{
                  display: "block",
                  marginTop: 18,
                }}
              >
                Evidence Label
              </label>

              <select
                style={inputStyle}
                value={evidenceLabel}
                onChange={(event) =>
                  setEvidenceLabel(
                    event.target.value
                  )
                }
              >
                <option value="supported">
                  Supported
                </option>

                <option value="unsupported">
                  Unsupported
                </option>

                <option value="contradicted">
                  Contradicted
                </option>
              </select>

              {/* Reviewer ID */}
              <label
                className="document-label"
                style={{
                  display: "block",
                  marginTop: 18,
                }}
              >
                Reviewer ID
              </label>

              <input
                style={inputStyle}
                value={reviewerId}
                onChange={(event) =>
                  setReviewerId(event.target.value)
                }
                placeholder="Reviewer identifier"
              />

              {/* Reviewer notes */}
              <label
                className="document-label"
                style={{
                  display: "block",
                  marginTop: 18,
                }}
              >
                Reviewer Notes
              </label>

              <textarea
                style={{
                  ...inputStyle,
                  resize: "vertical",
                }}
                rows={4}
                value={reviewerNotes}
                onChange={(event) =>
                  setReviewerNotes(
                    event.target.value
                  )
                }
                placeholder="Explain why the answer is correct or incorrect..."
              />

              {/* Confirmation */}
              <label
                style={{
                  display: "flex",
                  gap: 10,
                  alignItems: "flex-start",
                  marginTop: 20,
                  fontSize: 14,
                }}
              >
                <input
                  type="checkbox"
                  checked={groundTruthConfirmed}
                  onChange={(event) =>
                    setGroundTruthConfirmed(
                      event.target.checked
                    )
                  }
                  style={{ marginTop: 3 }}
                />

                <span>
                  I have verified the reference
                  answer, supporting pages, and
                  generated answer against the
                  uploaded document.
                </span>
              </label>

              {/* Submit */}
              <button
                type="submit"
                className="primary-button"
                disabled={
                  saving ||
                  !questionId ||
                  !groundTruthConfirmed
                }
                style={{ marginTop: 20 }}
              >
                {saving ? (
                  <LoaderCircle size={18} />
                ) : (
                  <Save size={18} />
                )}

                {saving
                  ? "Submitting Review..."
                  : "Submit Human Review"}
              </button>
            </form>
          )}
        </div>
      )}

      {/* Existing reviews */}
      {reviews && (
        <div className="document-panel">
          <h3>Existing Human Reviews</h3>

          <p className="upload-hint">
            Previously submitted reviews for this
            document.
          </p>

          <button
            type="button"
            className="document-secondary-button"
            onClick={loadReviewData}
            disabled={loading}
            style={{ marginTop: 12 }}
          >
            <RefreshCw size={17} />
            Refresh Reviews
          </button>

          <pre
            style={{
              marginTop: 18,
              padding: 18,
              background: "#f3f7fa",
              borderRadius: 10,
              overflowX: "auto",
              fontSize: 12,
              lineHeight: 1.7,
            }}
          >
            {JSON.stringify(reviews, null, 2)}
          </pre>
        </div>
      )}

      {/* Research metrics guidance */}
      <div className="document-panel">
        <h3>Research Accuracy</h3>

        <p>
          After submitting human reviews, return
          to the Research module and click
          <strong> Load Metrics</strong>.
        </p>

        <p className="upload-hint">
          The accuracy chart will update once
          correctness labels are available.
        </p>
      </div>
    </div>
  );
}

export default HumanReview;
