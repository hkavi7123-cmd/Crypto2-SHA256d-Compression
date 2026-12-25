import React from 'react';
import { Database, Code } from 'lucide-react';
import JsonViewer from '../components/JsonViewer';
import ApiOfflineBanner from '../components/ApiOfflineBanner';

export default function ResultsPage({ resultsData, apiOnline }) {
  if (!apiOnline) {
    return <ApiOfflineBanner />;
  }

  return (
    <div>
      <div className="card" style={{ background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.1), rgba(139, 92, 246, 0.05))' }}>
        <div className="card-header">
          <div>
            <div className="card-title">
              <Database size={22} color="var(--primary)" /> Complete Execution Dataset & Telemetry
            </div>
            <div className="card-subtitle">
              Raw research outputs, operation ledgers, and benchmark metrics returned by GET /api/results
            </div>
          </div>
          <span className="badge badge-primary">JSON Explorer</span>
        </div>
      </div>

      <div className="card">
        <JsonViewer data={resultsData} />
      </div>
    </div>
  );
}
