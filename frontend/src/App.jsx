import React, { useState, useEffect, useCallback } from 'react';
import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import TopNavbar from './components/TopNavbar';
import LoadingSpinner from './components/LoadingSpinner';

import DashboardPage from './pages/DashboardPage';
import ResearchPage from './pages/ResearchPage';
import StagesPage from './pages/StagesPage';
import BenchmarkPage from './pages/BenchmarkPage';
import MiningPage from './pages/MiningPage';
import BlockValidatorPage from './pages/BlockValidatorPage';
import ResultsPage from './pages/ResultsPage';
import NotFoundPage from './pages/NotFoundPage';

import { 
  checkHealth, 
  getStatus, 
  getResearch, 
  getStages, 
  getBenchmark, 
  getResults 
} from './services/api';

// Route title mapping
const PAGE_TITLES = {
  '/': { title: 'Platform Overview & Status', subtitle: 'Crypto2 SHA-256d Computational Compression & Acceleration' },
  '/research': { title: 'Research Telemetry & Overview', subtitle: 'Stage 1 through Stage 100 Computational Compression Findings' },
  '/stages': { title: 'Stage Progression Ledger', subtitle: 'Stage-by-Stage Arithmetic Evaluation & Status Ledger' },
  '/benchmark': { title: 'Performance Benchmark', subtitle: 'Canonical Oracle Reference vs Stage 1–100 Cumulative Engine' },
  '/mining': { title: 'Offline Mining Engine', subtitle: 'Deterministic Nonce Scanner with Live Telemetry' },
  '/validator': { title: '80-Byte Block Validator', subtitle: 'Interactive Bitcoin Header & Target Verification Tool' },
  '/results': { title: 'Results & Execution Dataset', subtitle: 'Complete JSON Telemetry and Benchmark Explorer' },
};

function AppContent() {
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [isMobileOpen, setIsMobileOpen] = useState(false);

  // API State
  const [apiOnline, setApiOnline] = useState(true);
  const [statusData, setStatusData] = useState(null);
  const [researchData, setResearchData] = useState(null);
  const [stagesData, setStagesData] = useState(null);
  const [benchmarkData, setBenchmarkData] = useState(null);
  const [resultsData, setResultsData] = useState(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // Fetch initial API data
  const loadData = useCallback(async (isManualRefresh = false) => {
    if (isManualRefresh) setRefreshing(true);
    try {
      // Health check first
      await checkHealth();
      setApiOnline(true);

      const [statusRes, researchRes, stagesRes, benchRes, resultsRes] = await Promise.all([
        getStatus().catch(() => null),
        getResearch().catch(() => null),
        getStages().catch(() => null),
        getBenchmark().catch(() => null),
        getResults().catch(() => null),
      ]);

      if (statusRes) setStatusData(statusRes);
      if (researchRes) setResearchData(researchRes);
      if (stagesRes) setStagesData(stagesRes);
      if (benchRes) setBenchmarkData(benchRes);
      if (resultsRes) setResultsData(resultsRes);
    } catch (err) {
      console.warn('API health check or data fetch failed:', err);
      setApiOnline(false);
    } finally {
      setLoading(false);
      if (isManualRefresh) setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
    // Background polling for health status every 10s
    const interval = setInterval(() => {
      checkHealth()
        .then(() => setApiOnline(true))
        .catch(() => setApiOnline(false));
    }, 10000);
    return () => clearInterval(interval);
  }, [loadData]);

  const currentPage = PAGE_TITLES[location.pathname] || {
    title: 'Crypto2 Platform',
    subtitle: 'SHA-256d Computational Compression & Acceleration',
  };

  if (loading) {
    return (
      <div style={{ background: 'var(--bg-main)', height: '100vh', width: '100vw', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <LoadingSpinner text="Connecting to Crypto2 FastAPI Backend..." />
      </div>
    );
  }

  return (
    <div className="app-container">
      <Sidebar
        collapsed={collapsed}
        setCollapsed={setCollapsed}
        isMobileOpen={isMobileOpen}
        setIsMobileOpen={setIsMobileOpen}
        apiOnline={apiOnline}
      />

      <TopNavbar
        pageTitle={currentPage.title}
        pageSubtitle={currentPage.subtitle}
        collapsed={collapsed}
        setCollapsed={setCollapsed}
        setIsMobileOpen={setIsMobileOpen}
        apiOnline={apiOnline}
        onRefresh={() => loadData(true)}
        refreshing={refreshing}
      />

      <main className={`main-viewport ${collapsed ? 'expanded' : ''}`}>
        <Routes>
          <Route 
            path="/" 
            element={<DashboardPage statusData={statusData} researchData={researchData} apiOnline={apiOnline} />} 
          />
          <Route 
            path="/research" 
            element={<ResearchPage researchData={researchData} apiOnline={apiOnline} />} 
          />
          <Route 
            path="/stages" 
            element={<StagesPage stagesData={stagesData} apiOnline={apiOnline} />} 
          />
          <Route 
            path="/benchmark" 
            element={<BenchmarkPage benchmarkData={benchmarkData} apiOnline={apiOnline} />} 
          />
          <Route 
            path="/mining" 
            element={<MiningPage apiOnline={apiOnline} />} 
          />
          <Route 
            path="/validator" 
            element={<BlockValidatorPage apiOnline={apiOnline} />} 
          />
          <Route 
            path="/results" 
            element={<ResultsPage resultsData={resultsData} apiOnline={apiOnline} />} 
          />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <Router>
      <AppContent />
    </Router>
  );
}
