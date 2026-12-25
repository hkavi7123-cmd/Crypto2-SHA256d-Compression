import React from 'react';
import { BarChart3, Cpu, Zap } from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LineChart,
  Line,
  CartesianGrid,
} from 'recharts';
import StatusBadge from '../components/StatusBadge';
import ApiOfflineBanner from '../components/ApiOfflineBanner';

export default function BenchmarkPage({ benchmarkData, apiOnline }) {
  if (!apiOnline) {
    return <ApiOfflineBanner />;
  }

  if (!benchmarkData) {
    return <div className="card">Waiting for live benchmark data from <code>/api/benchmark</code>...</div>;
  }

  const canonical = benchmarkData.canonical_miner || {};
  const s64 = benchmarkData.factorized_miner_s64 || {};
  const cumulative = benchmarkData.cumulative_miner || {};
  const batchData = benchmarkData.vectorized_batch_benchmarks || [];
  const mcData = benchmarkData.multicore_scaling || [];
  const crossover = benchmarkData.vector_vs_scalar_crossover || [];

  const opsChartData = [
    { name: 'Canonical FIPS 180-4', ops: canonical.candidate_ops, fill: '#6366F1' },
    { name: 'Stage 57/61/64 Factorized', ops: s64.candidate_ops, fill: '#06B6D4' },
    { name: 'Stage 70 Boolean-Min', ops: cumulative.candidate_ops, fill: '#22C55E' },
  ].filter((d) => d.ops != null);

  return (
    <div>
      <div className="card" style={{ background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.1), rgba(34, 197, 94, 0.05))' }}>
        <div className="card-header">
          <div>
            <div className="card-title"><BarChart3 size={22} color="var(--primary)" /> Live Artifact-Backed Benchmarks</div>
            <div className="card-subtitle">{benchmarkData.op_model}</div>
          </div>
          <StatusBadge status={`Power: ${String(benchmarkData.energy_telemetry_status || 'NOT MEASURED').slice(0, 26)}`} variant="warning" />
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.25rem', marginBottom: '1.5rem' }}>
        <div className="card">
          <div className="card-title" style={{ color: 'var(--primary)', marginBottom: '0.75rem' }}><Cpu size={18} /> {canonical.name}</div>
          <div style={{ fontFamily: 'var(--font-mono)', fontSize: '1.35rem', fontWeight: 700 }}>{canonical.candidate_ops?.toLocaleString()} ops</div>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.82rem', marginTop: '0.25rem' }}>add32: {canonical.add32_ops?.toLocaleString()} ops | 1.0000x</div>
        </div>
        <div className="card">
          <div className="card-title" style={{ color: 'var(--accent)', marginBottom: '0.75rem' }}><Zap size={18} /> {s64.name}</div>
          <div style={{ fontFamily: 'var(--font-mono)', fontSize: '1.35rem', fontWeight: 700 }}>{s64.candidate_ops?.toLocaleString()} ops</div>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.82rem', marginTop: '0.25rem' }}>-{s64.gross_ops_saved} ops ({s64.compression_pct}%) | {s64.ccf}x</div>
        </div>
        <div className="card" style={{ borderColor: 'rgba(34, 197, 94, 0.4)' }}>
          <div className="card-title" style={{ color: 'var(--success)', marginBottom: '0.75rem' }}><Zap size={18} /> {cumulative.name}</div>
          <div style={{ fontFamily: 'var(--font-mono)', fontSize: '1.35rem', fontWeight: 800, color: 'var(--success)' }}>{cumulative.candidate_ops?.toLocaleString()} ops</div>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.82rem', marginTop: '0.25rem' }}>-{cumulative.gross_ops_saved} ops ({cumulative.compression_pct}%) | {cumulative.ccf}x | add32: {cumulative.add32_ops}</div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1.25rem', marginBottom: '1.5rem' }}>
        <div className="card">
          <div className="card-header"><div className="card-title">Primitive Ops per Candidate</div></div>
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={opsChartData} margin={{ top: 16, right: 20, left: 10, bottom: 20 }}>
                <XAxis dataKey="name" stroke="var(--text-muted)" tick={{ fill: 'var(--text-main)', fontSize: 11 }} />
                <YAxis stroke="var(--text-muted)" domain={[0, 5000]} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-light)', borderRadius: '8px' }} />
                <Bar dataKey="ops" radius={[6, 6, 0, 0]}>
                  {opsChartData.map((entry, idx) => <Cell key={idx} fill={entry.fill} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {batchData.length > 0 && (
          <div className="card">
            <div className="card-header"><div className="card-title">Vectorized Batch Throughput (Stage 87, H/s)</div></div>
            <div style={{ width: '100%', height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={batchData} margin={{ top: 16, right: 20, left: 10, bottom: 20 }}>
                  <CartesianGrid stroke="var(--border-color)" strokeDasharray="3 3" />
                  <XAxis dataKey="batch_size" stroke="var(--text-muted)" tick={{ fill: 'var(--text-main)', fontSize: 11 }} />
                  <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-light)', borderRadius: '8px' }} />
                  <Line type="monotone" dataKey="throughput_hps" stroke="#06B6D4" strokeWidth={2} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>

      {mcData.length > 0 && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <div className="card-header"><div className="card-title">Multicore Thread Scaling (Stage 88)</div></div>
          <div className="table-responsive">
            <table className="custom-table">
              <thead><tr><th>Workers</th><th>Elapsed (s)</th><th>Throughput (H/s)</th><th>Speedup vs 1T</th><th>Efficiency</th></tr></thead>
              <tbody>
                {mcData.map((r) => (
                  <tr key={r.workers}>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{r.workers}T</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{r.elapsed_sec}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{Number(r.throughput_hps).toLocaleString()}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{r.speedup_vs_1_worker}x</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{(r.parallel_efficiency * 100).toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {crossover.length > 0 && (
        <div className="card">
          <div className="card-header"><div className="card-title">Scalar vs Vectorized Crossover (Stage 89)</div></div>
          <div className="table-responsive">
            <table className="custom-table">
              <thead><tr><th>Batch Size</th><th>Scalar (ms)</th><th>Vectorized (ms)</th><th>Speedup</th><th>Winner</th></tr></thead>
              <tbody>
                {crossover.map((r) => (
                  <tr key={r.batch_size}>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{r.batch_size}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{r.scalar_mean_ms}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{r.vector_mean_ms}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>{r.vector_speedup_vs_scalar}x</td>
                    <td><StatusBadge status={r.winner} variant={r.winner === 'VECTOR' ? 'success' : 'primary'} /></td>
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
