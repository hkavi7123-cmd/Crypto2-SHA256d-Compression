import React from 'react';
import { Zap, BarChart3, Cpu, ShieldCheck, Layers, Activity } from 'lucide-react';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import ApiOfflineBanner from '../components/ApiOfflineBanner';

export default function DashboardPage({ statusData, researchData, apiOnline }) {
  if (!apiOnline) {
    return <ApiOfflineBanner />;
  }

  if (!statusData) {
    return <div className="card">Waiting for live backend status from <code>/api/status</code>...</div>;
  }

  const totalStages = statusData.total_stages ?? 0;
  const canonicalOps = statusData.canonical_baseline_ops;
  const s64Ops = statusData.stage57_61_64_ops;
  const optimizedOps = statusData.cumulative_engine_ops;
  const opsSaved = statusData.gross_ops_saved;
  const compressionPct = statusData.compression_pct;
  const ccf = statusData.engine_ccf;
  const alpha = statusData.scaling_alpha;
  const mismatches = statusData.exactness_mismatches ?? 0;
  const outcomes = statusData.stages_67_99_outcomes || {};
  const legacy = statusData.legacy_model_reconciliation || {};

  return (
    <div>
      <div className="card" style={{ background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.1), rgba(6, 182, 212, 0.05))', borderColor: 'var(--primary-glow)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.4rem' }}>
              <span className="badge badge-primary">SHA-256d Research Engine</span>
              <StatusBadge status={statusData.status} />
            </div>
            <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-main)' }}>
              Crypto2 SHA-256d Platform
            </h2>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem', marginTop: '0.25rem' }}>
              Audited Stages 1–{totalStages}: Computational Compression, Exactness Verification & Benchmarking
            </p>
          </div>

          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Primitive 32-Bit Model (OpCounter)
            </div>
            <div style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--accent)', fontFamily: 'var(--font-mono)' }}>
              {optimizedOps != null ? `${optimizedOps.toLocaleString()} ops` : 'N/A'}
            </div>
            <div style={{ fontSize: '0.75rem', color: 'var(--success)' }}>
              {compressionPct != null ? `${compressionPct.toFixed(2)}% Primitive Op Reduction` : ''}
            </div>
          </div>
        </div>
      </div>

      <div className="metrics-grid">
        <MetricCard
          title="Audited Stages"
          value={`1–${totalStages}`}
          subtitle={statusData.latest_verified_stage || ''}
          icon={Layers}
          color="var(--accent)"
        />
        <MetricCard
          title="Compression Factor (CCF)"
          value={ccf != null ? `${Number(ccf).toFixed(5)}x` : 'N/A'}
          subtitle="Stage 70 vs Canonical (primitive)"
          icon={Zap}
          color="var(--primary)"
        />
        <MetricCard
          title="Scaling Alpha (α)"
          value={alpha != null ? Number(alpha).toFixed(5) : 'N/A'}
          subtitle="Linear O(N) + O(1) setup"
          icon={BarChart3}
          color="var(--secondary)"
        />
        <MetricCard
          title="Ops Saved / Nonce"
          value={opsSaved != null ? `${opsSaved} ops` : 'N/A'}
          subtitle={`${optimizedOps?.toLocaleString() || '?'} vs ${canonicalOps?.toLocaleString() || '?'} canonical`}
          icon={Cpu}
          color="var(--success)"
        />
        <MetricCard
          title="Exactness Mismatches"
          value={mismatches}
          subtitle="Bit-for-bit vs hashlib oracle"
          icon={ShieldCheck}
          color={mismatches === 0 ? 'var(--success)' : 'var(--danger)'}
        />
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">
              <Activity size={18} color="var(--primary)" /> Stages 67–99 Live Audit Breakdown
            </div>
            <div className="card-subtitle">
              Pass / Inconclusive / Fail counts read directly from Stage 100 synthesis JSON
            </div>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
            <StatusBadge status={`PASS: ${outcomes.PASS ?? 0}`} variant="success" />
            <StatusBadge status={`INCONCLUSIVE: ${outcomes.INCONCLUSIVE ?? 0}`} variant="warning" />
            <StatusBadge status={`FAIL: ${outcomes.FAIL ?? 0}`} variant={(outcomes.FAIL ?? 0) > 0 ? 'danger' : 'primary'} />
          </div>
        </div>
        <div style={{ marginTop: '0.5rem', marginBottom: '0.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: '0.4rem', fontFamily: 'var(--font-mono)' }}>
            <span>Stage 1 (Baseline)</span>
            <span>Stage 57–64 ({s64Ops?.toLocaleString()} ops)</span>
            <span>Stage 70 ({optimizedOps?.toLocaleString()} ops)</span>
            <span>Stage {totalStages} (Audit)</span>
          </div>
          <div style={{ height: '10px', width: '100%', background: 'rgba(15, 23, 42, 0.8)', borderRadius: '5px', overflow: 'hidden', border: '1px solid var(--border-color)' }}>
            <div style={{ height: '100%', width: '100%', background: 'linear-gradient(90deg, var(--primary), var(--accent), var(--success))' }} />
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1.25rem' }}>
        <div className="card">
          <div className="card-header">
            <div className="card-title"><Zap size={18} color="var(--accent)" /> Op-Count Reconciliation</div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', paddingBottom: '0.45rem', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ color: 'var(--text-muted)' }}>Canonical (strict primitive):</span>
              <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{canonicalOps?.toLocaleString()} ops</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', paddingBottom: '0.45rem', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ color: 'var(--text-muted)' }}>Stage 57/61/64 (factorized):</span>
              <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{s64Ops?.toLocaleString()} ops</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', paddingBottom: '0.45rem', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ color: 'var(--text-muted)' }}>Stage 70 (Boolean-minimized):</span>
              <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--success)' }}>{optimizedOps?.toLocaleString()} ops</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: 'var(--text-muted)' }}>Legacy claimed / reconciled:</span>
              <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--warning)' }}>
                {legacy.historical_claimed_ops?.toLocaleString() || 'N/A'} / {legacy.reconciled_legacy_14_per_word_ops?.toLocaleString() || 'N/A'} ops
              </span>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title"><ShieldCheck size={18} color="var(--success)" /> Honesty & System Health</div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingBottom: '0.45rem', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ color: 'var(--text-muted)' }}>Bit-for-Bit Exactness:</span>
              <StatusBadge status={mismatches === 0 ? 'VERIFIED MATCH' : 'MISMATCH'} variant={mismatches === 0 ? 'success' : 'danger'} />
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingBottom: '0.45rem', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ color: 'var(--text-muted)' }}>Exponential Scaling:</span>
              <StatusBadge status={statusData.exponential_scaling_demonstrated ? 'YES' : 'NOT DEMONSTRATED'} variant="warning" />
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingBottom: '0.45rem', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ color: 'var(--text-muted)' }}>Physical Power (J/hash):</span>
              <StatusBadge status={statusData.physical_energy_measured ? 'MEASURED' : 'NOT MEASURED'} variant="warning" />
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: 'var(--text-muted)' }}>Active Mining Engine Task:</span>
              <span style={{ fontWeight: 600, color: statusData.active_mining_job ? 'var(--success)' : 'var(--text-dim)' }}>
                {statusData.active_mining_job ? 'RUNNING' : 'IDLE'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
