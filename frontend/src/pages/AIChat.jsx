
import { useState } from "react";
import {
  BrainCircuit,
  Send,
  User,
  Bot,
  FileText,
  Plus,
  AlertCircle,
  ShieldCheck,
  BookOpen,
  LoaderCircle,
} from "lucide-react";

import { api, post } from "../api";

function AIChat() {
  const [documentId, setDocumentId] = useState(
    localStorage.getItem("trustrag_document_id") || ""
  );

  const [conversationId, setConversationId] = useState("");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const startNewChat = () => {
    setConversationId("");
    setMessages([]);
    setQuestion("");
    setError("");
  };

  const handleAsk = async (event) => {
    event.preventDefault();

    const query = question.trim();
    const selectedDocument = documentId.trim();

    if (!query || loading) return;

    if (!selectedDocument) {
      setError(
        "Please upload a PDF in Documents or enter a Document ID."
      );
      return;
    }

    setLoading(true);
    setError("");
    setQuestion("");

    const userMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: query,
    };

    setMessages((previous) => [...previous, userMessage]);

    try {
      localStorage.setItem(
        "trustrag_document_id",
        selectedDocument
      );

      let currentConversationId = conversationId;

      if (!currentConversationId) {
        const conversation = await post("/conversations", {
          document_id: selectedDocument,
        });

        currentConversationId =
          conversation.conversation_id;

        if (!currentConversationId) {
          throw new Error(
            "The backend did not return a conversation ID."
          );
        }

        setConversationId(currentConversationId);
      }

      const result = await post("/chat/analyze", {
        document_id: selectedDocument,
        conversation_id: currentConversationId,
        query,
        top_k: 3,
      });

      const assistantMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content:
          typeof result.answer === "string"
            ? result.answer
            : result.answer?.answer ||
              "No answer was returned.",
        sources: result.sources || [],
        verification: result.verification || null,
        confidence: result.confidence || null,
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);
    } catch (err) {
      setError(err.message || "Unable to generate an answer.");
    } finally {
      setLoading(false);
    }
  };

  const confidenceText = (confidence) => {
    if (!confidence) return null;

    return (
      confidence.assessment ||
      confidence.heuristic_score ||
      "Available"
    );
  };

  return (
    <div className="ai-chat-page">
      <div className="section-heading">
        <h2>AI Research Chat</h2>
        <p>
          Ask questions about your uploaded documents using
          TrustRAG hybrid retrieval.
        </p>
      </div>

      <div className="chat-document-panel">
        <div className="chat-document-title">
          <FileText size={20} />
          <span>Active Research Document</span>
        </div>

        <input
          type="text"
          value={documentId}
          onChange={(event) => {
            setDocumentId(event.target.value);
            setConversationId("");
            setMessages([]);
          }}
          placeholder="Enter your Document ID"
          disabled={loading}
        />

        <button
          type="button"
          className="document-secondary-button"
          onClick={startNewChat}
          disabled={loading}
        >
          <Plus size={17} />
          New Chat
        </button>
      </div>

      <div className="chat-container">
        <div className="chat-header">
          <div className="chat-header-title">
            <BrainCircuit size={24} />

            <div>
              <h3>TrustRAG Assistant</h3>
              <p>Document-grounded AI research assistant</p>
            </div>
          </div>

          <span className="chat-model-badge">
            Ollama · llama3.2:1b
          </span>
        </div>

        <div className="chat-messages">
          {messages.length === 0 && !loading && (
            <div className="chat-welcome">
              <BrainCircuit size={48} />

              <h2>Ask TrustRAG</h2>

              <p>
                Upload a research PDF, then ask questions
                about its content.
              </p>

              <div className="chat-suggestions">
                <button
                  type="button"
                  onClick={() =>
                    setQuestion(
                      "What is the main objective of this research?"
                    )
                  }
                >
                  What is the main objective?
                </button>

                <button
                  type="button"
                  onClick={() =>
                    setQuestion(
                      "What methodology does this research propose?"
                    )
                  }
                >
                  Explain the methodology
                </button>
              </div>
            </div>
          )}

          {messages.map((message) => (
            <div
              key={message.id}
              className={`chat-message ${message.role}`}
            >
              <div className="chat-avatar">
                {message.role === "user" ? (
                  <User size={19} />
                ) : (
                  <Bot size={19} />
                )}
              </div>

              <div className="chat-message-body">
                <div className="chat-message-name">
                  {message.role === "user"
                    ? "You"
                    : "TrustRAG"}
                </div>

                <div className="chat-message-content">
                  {message.content}
                </div>

                {message.role === "assistant" && (
                  <>
                    {message.sources.length > 0 && (
                      <div className="chat-evidence">
                        <h4>
                          <BookOpen size={17} />
                          Evidence Sources
                        </h4>

                        {message.sources.map(
                          (source, index) => (
                            <div
                              className="chat-source"
                              key={index}
                            >
                              <strong>
                                {source.reference ||
                                  `Source ${index + 1}`}
                              </strong>

                              {source.page_number != null && (
                                <span>
                                  Page {source.page_number}
                                </span>
                              )}

                              {source.excerpt && (
                                <p>{source.excerpt}</p>
                              )}
                            </div>
                          )
                        )}
                      </div>
                    )}

                    {message.verification && (
                      <div className="chat-verification">
                        <ShieldCheck size={17} />
                        <span>
                          Verification results available
                        </span>
                      </div>
                    )}

                    {message.confidence && (
                      <div className="chat-confidence">
                        Confidence assessment:{" "}
                        {String(
                          confidenceText(message.confidence)
                        )}
                      </div>
                    )}
                  </>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="chat-loading">
              <LoaderCircle
                size={20}
                className="spin"
              />
              TrustRAG is retrieving evidence and
              generating an answer. This may take a minute
              or longer on a local model.
            </div>
          )}
        </div>

        {error && (
          <div className="document-alert error">
            <AlertCircle size={19} />
            <span>{error}</span>
          </div>
        )}

        <form
          className="chat-input-area"
          onSubmit={handleAsk}
        >
          <input
            type="text"
            value={question}
            onChange={(event) =>
              setQuestion(event.target.value)
            }
            placeholder="Ask a question about your research PDF..."
            disabled={loading}
          />

          <button
            type="submit"
            className="primary-button"
            disabled={
              loading ||
              !question.trim() ||
              !documentId.trim()
            }
          >
            <Send size={18} />
            Send
          </button>
        </form>
      </div>
    </div>
  );
}

export default AIChat;
