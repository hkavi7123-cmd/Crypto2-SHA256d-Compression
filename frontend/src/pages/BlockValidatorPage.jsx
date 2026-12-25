import React, { useState } from 'react';
import { ShieldCheck, Code, Layers, CheckCircle, AlertTriangle, XCircle } from 'lucide-react';
import { validateBlock } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import ApiOfflineBanner from '../components/ApiOfflineBanner';

export default function BlockValidatorPage({ apiOnline }) {
  const [inputMode, setInputMode] = useState('hex'); // 'hex' or 'fields'

  // Header Hex Mode State
  const [headerHex, setHeaderHex] = useState(
    '0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c'
  );

  // Individual Fields Mode State
  const [version, setVersion] = useState(1);
  const [prevBlockHash, setPrevBlockHash] = useState('0000000000000000000000000000000000000000000000000000000000000000');
  const [merkleRoot, setMerkleRoot] = useState('4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b');
  const [nTime, setNTime] = useState(1231006505);
  const [nBits, setNBits] = useState('0x1d00ffff');
  const [nonce, setNonce] = useState(2083236893);

  // Output & Loading State
  const [validating, setValidating] = useState(false);
  const [validationOutput, setValidationOutput] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const handleValidate = async (e) => {
    e.preventDefault();
    setValidating(true);
    setErrorMsg(null);
    setValidationOutput(null);

    try {
      let payload = {};
      if (inputMode === 'hex') {
        const cleanedHex = headerHex.trim();
        if (cleanedHex.length !== 160) {
          throw new Error(`80-byte header hex must be exactly 160 characters long (currently ${cleanedHex.length} chars).`);
        }
        payload = { header_hex: cleanedHex };
      } else {
        const parsedNBits = typeof nBits === 'string' && nBits.startsWith('0x') 
          ? parseInt(nBits, 16) 
          : parseInt(nBits);

        payload = {
          version: Number(version),
          prev_block_hash: prevBlockHash.trim(),
          merkle_root: merkleRoot.trim(),
          nTime: Number(nTime),
          nBits: parsedNBits,
          nonce: Number(nonce),
        };
      }

      const res = await validateBlock(payload);
      setValidationOutput(res);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setValidating(false);
    }
  };

  if (!apiOnline) {
    return <ApiOfflineBanner />;
  }

  const isValidBlock = validationOutput?.is_valid_block || false;

  return (
    <div>
      {/* Header Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.1), rgba(6, 182, 212, 0.05))' }}>
        <div className="card-header">
          <div>
            <div className="card-title">
              <ShieldCheck size={22} color="var(--primary)" /> 80-Byte Bitcoin Block Header Validator
            </div>
            <div className="card-subtitle">
              Calculates target thresholds and computes exact SHA-256d double-hashes using the Stage 1–100 Audited Engine
            </div>
          </div>
          <StatusBadge status="CANONICAL ORACLE READY" variant="primary" />
        </div>
      </div>

      {errorMsg && (
        <div className="alert-banner" style={{ marginBottom: '1.25rem' }}>
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Input Mode Selector & Form */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">Validation Input Configuration</div>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button
              className={`btn ${inputMode === 'hex' ? 'btn-primary' : 'btn-outline'}`}
              style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }}
              onClick={() => setInputMode('hex')}
            >
              <Code size={14} /> Mode 1: 80-Byte Hex
            </button>
            <button
              className={`btn ${inputMode === 'fields' ? 'btn-primary' : 'btn-outline'}`}
              style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }}
              onClick={() => setInputMode('fields')}
            >
              <Layers size={14} /> Mode 2: Header Fields
            </button>
          </div>
        </div>

        <form onSubmit={handleValidate}>
          {inputMode === 'hex' ? (
            <div className="form-group">
              <label className="form-label">80-Byte Header Hex String (Exactly 160 Hex Characters)</label>
              <textarea
                className="form-input"
                rows={4}
                value={headerHex}
                onChange={(e) => setHeaderHex(e.target.value)}
                placeholder="Enter 160-character hexadecimal block header..."
                required
              />
            </div>
          ) : (
            <div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">Version</label>
                  <input type="number" className="form-input" value={version} onChange={(e) => setVersion(e.target.value)} required />
                </div>
                <div className="form-group">
                  <label className="form-label">Nonce</label>
                  <input type="number" className="form-input" value={nonce} onChange={(e) => setNonce(e.target.value)} required />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Previous Block Hash (64 hex characters)</label>
                <input type="text" className="form-input" value={prevBlockHash} onChange={(e) => setPrevBlockHash(e.target.value)} required />
              </div>

              <div className="form-group">
                <label className="form-label">Merkle Root (64 hex characters)</label>
                <input type="text" className="form-input" value={merkleRoot} onChange={(e) => setMerkleRoot(e.target.value)} required />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">nTime (Timestamp)</label>
                  <input type="number" className="form-input" value={nTime} onChange={(e) => setNTime(e.target.value)} required />
                </div>
                <div className="form-group">
                  <label className="form-label">nBits (Target Bits)</label>
                  <input type="text" className="form-input" value={nBits} onChange={(e) => setNBits(e.target.value)} required />
                </div>
              </div>
            </div>
          )}

          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '0.5rem' }} disabled={validating}>
            <ShieldCheck size={18} /> {validating ? 'Validating Block Header...' : 'VALIDATE BLOCK HEADER'}
          </button>
        </form>
      </div>

      {/* Validation Output Response Card */}
      {validationOutput && (
        <div 
          className="card" 
          style={{ 
            borderColor: isValidBlock ? 'var(--success-glow)' : 'var(--warning-glow)', 
            background: isValidBlock ? 'linear-gradient(135deg, rgba(34, 197, 94, 0.08), transparent)' : 'linear-gradient(135deg, rgba(245, 158, 11, 0.05), transparent)' 
          }}
        >
          <div className="card-header">
            <div className="card-title">
              {isValidBlock ? (
                <CheckCircle size={22} color="var(--success)" />
              ) : (
                <AlertTriangle size={22} color="var(--warning)" />
              )}
              Validation Result Output
            </div>
            <StatusBadge 
              status={validationOutput.classification || 'VALIDATED'} 
              variant={isValidBlock ? 'success' : 'warning'} 
            />
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem', fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
            <div style={{ background: 'rgba(15, 23, 42, 0.8)', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
              <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Calculated Block Hash:</div>
              <div style={{ color: 'var(--accent)', fontWeight: 700, wordBreak: 'break-all', marginTop: '0.2rem' }}>
                {validationOutput.calculated_hash_hex}
              </div>
            </div>

            <div style={{ background: 'rgba(15, 23, 42, 0.8)', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
              <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Canonical Reference Oracle Hash:</div>
              <div style={{ color: 'var(--text-main)', fontWeight: 600, wordBreak: 'break-all', marginTop: '0.2rem' }}>
                {validationOutput.canonical_hash_hex}
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
              <div style={{ background: 'var(--bg-card-hover)', padding: '0.75rem', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Canonical Match:</div>
                <div style={{ color: validationOutput.is_canonical_matched ? 'var(--success)' : 'var(--danger)', fontWeight: 700, marginTop: '0.2rem' }}>
                  {validationOutput.is_canonical_matched ? 'TRUE (100% Match)' : 'FALSE'}
                </div>
              </div>

              <div style={{ background: 'var(--bg-card-hover)', padding: '0.75rem', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Classification:</div>
                <div style={{ color: isValidBlock ? 'var(--success)' : 'var(--warning)', fontWeight: 700, marginTop: '0.2rem' }}>
                  {validationOutput.classification}
                </div>
              </div>

              <div style={{ background: 'var(--bg-card-hover)', padding: '0.75rem', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Valid Block Solution:</div>
                <div style={{ color: isValidBlock ? 'var(--success)' : 'var(--text-dim)', fontWeight: 700, marginTop: '0.2rem' }}>
                  {isValidBlock ? 'YES' : 'NO'}
                </div>
              </div>
            </div>

            <div style={{ background: 'rgba(15, 23, 42, 0.8)', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
              <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Target Integer Hex:</div>
              <div style={{ color: 'var(--secondary)', fontWeight: 600, wordBreak: 'break-all', marginTop: '0.2rem' }}>
                {validationOutput.target_hex}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
