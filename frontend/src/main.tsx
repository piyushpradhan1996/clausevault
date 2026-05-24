import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

type ContractSummary = {
  id: number;
  title: string;
  client_name: string;
  freelancer_name: string;
  source_type: string;
  tags: string[];
  chunk_count: number;
  created_at: string;
};

type Obligation = {
  id: string;
  type: string;
  title: string;
  responsible_party: string;
  due_date: string;
  description: string;
  risk_level: string;
  citation: string;
};

type PaymentTerm = {
  title: string;
  amount_or_rate: string;
  due_date: string;
  invoice_trigger: string;
  citation: string;
};

type RenewalTerm = {
  title: string;
  notice_period: string;
  renewal_behavior: string;
  citation: string;
};

type RiskItem = {
  title: string;
  severity: string;
  why_it_matters: string;
  suggested_action: string;
  citation: string;
};

type AnalysisResponse = {
  id: number;
  contract: ContractSummary;
  analysis: {
    contract_id: number;
    title: string;
    executive_summary: string;
    obligations: Obligation[];
    payment_terms: PaymentTerm[];
    renewal_terms: RenewalTerm[];
    risks: RiskItem[];
    key_dates: string[];
    follow_up_questions: string[];
    citations: string[];
  };
  retrieved_context: Array<{ citation: string; score: number; text: string; section: string }>;
  guardrail_result: { passed: boolean; warnings: string[]; errors: string[] };
  model_metadata: { provider: string; prompt_version: string; used_rag: boolean; retrieved_context_count: number };
  created_at: string;
};

type AskResponse = {
  answer: string;
  citations: string[];
  retrieved_context: Array<{ citation: string; score: number; text: string; section: string }>;
  guardrail_result: { passed: boolean; warnings: string[]; errors: string[] };
};

const sampleContract = `Payment Terms
The Client shall pay the Contractor USD 4,000 for the website redesign project. The Contractor may invoice 50 percent upon signing and 50 percent upon acceptance of final deliverables. Payment is due within 15 days of invoice receipt.

Deliverables
The Contractor shall deliver wireframes, a responsive website prototype, and production-ready frontend pages. The Client must provide brand assets and feedback within 5 business days after each milestone review.

Renewal and Termination
This agreement starts on June 1, 2026 and ends on August 31, 2026. Either party may terminate the agreement with at least 14 days written notice. Late payment or material breach may pause delivery work.

Confidentiality
The Contractor must keep Client materials confidential and may not share unpublished assets without written permission.`;

