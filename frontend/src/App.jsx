import { useState } from 'react'
import './App.css'

function App() {
  const [code, setCode] = useState(`def calculate(numbers):
    total = 0
    for number in numbers:
        if number > 0:
            total += number
    return total

result = calculate([10, -5, 20])
print(result)`)
  const [activePage, setActivePage] = useState('home')
  const [analysisResult, setAnalysisResult] = useState(null)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analysisError, setAnalysisError] = useState('')
  const [isGeneratingPdf, setIsGeneratingPdf] = useState(false)
  const [pdfError, setPdfError] = useState('')
  const [expandedSection, setExpandedSection] = useState(1)
  // PDF Generation
const generatePdfBlob = async () => {
  if (!analysisResult?.report) {
    throw new Error('Please analyse your code first.')
  }

  setIsGeneratingPdf(true)
  setPdfError('')

  try {
    const response = await fetch(
      'http://127.0.0.1:8000/generate-pdf',
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          source_code: code,
          report: analysisResult.report,
        }),
      }
    )

    if (!response.ok) {
      const errorData = await response.json()
      throw new Error(errorData.detail || 'PDF generation failed.')
    }

    return await response.blob()
  } finally {
    setIsGeneratingPdf(false)
  }
}

// View PDF
const handleViewPdf = async () => {
  const pdfWindow = window.open('', '_blank')

  if (!pdfWindow) {
    setPdfError('Please allow pop-ups to view the PDF.')
    return
  }

  try {
    const pdfBlob = await generatePdfBlob()
    const pdfUrl = URL.createObjectURL(pdfBlob)
    pdfWindow.location.href = pdfUrl
  } catch (error) {
    pdfWindow.close()
    setPdfError(error.message)
  }
}

// Download PDF
const handleDownloadPdf = async () => {
  try {
    const pdfBlob = await generatePdfBlob()
    const pdfUrl = URL.createObjectURL(pdfBlob)

    const link = document.createElement('a')
    link.href = pdfUrl
    link.download = 'D_CODE_Analysis_Report.pdf'

    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)

    setTimeout(() => URL.revokeObjectURL(pdfUrl), 1000)
  } catch (error) {
    setPdfError(error.message)
  }
}

