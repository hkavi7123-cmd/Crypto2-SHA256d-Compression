import React from 'react';
import { Database, ShieldCheck, Cpu, AlertTriangle } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import ApiOfflineBanner from '../components/ApiOfflineBanner';

export default function ResearchPage({ researchData, apiOnline }) {
  if (!apiOnline) {
    return <ApiOfflineBanner />;
  }

  const res = researchData || {};
  const gaps = res.historical_stage_id_gaps || [];
  const legacy = res.legacy_reconciliation || {};

  return (
    <div>
      <div className="card" style={{ background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.1), rgba(99, 102, 241, 0.05))', borderColor: 'var(--border-light)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
          <Database size={22} color="var(--secondary)" />
          <h2 style={{ fontSize: '1.35rem', fontWeight: 700 }}>Project Overview & Audited Research Pipeline</h2>
        </div>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
          {res.project || 'Crypto2 — SHA-256d Computational Compression & Research Platform'}
        </p>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem', marginTop: '1.25rem' }}>
          <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Total Audited Stages</div>
            <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--secondary)', fontFamily: 'var(--font-mono)' }}>
              {res.total_stages ?? 0} Stages
            </div>
          </div>
          <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Strongest Factorization</div>
            <div style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--accent)', marginTop: '0.2rem' }}>
              {res.strongest_factorization_stage || 'N/A'}
            </div>
          </div>
          <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Strongest Primitive-Op Stage</div>
            <div style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--success)', marginTop: '0.2rem' }}>
              {res.strongest_verified_stage || 'N/A'}
            </div>
          </div>
          <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Floor Status</div>
            <div style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--warning)', marginTop: '0.2rem' }}>
              {res.exact_compression_floor_stage || 'N/A'}
            </div>
          </div>
        </div>
      </div>

      <div className="card" style={{ borderColor: 'rgba(34, 197, 94, 0.4)', background: 'linear-gradient(135deg, rgba(34, 197, 94, 0.08), transparent)' }}>
        <div className="card-header">
          <div className="card-title" style={{ color: 'var(--success)', fontSize: '1.15rem' }}>
            <ShieldCheck size={22} /> Bit-for-Bit Exactness Status
          </div>
          <StatusBadge status={res.exactness ? 'VERIFIED EXACT' : 'MISMATCH'} variant={res.exactness ? 'success' : 'danger'} />
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
          <div>
            <div style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Digest Mismatches</div>
            <div style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--success)', fontFamily: 'var(--font-mono)' }}>{res.mismatches ?? 0}</div>
          </div>
          <div>
            <div style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Modular Additions (add32)</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
              {res.add32_canonical} → {res.add32_optimized} (-{res.add32_eliminated})
            </div>
          </div>
          <div>
            <div style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>One-Time Header Setup</div>
            <div style={{ fontSize: '1.1rem', fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
              {res.header_setup_ops ?? 'N/A'} primitive ops
            </div>
          </div>
          <div>
            <div style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Exponential Scaling</div>
            <div style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--warning)' }}>
              {res.exponential_scaling_demonstrated ? 'Demonstrated' : 'NOT Demonstrated'}
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div className="card-title"><Cpu size={20} color="var(--accent)" /> Operation-Count Model Reconciliation</div>
        </div>
        <div className="table-responsive">
          <table className="custom-table">
            <thead>
              <tr>
                <th>Model</th>
                <th>Canonical</th>
                <th>Factorized (S57/61/64)</th>
                <th>Boolean-Min (S70)</th>
                <th>Reduction</th>
                <th>CCF</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Historical claimed (manual counts)</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>4,688</td>
                <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--warning)' }}>{legacy.historical_claimed_ops?.toLocaleString() ?? 'N/A'}</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>—</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>{legacy.historical_claimed_saved ?? 'N/A'} ops (overstated)</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>1.0994x (claimed)</td>
              </tr>
              <tr>
                <td>Reconciled legacy (14/word sched)</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>4,688</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>{legacy.reconciled_legacy_14_per_word_ops?.toLocaleString() ?? 'N/A'}</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>—</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>{legacy.reconciled_legacy_saved} ops ({legacy.reconciled_legacy_pct}%)</td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>{legacy.reconciled_legacy_ccf}x</td>
              </tr>
              <tr>
                <td><strong>Strict primitive 32-bit (OpCounter)</strong></td>
                <td style={{ fontFamily: 'var(--font-mono)' }}><strong>{res.canonical_work?.toLocaleString()}</strong></td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>{res.stage57_61_64_work?.toLocaleString()}</td>
                <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--success)' }}><strong>{res.stage70_work?.toLocaleString()}</strong></td>
                <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--success)' }}><strong>{res.gross_saved_per_candidate} ops ({res.compression_pct}%)</strong></td>
                <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--success)' }}><strong>{res.ccf_vs_baseline}x</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {gaps.length > 0 && (
        <div className="card">
          <div className="card-header">
            <div className="card-title"><AlertTriangle size={18} color="var(--warning)" /> Historical Stage ID Gaps Disclosed</div>
          </div>
          <div className="table-responsive">
            <table className="custom-table">
              <thead>
                <tr><th>Stage</th><th>Repository Status</th></tr>
              </thead>
              <tbody>
                {gaps.map((g) => (
                  <tr key={g.stage}>
                    <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--warning)' }}>Stage {g.stage}</td>
                    <td>{g.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
