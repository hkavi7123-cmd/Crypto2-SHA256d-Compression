import React, { useState, useMemo } from 'react';
import { Search, Layers } from 'lucide-react';
import StatusBadge from './StatusBadge';

export default function StageTable({ stages = [] }) {
  const [filterMode, setFilterMode] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  const filteredStages = useMemo(() => {
    return stages.filter((st) => {
      const outcomeUpper = String(st.outcome || '').toUpperCase();
      const statusUpper = String(st.status || '').toUpperCase();
      if (filterMode === 'PASS' && outcomeUpper !== 'PASS') return false;
      if (filterMode === 'INCONCLUSIVE' && outcomeUpper !== 'INCONCLUSIVE') return false;
      if (filterMode === 'FAIL' && outcomeUpper !== 'FAIL') return false;
      if (filterMode === 'FALSIFIED' && !statusUpper.includes('FALSIFIED')) return false;
      if (filterMode === 'HARDWARE' && !statusUpper.includes('HARDWARE')) return false;

      if (searchQuery.trim() !== '') {
        const query = searchQuery.toLowerCase();
        const stageMatch = String(st.stage || '').toLowerCase().includes(query);
        const nameMatch = String(st.name || '').toLowerCase().includes(query);
        const statusMatch = String(st.status || '').toLowerCase().includes(query);
        return stageMatch || nameMatch || statusMatch;
      }
      return true;
    });
  }, [stages, filterMode, searchQuery]);

  return (
    <div>
      <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
          {['ALL', 'PASS', 'INCONCLUSIVE', 'FAIL', 'FALSIFIED', 'HARDWARE'].map((mode) => (
            <button
              key={mode}
              className={`btn ${filterMode === mode ? 'btn-primary' : 'btn-outline'}`}
              style={{ padding: '0.35rem 0.75rem', fontSize: '0.78rem' }}
              onClick={() => setFilterMode(mode)}
            >
              {mode === 'ALL' && <Layers size={13} />}
              {mode}
            </button>
          ))}
        </div>

        <div style={{ position: 'relative', width: '260px' }}>
          <Search size={16} style={{ position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-dim)' }} />
          <input
            type="text"
            className="form-input"
            placeholder="Search stage, area, or status..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{ paddingLeft: '2.3rem', fontSize: '0.825rem' }}
          />
        </div>
      </div>

      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.75rem' }}>
        Showing {filteredStages.length} of {stages.length} stages
      </div>

      <div className="table-responsive">
        <table className="custom-table">
          <thead>
            <tr>
              <th>Stage</th>
              <th>Research Area</th>
              <th>Candidate Ops (Primitive)</th>
              <th>Ops Saved</th>
              <th>Outcome</th>
              <th>Detail Status</th>
            </tr>
          </thead>
          <tbody>
            {filteredStages.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                  No research stages match the selected filter.
                </td>
              </tr>
            ) : (
              filteredStages.map((st, i) => (
                <tr key={st.stage_number || i}>
                  <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent)', fontWeight: 600, whiteSpace: 'nowrap' }}>
                    {st.stage}
                  </td>
                  <td style={{ fontWeight: 500 }}>{st.name}</td>
                  <td style={{ fontFamily: 'var(--font-mono)', whiteSpace: 'nowrap' }}>
                    {st.candidate_ops != null ? `${Number(st.candidate_ops).toLocaleString()} ops` : 'N/A'}
                  </td>
                  <td style={{ fontFamily: 'var(--font-mono)', color: st.ops_saved > 0 ? 'var(--success)' : 'var(--text-dim)', whiteSpace: 'nowrap' }}>
                    {st.ops_saved > 0 ? `-${st.ops_saved} ops` : '0 ops'}
                  </td>
                  <td>
                    <StatusBadge status={st.outcome || 'INCONCLUSIVE'} />
                  </td>
                  <td>
                    <StatusBadge status={st.status || 'UNKNOWN'} />
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
