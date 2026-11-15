
import { useState } from "react";
import {
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  FileText,
  Search,
  LoaderCircle,
} from "lucide-react";

import { post } from "../api";

function Verification() {
  const [documentId, setDocumentId] = useState(
    localStorage.getItem("trustrag_document_id") || ""
  );
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const verify = async (event) => {
    event.preventDefault();

    if (!documentId.trim() || !question.trim()) {
      setError("Please enter a Document ID and a question.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);


try {
  const selectedDocument = documentId.trim();

  // Step 1: Create a conversation
  const conversation = await post("/conversations", {
    document_id: selectedDocument,
  });

  const conversationId = conversation.conversation_id;

  if (!conversationId) {
    throw new Error(
      "Backend did not return a conversation ID."
    );
  }

  // Step 2: Generate and verify the answer
  const data = await post("/chat/analyze", {
    document_id: selectedDocument,
    conversation_id: conversationId,
    query: question.trim(),
    top_k: 3,
  });

  // Step 3: Display verification results
  setResult(data);

  localStorage.setItem(
    "trustrag_document_id",
    selectedDocument
  );
    } catch (err) {
      setError(err.message || "Verification failed.");
    } finally {
      setLoading(false);
    }
  };

  const verification = result?.verification || {};
  const confidence = result?.confidence || {};
  const claims = Array.isArray(verification.claims)
    ? verification.claims
    : [];

  const getStatus = (claim) =>
    String(claim.status || claim.label || "review_required")
      .toLowerCase();

  const supported = claims.filter(
    (claim) => getStatus(claim) === "supported"
  ).length;

  const unsupported = claims.filter(
    (claim) => getStatus(claim) === "unsupported"
  ).length;

  const contradicted = claims.filter(
    (claim) => getStatus(claim) === "contradicted"
  ).length;

  const getStatusIcon = (status) => {
    if (status === "supported") {
      return <CheckCircle2 size={19} color="#159b76" />;
    }

    if (status === "contradicted") {
      return <XCircle size={19} color="#d94a4a" />;
    }

    return <AlertTriangle size={19} color="#d28a20" />;
  };

  const answer =
    typeof result?.answer === "string"
      ? result.answer
      : result?.answer?.answer || "";

  return (
    <div className="documents-page">
      <div className="section-heading">
        <h2>Answer Verification</h2>
        <p>
          Generate an evidence-grounded answer and inspect
          automated claim verification results.
        </p>
      </div>

      <div className="document-panel">
        <div className="document-panel-header">
          <div className="module-icon">
            <ShieldCheck size={26} />
          </div>

          <div>
            <h3>Verify a Research Answer</h3>
            <p>
              Enter a question about your uploaded PDF.
            </p>
          </div>
        </div>

        <form onSubmit={verify}>
          <label className="document-label">
            Active Document ID
          </label>

          <div className="document-id-row">
            <input
              value={documentId}
              onChange={(event) =>
                setDocumentId(event.target.value)
              }
              placeholder="Document ID"
              disabled={loading}
            />
          </div>

          <label className="document-label">
            Research Question
          </label>

          <textarea
            value={question}
            onChange={(event) =>
              setQuestion(event.target.value)
            }
            placeholder="What is the main objective of this research?"
            disabled={loading}
            rows={4}
            style={{
              width: "100%",
              padding: 14,
              border: "1px solid #d5e0e8",
              borderRadius: 9,
              resize: "vertical",
            }}
          />

          <button
            className="primary-button"
            type="submit"
            disabled={loading}
          >
            {loading ? (
              <LoaderCircle size={18} className="spin" />
            ) : (
              <Search size={18} />
            )}
            {loading ? "Analyzing..." : "Generate & Verify"}
          </button>
        </form>

        {loading && (
          <p className="upload-hint">
            TrustRAG is retrieving evidence, generating
            an answer, and checking its claims. This may
            take a minute or longer.
          </p>
        )}

        {error && (
          <div className="document-alert error">
            <AlertTriangle size={19} />
            {error}
          </div>
        )}
      </div>

      {result && (
        <>
          <div className="document-panel">
            <h3>Generated Answer</h3>
            <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.8 }}>
              {answer || "No answer returned."}
            </p>
          </div>

          <div className="stats-grid" style={{ marginBottom: 24 }}>
            {[
              ["Supported", supported, "#159b76"],
              ["Unsupported", unsupported, "#d28a20"],
              ["Contradicted", contradicted, "#d94a4a"],
              ["Total Claims", claims.length, "#3266a3"],
            ].map(([label, value, color]) => (
              <div className="stat-card" key={label}>
                <h3>{label}</h3>
                <strong style={{ fontSize: 28, color }}>
                  {value}
                </strong>
              </div>
            ))}
          </div>

          <div className="document-panel">
            <h3>Claim-Level Verification</h3>

            {claims.length === 0 ? (
              <p>
                No claim-level verification results were
                returned.
              </p>
            ) : (
              claims.map((claim, index) => {
                const status = getStatus(claim);

                return (
                  <div
                    key={index}
                    style={{
                      padding: 16,
                      border: "1px solid #e4eaf1",
                      borderRadius: 10,
                      marginTop: 12,
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        gap: 10,
                        alignItems: "center",
                      }}
                    >
                      {getStatusIcon(status)}
                      <strong>
                        Claim {index + 1} — {status}
                      </strong>
                    </div>

                    <p style={{ lineHeight: 1.7 }}>
                      {claim.claim ||
                        claim.text ||
                        "Claim text unavailable"}
                    </p>

                    {claim.reason && (
                      <p style={{ color: "#687e86" }}>
                        Reason: {claim.reason}
                      </p>
                    )}
                  </div>
                );
              })
            )}
          </div>

          <div className="document-panel">
            <h3>Confidence Assessment</h3>

            <p>
              <strong>Assessment:</strong>{" "}
              {String(confidence.assessment || "Not available")}
            </p>

            <p>
              <strong>Heuristic score:</strong>{" "}
              {confidence.heuristic_score ?? "Not available"}
            </p>

            <p style={{ color: "#687e86", fontSize: 13 }}>
              This is a diagnostic assessment, not a
              calibrated probability of correctness.
            </p>
          </div>

          <div className="document-panel">
            <h3>
              <FileText size={19} style={{ marginRight: 8 }} />
              Evidence Sources
            </h3>

            {(result.sources || []).map((source, index) => (
              <div
                key={index}
                className="chat-source"
              >
                <strong>
                  {source.reference || `Source ${index + 1}`}
                </strong>

                {source.page_number != null && (
                  <span>Page {source.page_number}</span>
                )}

                {source.excerpt && <p>{source.excerpt}</p>}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default Verification;