function App() {
  const [activeView, setActiveView] = useState<"analyze" | "history">("analyze");
  const [title, setTitle] = useState("Website Redesign Agreement");
  const [clientName, setClientName] = useState("Acme Studio");
  const [freelancerName, setFreelancerName] = useState("Piyush Pradhan");
  const [content, setContent] = useState(sampleContract);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [history, setHistory] = useState<ContractSummary[]>([]);
  const [question, setQuestion] = useState("When is payment due?");
  const [answer, setAnswer] = useState<AskResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  const riskCounts = useMemo(() => {
    const counts = { high: 0, medium: 0, low: 0 };
    analysis?.analysis.risks.forEach((risk) => {
      const key = risk.severity as keyof typeof counts;
      counts[key] = (counts[key] || 0) + 1;
    });
    return counts;
  }, [analysis]);

  useEffect(() => {
    refreshHistory();
  }, []);

  async function refreshHistory() {
    const response = await fetch("/api/contracts");
    if (response.ok) {
      setHistory(await response.json());
    }
  }

  async function submitContract(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    setAnswer(null);
    try {
      const response = await fetch("/api/contracts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          client_name: clientName,
          freelancer_name: freelancerName,
          source_type: "pasted_text",
          content,
          tags: ["contract", "freelance"]
        })
      });
      if (!response.ok) {
        throw new Error("Unable to analyze contract. Check required fields and try again.");
      }
      setAnalysis(await response.json());
      await refreshHistory();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function loadContract(id: number) {
    setLoading(true);
    setMessage("");
    setAnswer(null);
    try {
      const response = await fetch(`/api/contracts/${id}`);
      if (!response.ok) throw new Error("Could not load contract analysis.");
      setAnalysis(await response.json());
      setActiveView("analyze");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function askQuestion(event: React.FormEvent) {
    event.preventDefault();
    if (!analysis) return;
    setLoading(true);
    setMessage("");
    try {
      const response = await fetch(`/api/contracts/${analysis.contract.id}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, top_k: 5 })
      });
      if (!response.ok) throw new Error("Could not answer the question.");
      setAnswer(await response.json());
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <header className="app-header">
        <div>
          <p className="eyebrow">Contract intelligence workspace</p>
          <h1>ClauseVault</h1>
          <p className="subtitle">Track payment terms, obligations, risks, and renewal clauses from contract text.</p>
        </div>
        <nav>
          <button className={activeView === "analyze" ? "active" : ""} onClick={() => setActiveView("analyze")}>Analyze</button>
          <button className={activeView === "history" ? "active" : ""} onClick={() => setActiveView("history")}>History</button>
        </nav>
      </header>

      {message && <div className="notice">{message}</div>}

      {activeView === "history" ? (
        <section className="panel">
          <div className="section-heading">
            <h2>Saved Contracts</h2>
            <button onClick={refreshHistory}>Refresh</button>
          </div>
          <div className="history-list">
            {history.map((item) => (
              <button key={item.id} className="history-row" onClick={() => loadContract(item.id)}>
                <span>
                  <strong>{item.title}</strong>
                  <small>{item.client_name || "No client"} | {item.chunk_count} indexed chunks</small>
                </span>
                <span>{new Date(item.created_at).toLocaleDateString()}</span>
              </button>
            ))}
            {!history.length && <p className="empty">No contracts saved yet.</p>}
          </div>
        </section>
      ) : (
        <div className="layout">
          <section className="panel input-panel">
            <div className="section-heading">
              <h2>New Contract</h2>
              <button type="button" onClick={() => setContent(sampleContract)}>Use Sample</button>
            </div>
            <form onSubmit={submitContract}>
              <label>
                Contract title
                <input value={title} onChange={(event) => setTitle(event.target.value)} />
              </label>
              <div className="field-grid">
                <label>
                  Client
                  <input value={clientName} onChange={(event) => setClientName(event.target.value)} />
                </label>
                <label>
                  Freelancer / vendor
                  <input value={freelancerName} onChange={(event) => setFreelancerName(event.target.value)} />
                </label>
              </div>
              <label>
                Contract text
                <textarea value={content} onChange={(event) => setContent(event.target.value)} />
              </label>
              <button className="primary" disabled={loading}>{loading ? "Working..." : "Analyze Contract"}</button>
            </form>
          </section>

          <section className="results">
            {!analysis ? (
              <div className="panel empty-state">
                <h2>Contract dashboard appears here</h2>
                <p>Paste a contract or use the sample to extract obligations, payment terms, risks, and grounded clause citations.</p>
              </div>
            ) : (
              <>
                <section className="panel">
                  <div className="section-heading">
                    <div>
                      <h2>{analysis.analysis.title}</h2>
                      <p>{analysis.analysis.executive_summary}</p>
                    </div>
                    <div className="actions">
                      <a href={`/api/contracts/${analysis.contract.id}/export.md`} target="_blank">Markdown</a>
                      <a href={`/api/contracts/${analysis.contract.id}/export.pdf`} target="_blank">PDF</a>
                    </div>
                  </div>
                  <div className="metrics">
                    <div><strong>{analysis.analysis.obligations.length}</strong><span>Obligations</span></div>
                    <div><strong>{analysis.analysis.payment_terms.length}</strong><span>Payment terms</span></div>
                    <div><strong>{analysis.analysis.renewal_terms.length}</strong><span>Renewal terms</span></div>
                    <div><strong>{riskCounts.high + riskCounts.medium + riskCounts.low}</strong><span>Risks</span></div>
                  </div>
                  <div className={analysis.guardrail_result.passed ? "status ok" : "status warn"}>
                    Guardrails: {analysis.guardrail_result.passed ? "passed" : "needs review"} | Provider: {analysis.model_metadata.provider} | RAG chunks: {analysis.model_metadata.retrieved_context_count}
                  </div>
                </section>

                <Section title="Obligations">
                  {analysis.analysis.obligations.map((item) => (
                    <article className="row-card" key={item.id}>
                      <div>
                        <strong>{item.id}: {item.title}</strong>
                        <p>{item.description}</p>
                        <small>{item.type} | Responsible: {item.responsible_party} | Due: {item.due_date}</small>
                      </div>
                      <span className={`pill ${item.risk_level}`}>{item.risk_level}</span>
                    </article>
                  ))}
                </Section>

                <div className="two-col">
                  <Section title="Payment Terms">
                    {analysis.analysis.payment_terms.map((item, index) => (
                      <article className="compact" key={`${item.title}-${index}`}>
                        <strong>{item.title}</strong>
                        <p>Amount: {item.amount_or_rate}</p>
                        <p>Due: {item.due_date}</p>
                        <small>{item.citation}</small>
                      </article>
                    ))}
                    {!analysis.analysis.payment_terms.length && <p className="empty">No explicit payment terms found.</p>}
                  </Section>
                  <Section title="Renewal / Termination">
                    {analysis.analysis.renewal_terms.map((item, index) => (
                      <article className="compact" key={`${item.title}-${index}`}>
                        <strong>{item.title}</strong>
                        <p>{item.renewal_behavior}</p>
                        <small>{item.citation}</small>
                      </article>
                    ))}
                    {!analysis.analysis.renewal_terms.length && <p className="empty">No renewal or termination terms found.</p>}
                  </Section>
                </div>

                <Section title="Risks">
                  {analysis.analysis.risks.map((item, index) => (
                    <article className="row-card" key={`${item.title}-${index}`}>
                      <div>
                        <strong>{item.title}</strong>
                        <p>{item.why_it_matters}</p>
                        <small>{item.suggested_action}</small>
                      </div>
                      <span className={`pill ${item.severity}`}>{item.severity}</span>
                    </article>
                  ))}
                  {!analysis.analysis.risks.length && <p className="empty">No obvious risk clauses detected by the mock provider.</p>}
                </Section>

                <section className="panel">
                  <h2>Ask This Contract</h2>
                  <form className="ask-form" onSubmit={askQuestion}>
                    <input value={question} onChange={(event) => setQuestion(event.target.value)} />
                    <button className="primary" disabled={loading}>Ask</button>
                  </form>
                  {answer && (
                    <div className="answer">
                      <p>{answer.answer}</p>
                      <small>Citations: {answer.citations.join(", ") || "none"}</small>
                    </div>
                  )}
                </section>
              </>
            )}
          </section>
        </div>
      )}
    </main>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="panel">
      <h2>{title}</h2>
      <div className="stack">{children}</div>
    </section>
  );
}

createRoot(document.getElementById("root")!).render(<App />);

