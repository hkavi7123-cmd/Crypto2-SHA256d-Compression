import React from 'react';
import { Layers } from 'lucide-react';
import StageTable from '../components/StageTable';
import StatusBadge from '../components/StatusBadge';
import ApiOfflineBanner from '../components/ApiOfflineBanner';

export default function StagesPage({ stagesData, apiOnline }) {
  if (!apiOnline) {
    return <ApiOfflineBanner />;
  }

  const stagesList = stagesData?.stages || [];
  const counts = stagesData?.outcome_counts || {};

  return (
    <div>
      <div className="card" style={{ background: 'linear-gradient(135deg, rgba(6, 182, 212, 0.1), transparent)' }}>
        <div className="card-header">
          <div>
            <div className="card-title">
              <Layers size={22} color="var(--accent)" /> Stage Explorer (Stage 1 – Stage {stagesData?.total_stages || stagesList.length})
            </div>
            <div className="card-subtitle">
              Audited stage-by-stage outcomes with exact primitive 32-bit operation accounting
            </div>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
            <StatusBadge status={`PASS: ${counts.PASS ?? 0}`} variant="success" />
            <StatusBadge status={`INCONCLUSIVE: ${counts.INCONCLUSIVE ?? 0}`} variant="warning" />
            <StatusBadge status={`FAIL: ${counts.FAIL ?? 0}`} variant={(counts.FAIL ?? 0) > 0 ? 'danger' : 'primary'} />
          </div>
        </div>
      </div>

      <div className="card">
        <StageTable stages={stagesList} />
      </div>
    </div>
  );
}
