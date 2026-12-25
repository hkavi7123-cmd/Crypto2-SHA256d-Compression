import React, { useState, useEffect } from 'react';
import { Cpu, Play, Square, RefreshCw, CheckCircle, Activity, Zap } from 'lucide-react';
import { startMining, stopMining, getMiningStatus } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import ApiOfflineBanner from '../components/ApiOfflineBanner';

export default function MiningPage({ apiOnline }) {
  // Configuration Form State
  const [jobId, setJobId] = useState('genesis_mining_job');
  const [version, setVersion] = useState(1);
  const [prevBlockHash, setPrevBlockHash] = useState('0000000000000000000000000000000000000000000000000000000000000000');
  const [merkleRoot, setMerkleRoot] = useState('4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b');
  const [nTime, setNTime] = useState(1231006505);
  const [nBits, setNBits] = useState('0x1d00ffff');
  const [nonceStart, setNonceStart] = useState(2083236800);
  const [nonceEnd, setNonceEnd] = useState(2083237000);
  const [maxCandidates, setMaxCandidates] = useState(200);

  // Status & Telemetry State
  const [telemetry, setTelemetry] = useState(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);

  // Poll mining status
  const fetchMiningStatus = async () => {
    try {
      const data = await getMiningStatus();
      setTelemetry(data);
    } catch (err) {
      console.error('Failed to fetch mining status:', err);
    }
  };

  useEffect(() => {
    fetchMiningStatus();
    // Poll every 1.5s
    const interval = setInterval(fetchMiningStatus, 1500);
    return () => clearInterval(interval);
  }, []);

  const handleStart = async (e) => {
    e.preventDefault();
    setActionLoading(true);
    setErrorMsg(null);

    try {
      const parsedNBits = typeof nBits === 'string' && nBits.startsWith('0x') 
        ? parseInt(nBits, 16) 
        : parseInt(nBits);

      await startMining({
        job_id: jobId,
        version: Number(version),
        prev_block_hash: prevBlockHash.trim(),
        merkle_root: merkleRoot.trim(),
        nTime: Number(nTime),
        nBits: parsedNBits,
        nonce_start: Number(nonceStart),
        nonce_end: Number(nonceEnd),
        max_candidates: Number(maxCandidates),
      });

      await fetchMiningStatus();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleStop = async () => {
    setActionLoading(true);
    try {
      await stopMining();
      await fetchMiningStatus();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  if (!apiOnline) {
    return <ApiOfflineBanner />;
  }

  const isMiningActive = telemetry?.is_active || false;

  return (
    <div>
      {/* Header Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, rgba(6, 182, 212, 0.1), rgba(99, 102, 241, 0.05))' }}>
        <div className="card-header">
          <div>
            <div className="card-title">
              <Cpu size={22} color="var(--accent)" /> Offline Bitcoin Mining Control Dashboard
            </div>
            <div className="card-subtitle">
              Deterministic candidate nonce scanner leveraging the Stage 1–100 Audited Engine
            </div>
          </div>
          <StatusBadge
            status={isMiningActive ? 'MINING ACTIVE' : 'MINING IDLE'}
            variant={isMiningActive ? 'success' : 'warning'}
          />
        </div>
      </div>

      {errorMsg && (
        <div className="alert-banner" style={{ marginBottom: '1.25rem' }}>
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Two Column Layout: Config Form vs Telemetry */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '1.5rem' }}>
        {/* Mining Configuration Form */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">Mining Configuration Form</div>
          </div>

          <form onSubmit={handleStart}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <div className="form-group">
                <label className="form-label">Job ID</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={jobId} 
                  onChange={(e) => setJobId(e.target.value)} 
                  required 
                />
              </div>

              <div className="form-group">
                <label className="form-label">Version</label>
                <input 
                  type="number" 
                  className="form-input" 
                  value={version} 
                  onChange={(e) => setVersion(e.target.value)} 
                  required 
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Previous Block Hash (64 hex characters)</label>
              <input 
                type="text" 
                className="form-input" 
                value={prevBlockHash} 
                onChange={(e) => setPrevBlockHash(e.target.value)} 
                required 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Merkle Root (64 hex characters)</label>
              <input 
                type="text" 
                className="form-input" 
                value={merkleRoot} 
                onChange={(e) => setMerkleRoot(e.target.value)} 
                required 
              />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <div className="form-group">
                <label className="form-label">nTime (Timestamp)</label>
                <input 
                  type="number" 
                  className="form-input" 
                  value={nTime} 
                  onChange={(e) => setNTime(e.target.value)} 
                  required 
                />
              </div>

              <div className="form-group">
                <label className="form-label">nBits (Target Bits)</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={nBits} 
                  onChange={(e) => setNBits(e.target.value)} 
                  required 
                />
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.75rem' }}>
              <div className="form-group">
                <label className="form-label">Nonce Start</label>
                <input 
                  type="number" 
                  className="form-input" 
                  value={nonceStart} 
                  onChange={(e) => setNonceStart(e.target.value)} 
                  required 
                />
              </div>

              <div className="form-group">
                <label className="form-label">Nonce End</label>
                <input 
                  type="number" 
                  className="form-input" 
                  value={nonceEnd} 
                  onChange={(e) => setNonceEnd(e.target.value)} 
                  required 
                />
              </div>

              <div className="form-group">
                <label className="form-label">Max Candidates</label>
                <input 
                  type="number" 
                  className="form-input" 
                  value={maxCandidates} 
                  onChange={(e) => setMaxCandidates(e.target.value)} 
                  required 
                />
              </div>
            </div>

            <div style={{ display: 'flex', gap: '1rem', marginTop: '1rem' }}>
              <button 
                type="submit" 
                className="btn btn-primary" 
                style={{ flex: 1 }} 
                disabled={isMiningActive || actionLoading}
              >
                <Play size={16} /> START MINING
              </button>

              <button 
                type="button" 
                className="btn btn-danger" 
                style={{ flex: 1 }} 
                onClick={handleStop}
                disabled={!isMiningActive || actionLoading}
              >
                <Square size={16} /> STOP MINING
              </button>
            </div>
          </form>
        </div>

        {/* Live Mining Status Telemetry */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <Activity size={20} color="var(--success)" className={isMiningActive ? 'animate-spin' : ''} /> Live Telemetry
            </div>
            {isMiningActive && (
              <span className="badge badge-success" style={{ display: 'flex', gap: '0.35rem' }}>
                <span className="status-dot online"></span> SCANNING NONCES
              </span>
            )}
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div style={{ background: 'rgba(15, 23, 42, 0.8)', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Status Message</div>
              <div style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-main)', marginTop: '0.2rem' }}>
                {telemetry?.status_message || 'Idle — Ready for job dispatch'}
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <div style={{ background: 'var(--bg-card-hover)', padding: '1rem', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Candidates Scanned</div>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--accent)' }}>
                  {telemetry?.candidates_scanned || 0}
                </div>
              </div>

              <div style={{ background: 'var(--bg-card-hover)', padding: '1rem', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Throughput</div>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--success)' }}>
                  {telemetry?.throughput_cps != null ? Number(telemetry.throughput_cps).toFixed(0) : '0'} / s
                </div>
              </div>

              <div style={{ background: 'var(--bg-card-hover)', padding: '1rem', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Elapsed Time</div>
                <div style={{ fontSize: '1.3rem', fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
                  {telemetry?.elapsed_seconds != null ? Number(telemetry.elapsed_seconds).toFixed(3) : '0.000'} s
                </div>
              </div>

              <div style={{ background: 'var(--bg-card-hover)', padding: '1rem', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Winning Nonce</div>
                <div style={{ fontSize: '1.3rem', fontWeight: 700, fontFamily: 'var(--font-mono)', color: telemetry?.winning_nonce ? 'var(--success)' : 'var(--text-dim)' }}>
                  {telemetry?.winning_nonce != null ? telemetry.winning_nonce : 'None'}
                </div>
              </div>
            </div>

            {/* Valid Blocks List */}
            {telemetry?.valid_blocks && telemetry.valid_blocks.length > 0 && (
              <div style={{ marginTop: '0.5rem' }}>
                <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--success)', marginBottom: '0.5rem' }}>
                  Valid Block Solution Found!
                </div>
                {telemetry.valid_blocks.map((blk, idx) => (
                  <div key={idx} style={{ background: 'rgba(34, 197, 94, 0.1)', border: '1px solid rgba(34, 197, 94, 0.3)', padding: '0.75rem', borderRadius: 'var(--radius-sm)', fontSize: '0.8rem', fontFamily: 'var(--font-mono)' }}>
                    <div>Nonce: <strong style={{ color: 'var(--text-main)' }}>{blk.nonce}</strong></div>
                    <div style={{ wordBreak: 'break-all', marginTop: '0.2rem' }}>Hash: {blk.hash_bytes || blk.hash_hex}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
