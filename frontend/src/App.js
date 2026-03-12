import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts';
import { AlertTriangle, TrendingUp, Activity, Zap, Target, Brain, Sparkles, RefreshCw, ChevronDown, ChevronUp, Play, Download } from 'lucide-react';
import './App.css';

const API_BASE = 'http://localhost:8000';

function App() {
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [driftPrediction, setDriftPrediction] = useState(null);
  const [simulationInput, setSimulationInput] = useState('');
  const [simulationResult, setSimulationResult] = useState(null);
  const [simulationLoading, setSimulationLoading] = useState(false);
  const [trendAnalysis, setTrendAnalysis] = useState(null);
  const [trendLoading, setTrendLoading] = useState(false);
  const [expandedSections, setExpandedSections] = useState({
    rootCause: true,
    simulation: false,
    trends: false
  });

  useEffect(() => {
    fetchAnalysis();
    const interval = setInterval(fetchAnalysis, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchAnalysis = async () => {
    try {
      const res = await axios.get(`${API_BASE}/analyze`);
      setAnalysis(res.data);
      calculateDriftPrediction(res.data);
      setLoading(false);
    } catch (err) {
      console.error('Error fetching analysis:', err);
      setLoading(false);
    }
  };

  const calculateDriftPrediction = (data) => {
    if (!data?.agent_results?.sales?.weekly_trend) return;
    
    const trend = data.agent_results.sales.weekly_trend;
    if (trend.length < 2) return;

    const x = trend.map((_, i) => i);
    const y = trend.map(t => t.icp_match_pct);
    
    const n = x.length;
    const sumX = x.reduce((a, b) => a + b, 0);
    const sumY = y.reduce((a, b) => a + b, 0);
    const sumXY = x.reduce((acc, xi, i) => acc + xi * y[i], 0);
    const sumX2 = x.reduce((acc, xi) => acc + xi * xi, 0);
    
    const slope = (n * sumXY - sumX * sumY) / (n * sumX2 - sumX * sumX);
    const intercept = (sumY - slope * sumX) / n;
    
    const currentScore = y[y.length - 1];
    const threshold = 30;
    
    if (slope >= 0) {
      setDriftPrediction({ status: 'stable', message: 'ICP alignment is stable or improving ✅', weeksUntilCritical: null });
    } else {
      const weeksUntilCritical = Math.ceil((threshold - intercept) / slope - (n - 1));
      setDriftPrediction({
        status: 'declining',
        message: `⚠️ Based on current Sales trends, ICP alignment will drop below ${threshold}% in approximately ${weeksUntilCritical} weeks.`,
        weeksUntilCritical,
        currentScore,
        slope: slope.toFixed(2)
      });
    }
  };

  const runSimulation = async () => {
    if (!simulationInput.trim()) return;
    
    setSimulationLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/simulate`, {
        scenario: simulationInput,
        current_alignment: analysis.alignment
      });
      setSimulationResult(res.data.prediction);
    } catch (err) {
      console.error('Simulation error:', err);
    }
    setSimulationLoading(false);
  };

  const requestTrendAnalysis = async () => {
    setTrendLoading(true);
    try {
      const res = await axios.get(`${API_BASE}/trend-analysis`);
      setTrendAnalysis(res.data.analysis);
      setExpandedSections(prev => ({ ...prev, trends: true }));
    } catch (err) {
      console.error('Trend analysis error:', err);
    }
    setTrendLoading(false);
  };

  const toggleSection = (section) => {
    setExpandedSections(prev => ({ ...prev, [section]: !prev[section] }));
  };

  if (loading) {
    return (
      <div className="loading-container">
        <div className="loader"></div>
        <p>Loading real-time analytics...</p>
      </div>
    );
  }

  if (!analysis) {
    return (
      <div className="error-container">
        <AlertTriangle size={48} />
        <p>No analysis data available. Please ensure backend is running and data is being collected.</p>
      </div>
    );
  }

  const { alignment, agent_results, root_cause } = analysis;
  const statusColor = alignment.overall >= 70 ? '#10b981' : alignment.overall >= 50 ? '#f59e0b' : '#ef4444';

  const radarData = [
    { metric: 'Marketing', value: alignment.scores.marketing },
    { metric: 'Sales', value: alignment.scores.sales },
    { metric: 'Product', value: alignment.scores.product }
  ];

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <div className="logo">
            <Target size={32} />
            <div>
              <h1>ICP Alignment System</h1>
              <p className="subtitle">Real-time Strategic Intelligence</p>
            </div>
          </div>
          <div className="header-actions">
            <button className="refresh-btn" onClick={fetchAnalysis}>
              <RefreshCw size={18} />
              Refresh
            </button>
            <div className="live-indicator">
              <div className="pulse"></div>
              <span>LIVE</span>
            </div>
          </div>
        </div>
      </header>

      <div className="container">
        <div className="hero-section">
          <div className="score-card-large" style={{ borderColor: statusColor }}>
            <div className="score-header">
              <h2>Overall ICP Alignment</h2>
              <span className="status-badge" style={{ backgroundColor: statusColor }}>
                {alignment.status}
              </span>
            </div>
            <div className="score-main">
              <div className="score-value" style={{ color: statusColor }}>
                {alignment.overall}<span className="percent">%</span>
              </div>
              <p className="score-description">Current alignment across all agents</p>
            </div>
            <div className="score-breakdown">
              <div className="score-item" style={{ borderColor: '#8b5cf6' }}>
                <Activity size={20} style={{ color: '#8b5cf6' }} />
                <div>
                  <span>Marketing</span>
                  <strong>{alignment.scores.marketing}%</strong>
                </div>
              </div>
              <div className="score-item" style={{ borderColor: '#10b981' }}>
                <TrendingUp size={20} style={{ color: '#10b981' }} />
                <div>
                  <span>Sales</span>
                  <strong>{alignment.scores.sales}%</strong>
                </div>
              </div>
              <div className="score-item" style={{ borderColor: '#3b82f6' }}>
                <Target size={20} style={{ color: '#3b82f6' }} />
                <div>
                  <span>Product</span>
                  <strong>{alignment.scores.product}%</strong>
                </div>
              </div>
            </div>
          </div>

          {driftPrediction && (
            <div className={`drift-predictor ${driftPrediction.status === 'declining' ? 'warning' : 'success'}`}>
              <div className="drift-header">
                <Zap size={24} />
                <h3>Drift Timeline Predictor</h3>
              </div>
              <p className="drift-message">{driftPrediction.message}</p>
              {driftPrediction.weeksUntilCritical && (
                <div className="drift-details">
                  <div className="drift-stat">
                    <span>Current Score</span>
                    <strong>{driftPrediction.currentScore}%</strong>
                  </div>
                  <div className="drift-stat">
                    <span>Weekly Decline</span>
                    <strong>{Math.abs(driftPrediction.slope)}%</strong>
                  </div>
                  <div className="drift-stat">
                    <span>Weeks Until Critical</span>
                    <strong className="critical-number">{driftPrediction.weeksUntilCritical}</strong>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="insights-section">
          <div className="insight-card expandable">
            <div className="insight-header" onClick={() => toggleSection('rootCause')}>
              <div className="header-left">
                <Brain size={24} />
                <h3>AI Root Cause Analysis</h3>
              </div>
              {expandedSections.rootCause ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
            </div>
            {expandedSections.rootCause && (
              <div className="insight-content">
                <div className="insight-text" dangerouslySetInnerHTML={{ __html: root_cause.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br/>') }} />
              </div>
            )}
          </div>

          <div className="insight-card expandable simulation">
            <div className="insight-header" onClick={() => toggleSection('simulation')}>
              <div className="header-left">
                <Play size={24} />
                <h3>What-If Simulation Mode</h3>
                <span className="badge">Strategic Decision Engine</span>
              </div>
              {expandedSections.simulation ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
            </div>
            {expandedSections.simulation && (
              <div className="insight-content">
                <div className="simulation-examples">
                  <p className="example-label">Try these scenarios:</p>
                  <div className="example-chips">
                    <button onClick={() => setSimulationInput('What if we launch a 40% discount to attract enterprise clients?')}>40% Discount</button>
                    <button onClick={() => setSimulationInput('What if we focus only on enterprise customers?')}>Enterprise Focus</button>
                    <button onClick={() => setSimulationInput('What if we increase pricing by 25%?')}>Price Increase</button>
                  </div>
                </div>
                <textarea
                  className="simulation-input"
                  placeholder="Example: What if we launch a 40% discount to attract enterprise clients?"
                  value={simulationInput}
                  onChange={(e) => setSimulationInput(e.target.value)}
                  rows={3}
                />
                <button className="btn-primary" onClick={runSimulation} disabled={simulationLoading}>
                  {simulationLoading ? <RefreshCw size={16} className="spinning" /> : <Play size={16} />}
                  {simulationLoading ? 'Analyzing...' : 'Run Simulation'}
                </button>
                {simulationResult && (
                  <div className="simulation-result">
                    <h4>📊 Predicted Outcome:</h4>
                    <div className="result-content" dangerouslySetInnerHTML={{ __html: simulationResult.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br/>') }} />
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="insight-card expandable">
            <div className="insight-header" onClick={() => toggleSection('trends')}>
              <div className="header-left">
                <Sparkles size={24} />
                <h3>Deep Trend Analysis</h3>
              </div>
              <button className="btn-icon" onClick={(e) => { e.stopPropagation(); requestTrendAnalysis(); }} disabled={trendLoading}>
                {trendLoading ? <RefreshCw size={16} className="spinning" /> : <Download size={16} />}
              </button>
            </div>
            {expandedSections.trends && trendAnalysis && (
              <div className="insight-content">
                <div className="trend-analysis" dangerouslySetInnerHTML={{ __html: trendAnalysis.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br/>') }} />
              </div>
            )}
          </div>
        </div>

        <div className="chart-grid">
          <div className="chart-card">
            <h3>📊 Data Volume Overview</h3>
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={[
                { metric: 'Leads', count: agent_results.marketing.total_leads },
                { metric: 'Deals', count: agent_results.sales.total_deals },
                { metric: 'Users', count: agent_results.product.total_users }
              ]}>
                <defs>
                  <linearGradient id="barGrad1" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#c084fc" />
                    <stop offset="100%" stopColor="#8b5cf6" />
                  </linearGradient>
                  <linearGradient id="barGrad2" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#4ade80" />
                    <stop offset="100%" stopColor="#10b981" />
                  </linearGradient>
                  <linearGradient id="barGrad3" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#60a5fa" />
                    <stop offset="100%" stopColor="#2563eb" />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="metric" stroke="#9ca3af" style={{ fontSize: '14px', fontWeight: 600 }} />
                <YAxis stroke="#9ca3af" />
                <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '2px solid #8b5cf6', borderRadius: '12px', boxShadow: '0 10px 30px rgba(0,0,0,0.5)' }} />
                <Bar dataKey="count" radius={[16, 16, 0, 0]}>
                  {[0, 1, 2].map((index) => (
                    <Bar key={index} dataKey="count" fill={`url(#barGrad${index + 1})`} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="chart-card">
            <h3>📊 ICP Match Distribution</h3>
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={[
                { agent: 'Marketing', score: alignment.scores.marketing },
                { agent: 'Sales', score: alignment.scores.sales },
                { agent: 'Product', score: alignment.scores.product }
              ]}>
                <defs>
                  <linearGradient id="distGrad1" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#d8b4fe" />
                    <stop offset="100%" stopColor="#7c3aed" />
                  </linearGradient>
                  <linearGradient id="distGrad2" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#6ee7b7" />
                    <stop offset="100%" stopColor="#059669" />
                  </linearGradient>
                  <linearGradient id="distGrad3" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#93c5fd" />
                    <stop offset="100%" stopColor="#1e40af" />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="agent" stroke="#9ca3af" style={{ fontSize: '14px', fontWeight: 600 }} />
                <YAxis stroke="#9ca3af" domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '2px solid #10b981', borderRadius: '12px', boxShadow: '0 10px 30px rgba(0,0,0,0.5)' }} />
                <Bar dataKey="score" radius={[16, 16, 0, 0]}>
                  {[0, 1, 2].map((index) => (
                    <Bar key={index} dataKey="score" fill={`url(#distGrad${index + 1})`} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="chart-card">
            <h3>📊 Agent Score Comparison</h3>
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={[
                { agent: 'Marketing', score: alignment.scores.marketing },
                { agent: 'Sales', score: alignment.scores.sales },
                { agent: 'Product', score: alignment.scores.product }
              ]} layout="vertical">
                <defs>
                  <linearGradient id="hBarGrad1" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#7c3aed" />
                    <stop offset="100%" stopColor="#d8b4fe" />
                  </linearGradient>
                  <linearGradient id="hBarGrad2" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#059669" />
                    <stop offset="100%" stopColor="#6ee7b7" />
                  </linearGradient>
                  <linearGradient id="hBarGrad3" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#1e40af" />
                    <stop offset="100%" stopColor="#93c5fd" />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis type="number" domain={[0, 100]} stroke="#9ca3af" />
                <YAxis type="category" dataKey="agent" stroke="#9ca3af" style={{ fontSize: '14px', fontWeight: 600 }} />
                <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '2px solid #3b82f6', borderRadius: '12px', boxShadow: '0 10px 30px rgba(0,0,0,0.5)' }} />
                <Bar dataKey="score" radius={[0, 16, 16, 0]}>
                  {[0, 1, 2].map((index) => (
                    <Bar key={index} dataKey="score" fill={`url(#hBarGrad${index + 1})`} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="chart-card">
            <h3>🎯 ICP Match by Segment</h3>
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={[
                { 
                  segment: 'Company Size',
                  Marketing: agent_results.marketing.field_scores?.company_size || 0,
                  Sales: agent_results.sales.field_scores?.company_size || 0,
                  Product: agent_results.product.field_scores?.company_size || 0
                },
                { 
                  segment: 'Industry',
                  Marketing: agent_results.marketing.field_scores?.industry || 0,
                  Sales: agent_results.sales.field_scores?.industry || 0,
                  Product: agent_results.product.field_scores?.industry || 0
                },
                { 
                  segment: 'Region',
                  Marketing: agent_results.marketing.field_scores?.region || 0,
                  Sales: agent_results.sales.field_scores?.region || 0,
                  Product: agent_results.product.field_scores?.region || 0
                }
              ]}>
                <defs>
                  <linearGradient id="segGrad1" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#e9d5ff" />
                    <stop offset="100%" stopColor="#9333ea" />
                  </linearGradient>
                  <linearGradient id="segGrad2" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#86efac" />
                    <stop offset="100%" stopColor="#16a34a" />
                  </linearGradient>
                  <linearGradient id="segGrad3" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#bfdbfe" />
                    <stop offset="100%" stopColor="#2563eb" />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="segment" stroke="#9ca3af" style={{ fontSize: '13px', fontWeight: 600 }} />
                <YAxis stroke="#9ca3af" domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '2px solid #f59e0b', borderRadius: '12px', boxShadow: '0 10px 30px rgba(0,0,0,0.5)' }} />
                <Legend wrapperStyle={{ fontSize: '14px', fontWeight: 600 }} />
                <Bar dataKey="Marketing" fill="url(#segGrad1)" radius={[12, 12, 0, 0]} />
                <Bar dataKey="Sales" fill="url(#segGrad2)" radius={[12, 12, 0, 0]} />
                <Bar dataKey="Product" fill="url(#segGrad3)" radius={[12, 12, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <Activity size={24} />
            <div>
              <p className="stat-label">Total Leads</p>
              <p className="stat-value">{agent_results.marketing.total_leads}</p>
            </div>
          </div>
          <div className="stat-card">
            <TrendingUp size={24} />
            <div>
              <p className="stat-label">Total Deals</p>
              <p className="stat-value">{agent_results.sales.total_deals}</p>
            </div>
          </div>
          <div className="stat-card">
            <Target size={24} />
            <div>
              <p className="stat-label">Total Users</p>
              <p className="stat-value">{agent_results.product.total_users}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
