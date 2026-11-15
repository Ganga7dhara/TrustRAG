
import { useState } from "react";
import {
  FileText,
  UploadCloud,
  CheckCircle2,
  AlertCircle,
  Copy,
} from "lucide-react";

import { api } from "../api";

function Documents() {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [documentId, setDocumentId] = useState(
    localStorage.getItem("trustrag_document_id") || ""
  );

  const handleFileChange = (event) => {
    const selectedFile = event.target.files?.[0];

    setFile(null);
    setResult(null);
    setError("");

    if (!selectedFile) return;

    if (
      !selectedFile.name.toLowerCase().endsWith(".pdf")
    ) {
      setError("Please select a PDF file.");
      return;
    }

    setFile(selectedFile);
  };

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a PDF before uploading.");
      return;
    }

    setUploading(true);
    setError("");
    setResult(null);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await api("/documents/upload", {
        method: "POST",
        body: formData,
      });

      setResult(response);

      if (response.document_id) {
        setDocumentId(response.document_id);
        localStorage.setItem(
          "trustrag_document_id",
          response.document_id
        );
      }
    } catch (err) {
      setError(err.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const saveExistingDocument = () => {
    const cleanedId = documentId.trim();

    if (!cleanedId) {
      setError("Please enter a document ID.");
      return;
    }

    localStorage.setItem("trustrag_document_id", cleanedId);
    setDocumentId(cleanedId);
    setError("");
    alert("Document ID saved successfully.");
  };

  const copyDocumentId = async () => {
    try {
      await navigator.clipboard.writeText(documentId);
      alert("Document ID copied.");
    } catch {
      setError("Could not copy the document ID.");
    }
  };

  return (
    <div className="documents-page">
      <div className="section-heading">
        <h2>Document Management</h2>
        <p>
          Upload research PDFs to prepare them for hybrid retrieval.
        </p>
      </div>

      <div className="document-panel">
        <div className="document-panel-header">
          <div className="module-icon">
            <UploadCloud size={26} />
          </div>

          <div>
            <h3>Upload Research Document</h3>
            <p>Select a PDF file from your computer.</p>
          </div>
        </div>

        <div className="upload-area">
          <UploadCloud size={42} />

          <h3>Select PDF Document</h3>

          <p>Supported format: PDF</p>

          <input
            type="file"
            accept=".pdf,application/pdf"
            onChange={handleFileChange}
            disabled={uploading}
          />
        </div>

        {file && (
          <div className="selected-document">
            <FileText size={20} />
            <span>{file.name}</span>
            <span>
              {(file.size / (1024 * 1024)).toFixed(2)} MB
            </span>
          </div>
        )}

        <button
          className="primary-button"
          onClick={handleUpload}
          disabled={!file || uploading}
        >
          <UploadCloud size={18} />
          {uploading ? "Processing PDF..." : "Upload and Process PDF"}
        </button>

        {uploading && (
          <p className="upload-hint">
            Your backend is processing the document.
            Please wait until the request finishes.
          </p>
        )}

        {error && (
          <div className="document-alert error">
            <AlertCircle size={20} />
            <span>{error}</span>
          </div>
        )}

        {result && (
          <div className="document-alert success">
            <CheckCircle2 size={22} />
            <div>
              <strong>Document uploaded successfully!</strong>
              <p>
                The backend has returned a successful response.
              </p>
            </div>
          </div>
        )}
      </div>

      <div className="document-panel">
        <div className="document-panel-header">
          <div className="module-icon">
            <FileText size={25} />
          </div>

          <div>
            <h3>Active Document</h3>
            <p>
              The selected document ID will be used by
              upcoming research modules.
            </p>
          </div>
        </div>

        <label
          className="document-label"
          htmlFor="document-id"
        >
          Document ID
        </label>

        <div className="document-id-row">
          <input
            id="document-id"
            type="text"
            value={documentId}
            onChange={(event) =>
              setDocumentId(event.target.value)
            }
            placeholder="Enter an existing document ID"
          />

          <button
            className="document-secondary-button"
            onClick={copyDocumentId}
            disabled={!documentId}
            title="Copy document ID"
          >
            <Copy size={18} />
          </button>
        </div>

        <button
          className="document-secondary-button"
          onClick={saveExistingDocument}
        >
          Save Active Document
        </button>
      </div>
    </div>
  );
}

export default Documents;