// Analyze Code
const handleAnalyze = async () => {
  if (!code.trim()) {
    setAnalysisError('Please enter some Python code first.')
    return
  }

  setIsAnalyzing(true)
  setAnalysisError('')
  setAnalysisResult(null)

  try {
    const response = await fetch('http://127.0.0.1:8000/analyze', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ code }),
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(
        typeof data.detail === 'string'
          ? data.detail
          : JSON.stringify(data.detail || 'Analysis failed.')
      )
    }

    setAnalysisResult(data)

  } catch (error) {
    setAnalysisError(
      error.message || 'Unable to connect to the D*CODE backend.'
    )
  } finally {
    setIsAnalyzing(false)
  }
}

  if (activePage === 'home') {
  return (
    <div className="landing-page">
      <nav className="landing-nav">
        <img
          src="/dcode-logo.png.png"
          alt="D*CODE Python Intelligence"
          className="landing-logo"
        />

        <button
          className="landing-nav-button"
          onClick={() => setActivePage('analysis')}
        >
          Open Workspace ↗
        </button>
      </nav>

      <main className="landing-content">

  <div className="landing-hero">

    {/* Left side: Introduction */}
    <div className="landing-hero-text">

      <div className="landing-tag">
        <span className="status-dot"></span>
        INTELLIGENT PYTHON CODE ANALYSIS
      </div>

      <h1>
        Understand Code.
        <br />
        Discover <span>Logic.</span>
        <br />
        Visualise <span>Intelligence.</span>
      </h1>

      <p className="landing-description">
        D*CODE transforms complex Python programs into understandable
        insights. Explore code structure, data flow, complexity and
        execution paths through advanced static analysis and
        AI-powered explanations.
      </p>

      <button
        className="landing-explore-button"
        onClick={() => setActivePage('analysis')}
      >
        Explore Code Analysis <span>↗</span>
      </button>

    </div>

    {/* Right side: Code Intelligence Visual */}
    <div className="landing-visual">

      <div className="visual-glow"></div>

      <div className="visual-orbit orbit-one"></div>
      <div className="visual-orbit orbit-two"></div>

      <div className="visual-node node-one"></div>
      <div className="visual-node node-two"></div>
      <div className="visual-node node-three"></div>
      <div className="visual-node node-four"></div>

      <div className="code-window">
        <div className="code-window-header">
          <div className="window-dots">
            <i></i><i></i><i></i>
          </div>
          <span>intelligence.py</span>
          <span className="window-status">ANALYSING</span>
        </div>

        <div className="code-window-body">
          <p><span>01</span> <b>def</b> analyse_code(source):</p>
          <p><span>02</span> &nbsp;&nbsp;structure = inspect(source)</p>
          <p><span>03</span> &nbsp;&nbsp;data_flow = track_variables()</p>
          <p><span>04</span> &nbsp;&nbsp;complexity = evaluate()</p>
          <p><span>05</span> &nbsp;&nbsp;<b>return</b> intelligence</p>

          <div className="code-result">
            <span className="result-dot"></span>
            ANALYSIS COMPLETE
          </div>
        </div>
      </div>

      <div className="floating-card flow-card">
        <span>01 / DATA FLOW</span>
        <strong>Variable Tracking</strong>
        <div className="mini-flow">
          <i></i><b></b><i></i><b></b><i></i>
        </div>
      </div>

      <div className="floating-card complexity-card">
        <span>02 / COMPLEXITY</span>
        <strong>O(n log n)</strong>
        <small>Algorithm Analysis</small>
      </div>

      <div className="visual-center-label">
        <div className="center-icon">D</div>
        <strong>D*CODE</strong>
        <span>CODE INTELLIGENCE</span>
      </div>

    </div>

  </div>

  {/* Features */}
  <div className="landing-features">

    <div>
      <span>01</span>
      <h3>Analyse</h3>
      <p>Understand your code structure and logic.</p>
    </div>

    <div>
      <span>02</span>
      <h3>Explain</h3>
      <p>Turn complex concepts into clear explanations.</p>
    </div>

    <div>
      <span>03</span>
      <h3>Visualise</h3>
      <p>Explore execution paths through flow graphs.</p>
    </div>

  </div>

</main>

      <div className="landing-footer">
        <span>D*CODE — PYTHON CODE INTELLIGENCE</span>
        <span>Built for understanding, not just debugging.</span>
      </div>
    </div>
  )
}

  return (
    <div className="app-container">

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand">
          <img
            src="/dcode-logo.png.png"
            alt="D*CODE"
            className="sidebar-logo"
          />
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">WORKSPACE</p>

          <button
            className={`nav-item ${activePage === 'analysis' ? 'active' : ''}`}
            onClick={() => setActivePage('analysis')}
        >
           <span>⌘</span> Code Analysis
          </button>

          <button
            className={`nav-item ${activePage === 'reports' ? 'active' : ''}`}
            onClick={() => setActivePage('reports')}
          >
            <span>▤</span> My Reports
          </button>

          <button
            className={`nav-item ${activePage === 'history' ? 'active' : ''}`}
            onClick={() => setActivePage('history')}
          >
            <span>◈</span> History
          </button>
        </div>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot"></span>
            Analysis Engine Ready
          </div>
          <p>D*CODE v1.0.0</p>
        </div>
      </aside>

      {/* Main Dashboard */}
      <main className="main-content">

        <header className="topbar">
          <div>
            <p className="breadcrumb">WORKSPACE / CODE ANALYSIS</p>
            <h1>Python Code Analysis</h1>
          </div>

          <div className="topbar-right">
            <span className="engine-badge">● ENGINE ONLINE</span>
            <div className="profile-icon">D</div>
          </div>
        </header>

        {activePage === 'analysis' && (
          <>

        <section className="welcome-section">
          <div>
            <h2>Understand your code<span>.</span></h2>
            <p>
              Explore your Python code through intelligent static analysis,
              visual insights and beginner-friendly explanations.
            </p>
          </div>
        </section>

        {/* Code Editor */}
        <section className="editor-card">
          <div className="card-header">
            <div>
              <span className="section-number">01</span>
              <h3>Code Input</h3>
            </div>

            <span className="language-badge">PYTHON 3</span>
          </div>

          <div className="editor-toolbar">
            <span>main.py</span>
            <span>● Python</span>
          </div>

          <textarea
            className="code-editor"
            value={code}
            onChange={(event) => setCode(event.target.value)}
            spellCheck="false"
            placeholder="Paste your Python code here..."
          />

          <div className="editor-footer">
            <span>{code.split('\n').length} lines</span>

            <button
              className="clear-button"
              onClick={() => setCode('')}
            >
              Clear code
            </button>
          </div>

          <div className="analysis-actions">
            <button
              className="analyze-button"
              onClick={handleAnalyze}
             disabled={isAnalyzing}
    >
             {isAnalyzing ? 'Analysing Code...' : 'Analyse Code'}
             {!isAnalyzing && <span>↗</span>}
            </button>
            {analysisError && (
              <p className="analysis-error">
                {analysisError}
              </p>
           )}

            {analysisResult && (
             <p className="analysis-success">
               ✓ Code analysis completed successfully!
             </p>
          )}

            <p>Powered by D*CODE Static Analysis Engine</p>
          </div>
        </section>

        {/* Analysis Results */}
{analysisResult ? (
  <section className="results-section">

    <div className="results-heading">
      <div>
        <span className="section-number">02</span>
        <h3>Analysis Results</h3>
      </div>
      <span className="preview-label">ANALYSIS COMPLETE</span>
    </div>

    {/* Summary Cards */}
    <div className="insight-grid">

      <div className="insight-card">
        <span>01 / ANALYSIS</span>
        <h3>{analysisResult.summary?.analyzers_executed ?? 14}</h3>
        <p>Analyzers Executed</p>
      </div>

      <div className="insight-card">
        <span>02 / OBJECTS</span>
        <h3>{analysisResult.summary?.total_objects ?? 0}</h3>
        <p>Objects Detected</p>
      </div>

      <div className="insight-card">
        <span>03 / MUTATIONS</span>
        <h3>{analysisResult.summary?.total_mutations ?? 0}</h3>
        <p>Object Mutations</p>
      </div>

      <div className="insight-card">
        <span>04 / EXECUTION</span>
        <h3>
          {analysisResult.summary?.duration_seconds ?? 0}s
        </h3>
        <p>Analysis Duration</p>
      </div>

    </div>

    {/* Complexity Highlight */}
    <div className="complexity-highlight">
      <span>ESTIMATED TIME COMPLEXITY</span>

      <h2>
        {analysisResult.result?.complexity?.estimated_time_complexity ?? 'N/A'}
      </h2>

      <p>
        Cyclomatic Complexity: {
          analysisResult.result?.complexity?.cyclomatic_complexity ?? 'N/A'
        }
      </p>
    </div>

    {/* Expandable Report Sections */}
    <div className="report-sections">

      <div className="report-heading">
        <h3>Detailed Code Analysis</h3>
        <p>Explore all 13 sections of your Python analysis.</p>
      </div>

      {analysisResult.report?.sections?.map((section) => (

        <div className="report-accordion" key={section.number}>

          <button
            className={`report-accordion-header ${
              expandedSection === section.number ? 'expanded' : ''
            }`}
            onClick={() =>
              setExpandedSection(
                expandedSection === section.number
                  ? null
                  : section.number
              )
            }
          >
            <div className="report-title">
              <span>
                {String(section.number).padStart(2, '0')}
              </span>

              <h4>{section.title}</h4>
            </div>

            <span className="accordion-icon">
              {expandedSection === section.number ? '−' : '+'}
            </span>
          </button>

          {expandedSection === section.number && (

            <div className="report-accordion-content">

              {section.content?.map((item, index) => {

                if (item.type === 'heading') {
                  return (
                    <h4 className="report-subheading" key={index}>
                      {item.text}
                    </h4>
                  )
                }

                if (item.type === 'paragraph') {
                  return (
                    <p className="report-paragraph" key={index}>
                      {item.text}
                    </p>
                  )
                }

                if (item.type === 'list') {
                  return (
                    <div className="report-list-item" key={index}>
                      <span>✦</span>
                      {item.text}
                    </div>
                  )
                }

                if (item.type === 'image' && item.text) {
                  return (
                    <div className="cfg-image-container" key={index}>
                      <h4>{item.name || 'Control Flow Graph'}</h4>

                     <img
                       src={
                         item.text.startsWith('data:')
                          ? item.text
                          : `data:image/png;base64,${item.text}`
                       }
                       alt={item.name || 'Control Flow Graph'}
                       className="cfg-image"
                     />
                    </div>
                  )
                }

                return null
              })}

            </div>
          )}

        </div>
      ))}

    </div>
    {/* PDF Export Section */}
<div className="pdf-export-section">

  <div className="pdf-export-info">
    <span className="section-number">03</span>
    <h3>Your Analysis Report is Ready</h3>
    <p>
      View or save your complete D*CODE Python analysis report.
    </p>
  </div>

  <div className="pdf-export-actions">

    <button
      className="view-pdf-button"
      onClick={handleViewPdf}
      disabled={isGeneratingPdf}
    >
      {isGeneratingPdf ? 'Generating...' : 'View PDF ↗'}
    </button>

    <button
      className="download-pdf-button"
      onClick={handleDownloadPdf}
      disabled={isGeneratingPdf}
    >
      {isGeneratingPdf ? 'Generating...' : 'Download PDF ↓'}
    </button>

  </div>

  {pdfError && (
    <p className="analysis-error">{pdfError}</p>
  )}

</div>

  </section>
) : (
  <section className="results-section">

    <div className="results-heading">
      <div>
        <span className="section-number">02</span>
        <h3>Analysis Overview</h3>
      </div>

      <span className="preview-label">PREVIEW</span>
    </div>

    <div className="insight-grid">

      <div className="insight-card">
        <span>01 / STRUCTURE</span>
        <h3>Code Structure</h3>
        <p>Understand functions, classes and statements.</p>
      </div>

      <div className="insight-card">
        <span>02 / COMPLEXITY</span>
        <h3>Complexity</h3>
        <p>Explore time and space complexity.</p>
      </div>

      <div className="insight-card">
        <span>03 / DATA FLOW</span>
        <h3>Data Flow</h3>
        <p>Track how variables are defined and used.</p>
      </div>

      <div className="insight-card">
        <span>04 / VISUALIZATION</span>
        <h3>Control Flow Graph</h3>
        <p>Visualize the execution paths in your code.</p>
      </div>

    </div>

  </section>
)}
          </>
        )}

       {/* My Reports Page */}
{activePage === 'reports' && (
  <section className="welcome-section">
    <h2>My Reports<span>.</span></h2>
    <p>
      Access your previously generated Python analysis reports.
    </p>

    <div className="insight-card">
      <h3>No reports yet</h3>
      <p>
        Your generated analysis reports will appear here.
        Analyse your first Python program to get started.
      </p>
      <button
        className="analyze-button"
        onClick={() => setActivePage('analysis')}
      >
        Analyse Code ↗
      </button>
    </div>
  </section>
)}

{/* History Page */}
{activePage === 'history' && (
  <section className="welcome-section">
    <h2>Analysis History<span>.</span></h2>
    <p>
      Revisit your previously analysed Python programs.
    </p>

    <div className="insight-card">
      <h3>No analysis history</h3>
      <p>
        Your previous code analysis activities will appear here.
      </p>
      <button
        className="analyze-button"
        onClick={() => setActivePage('analysis')}
      >
        Start New Analysis ↗
      </button>
    </div>
  </section>
)}

      </main>
    </div>
  )
}

export default App
