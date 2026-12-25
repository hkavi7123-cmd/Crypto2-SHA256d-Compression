import React, { useState } from 'react';
import { Copy, Download, Code, Table, Check, Search, ChevronRight, ChevronDown } from 'lucide-react';

export default function JsonViewer({ data }) {
  const [viewMode, setViewMode] = useState('json'); // 'json' or 'table'
  const [searchQuery, setSearchQuery] = useState('');
  const [copied, setCopied] = useState(false);
  const [collapsedKeys, setCollapsedKeys] = useState({});

  if (!data) {
    return <div style={{ color: 'var(--text-muted)' }}>No execution results dataset available.</div>;
  }

  const jsonString = JSON.stringify(data, null, 2);

  const handleCopy = () => {
    navigator.clipboard.writeText(jsonString);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    const blob = new Blob([jsonString], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `crypto2_execution_results_${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const toggleCollapse = (key) => {
    setCollapsedKeys((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  // Render collapsible JSON node
  const renderJsonTree = (obj, keyPath = 'root') => {
    if (obj === null || obj === undefined) {
      return <span style={{ color: 'var(--text-dim)' }}>null</span>;
    }

    if (typeof obj !== 'object') {
      if (typeof obj === 'string') return <span style={{ color: '#A5F3FC' }}>"{obj}"</span>;
      if (typeof obj === 'number') return <span style={{ color: '#FDE047' }}>{obj}</span>;
      if (typeof obj === 'boolean') return <span style={{ color: '#F472B6' }}>{String(obj)}</span>;
      return String(obj);
    }

    const isArray = Array.isArray(obj);
    const keys = Object.keys(obj);
    const isCollapsed = collapsedKeys[keyPath];

    return (
      <div style={{ marginLeft: keyPath === 'root' ? 0 : '1.25rem', fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
        <div 
          style={{ cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: '0.25rem', color: 'var(--text-muted)' }}
          onClick={() => toggleCollapse(keyPath)}
        >
          {isCollapsed ? <ChevronRight size={14} /> : <ChevronDown size={14} />}
          <span style={{ color: 'var(--accent)', fontWeight: 600 }}>{isArray ? `Array[${keys.length}]` : `Object{${keys.length}}`}</span>
        </div>

        {!isCollapsed && (
          <div style={{ borderLeft: '1px solid var(--border-color)', paddingLeft: '0.5rem', marginTop: '0.25rem' }}>
            {keys.map((k) => {
              const currentPath = `${keyPath}.${k}`;
              const val = obj[k];

              if (searchQuery.trim() !== '' && !k.toLowerCase().includes(searchQuery.toLowerCase()) && typeof val !== 'object') {
                return null;
              }

              return (
                <div key={k} style={{ margin: '0.2rem 0' }}>
                  <span style={{ color: 'var(--primary)', fontWeight: 500 }}>"{k}"</span>: {' '}
                  {typeof val === 'object' && val !== null ? renderJsonTree(val, currentPath) : (
                    typeof val === 'string' ? <span style={{ color: '#A5F3FC' }}>"{val}"</span> :
                    typeof val === 'number' ? <span style={{ color: '#FDE047' }}>{val}</span> :
                    typeof val === 'boolean' ? <span style={{ color: '#F472B6' }}>{String(val)}</span> :
                    String(val)
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    );
  };

  return (
    <div>
      {/* Control Header */}
      <div style={{ display: 'flex', gap: '1rem', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', marginBottom: '1rem' }}>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button
            className={`btn ${viewMode === 'json' ? 'btn-primary' : 'btn-outline'}`}
            style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }}
            onClick={() => setViewMode('json')}
          >
            <Code size={14} /> Tree / JSON
          </button>
          <button
            className={`btn ${viewMode === 'raw' ? 'btn-primary' : 'btn-outline'}`}
            style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }}
            onClick={() => setViewMode('raw')}
          >
            <Table size={14} /> Raw JSON Text
          </button>
        </div>

        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <div style={{ position: 'relative', width: '220px' }}>
            <Search size={14} style={{ position: 'absolute', left: '0.65rem', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-dim)' }} />
            <input
              type="text"
              className="form-input"
              placeholder="Search keys..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{ paddingLeft: '2rem', paddingRight: '0.5rem', paddingTop: '0.35rem', paddingBottom: '0.35rem', fontSize: '0.8rem' }}
            />
          </div>

          <button className="btn btn-outline" style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }} onClick={handleCopy}>
            {copied ? <Check size={14} style={{ color: 'var(--success)' }} /> : <Copy size={14} />}
            {copied ? 'Copied!' : 'Copy'}
          </button>
          <button className="btn btn-outline" style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }} onClick={handleDownload}>
            <Download size={14} /> Download
          </button>
        </div>
      </div>

      {/* Content Display */}
      <div 
        style={{
          background: 'rgba(15, 23, 42, 0.9)',
          border: '1px solid var(--border-color)',
          borderRadius: 'var(--radius-sm)',
          padding: '1.25rem',
          maxHeight: '650px',
          overflowY: 'auto',
          fontSize: '0.85rem'
        }}
      >
        {viewMode === 'json' ? (
          renderJsonTree(data)
        ) : (
          <pre style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent)', whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
            {jsonString}
          </pre>
        )}
      </div>
    </div>
  );
}
