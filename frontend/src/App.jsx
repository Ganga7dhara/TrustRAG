
import { useState } from "react";

import {
  LayoutDashboard,
  FileText,
  MessageSquare,
  ShieldCheck,
  BarChart3,
  BrainCircuit,
  Menu,
  ArrowRight,
  CheckCircle2,
  Server,
  ClipboardCheck,
} from "lucide-react";

// Application modules
import Documents from "./pages/Documents";
import AIChat from "./pages/AIChat";
import Verification from "./pages/Verification";
import Research from "./pages/Research";
import HumanReview from "./pages/HumanReview";

// Application stylesheet
import "./App.css";

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const menuItems = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "Documents", icon: FileText },
    { name: "AI Chat", icon: MessageSquare },
    { name: "Verification", icon: ShieldCheck },
    { name: "Research", icon: BarChart3 },
    { name: "Human Review", icon: ClipboardCheck },
  ];

  const modules = [
    {
      title: "Document Management",
      description:
        "Upload PDF documents and prepare them for retrieval.",
      icon: FileText,
      page: "Documents",
    },
    {
      title: "AI Research Chat",
      description:
        "Ask questions using context-aware hybrid retrieval.",
      icon: MessageSquare,
      page: "AI Chat",
    },
    {
      title: "Answer Verification",
      description:
        "Review citations, evidence, and confidence assessments.",
      icon: ShieldCheck,
      page: "Verification",
    },
    {
      title: "Research Evaluation",
      description:
        "Compare Vanilla LLM, Dense RAG, and TrustRAG.",
      icon: BarChart3,
      page: "Research",
    },
    {
      title: "Human Review",
      description:
        "Evaluate generated answers and record correctness labels.",
      icon: ClipboardCheck,
      page: "Human Review",
    },
  ];

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside
        className={`sidebar ${
          sidebarOpen ? "" : "collapsed"
        }`}
      >
        <div className="sidebar-brand">
          <BrainCircuit size={30} />

          {sidebarOpen && <h2>TrustRAG</h2>}
        </div>

        <div className="sidebar-section-label">
          {sidebarOpen && "WORKSPACE"}
        </div>

        <nav className="sidebar-nav">
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name
                    ? "active"
                    : ""
                }`}
                onClick={() =>
                  setActivePage(item.name)
                }
                title={item.name}
              >
                <Icon size={20} />

                {sidebarOpen && (
                  <span>{item.name}</span>
                )}
              </button>
            );
          })}
        </nav>

        {sidebarOpen && (
          <div className="sidebar-footer">
            <span className="version-label">
              TrustRAG v2.3.0
            </span>

            <p>Research Prototype</p>
          </div>
        )}
      </aside>

      {/* Main application */}
      <div className="main-area">
        {/* Header */}
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="menu-toggle"
              onClick={() =>
                setSidebarOpen(!sidebarOpen)
              }
              aria-label="Toggle sidebar"
            >
              <Menu size={22} />
            </button>

            <div>
              <h2>{activePage}</h2>

              <p>
                Context-Aware Hybrid Retrieval System
              </p>
            </div>
          </div>

          <div className="topbar-right">
            <span className="research-badge">
              <CheckCircle2 size={16} />
              Research Workspace
            </span>
          </div>
        </header>

        {/* Page content */}
        <main className="page-content">
          {/* Module 1: Dashboard */}
          {activePage === "Dashboard" && (
            <>
              <section className="welcome-section">
                <div>
                  <span className="eyebrow">
                    AI RESEARCH PLATFORM
                  </span>

                  <h1>Welcome to TrustRAG</h1>

                  <p>
                    Explore context-aware retrieval,
                    evidence-grounded answers,
                    hallucination verification, and
                    research evaluation in one workspace.
                  </p>

                  <button
                    className="primary-button"
                    onClick={() =>
                      setActivePage("Documents")
                    }
                  >
                    Get Started
                    <ArrowRight size={18} />
                  </button>
                </div>

                <div className="welcome-icon">
                  <BrainCircuit
                    size={90}
                    strokeWidth={1.2}
                  />
                </div>
              </section>

              {/* Platform overview */}
              <section className="overview-section">
                <div className="section-heading">
                  <h2>Platform Overview</h2>

                  <p>
                    Core capabilities of your TrustRAG
                    research system
                  </p>
                </div>

                <div className="stats-grid">
                  <div className="stat-card">
                    <FileText size={26} />
                    <h3>PDF Processing</h3>
                    <p>
                      Document chunking and indexing
                    </p>
                  </div>

                  <div className="stat-card">
                    <BrainCircuit size={26} />
                    <h3>Hybrid Retrieval</h3>
                    <p>
                      BM25, FAISS, and reranking
                    </p>
                  </div>

                  <div className="stat-card">
                    <ShieldCheck size={26} />
                    <h3>Verification</h3>
                    <p>
                      Evidence and contradiction checks
                    </p>
                  </div>

                  <div className="stat-card">
                    <BarChart3 size={26} />
                    <h3>Evaluation</h3>
                    <p>
                      Three-system research comparison
                    </p>
                  </div>
                </div>
              </section>

              {/* Module navigation cards */}
              <section className="modules-section">
                <div className="section-heading">
                  <h2>Explore Modules</h2>

                  <p>
                    Select a module to continue your
                    research workflow
                  </p>
                </div>

                <div className="modules-grid">
                  {modules.map((module) => {
                    const Icon = module.icon;

                    return (
                      <div
                        className="module-card"
                        key={module.title}
                      >
                        <div className="module-icon">
                          <Icon size={25} />
                        </div>

                        <h3>{module.title}</h3>

                        <p>{module.description}</p>

                        <button
                          className="module-link"
                          onClick={() =>
                            setActivePage(module.page)
                          }
                        >
                          Open Module
                          <ArrowRight size={17} />
                        </button>
                      </div>
                    );
                  })}
                </div>
              </section>

              <div className="system-note">
                <Server size={19} />

                <span>
                  Backend: FastAPI | LLM: Ollama |
                  Retrieval: BM25 + FAISS
                </span>
              </div>
            </>
          )}

          {/* Module 2: Documents */}
          {activePage === "Documents" && (
            <Documents />
          )}

          {/* Module 3: AI Chat */}
          {activePage === "AI Chat" && (
            <AIChat />
          )}

          {/* Module 4: Verification */}
          {activePage === "Verification" && (
            <Verification />
          )}

          {/* Module 5: Research */}
          {activePage === "Research" && (
            <Research />
          )}

          {/* Module 6: Human Review */}
          {activePage === "Human Review" && (
            <HumanReview />
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
