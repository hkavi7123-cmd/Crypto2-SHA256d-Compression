import React from 'react';
import { ServerOff, ExternalLink } from 'lucide-react';

export default function ApiOfflineBanner() {
  return (
    <div className="alert-banner">
      <ServerOff size={22} flexShrink={0} />
      <div style={{ flex: 1 }}>
        <strong>Backend API Unavailable</strong>
        <div style={{ fontSize: '0.8rem', marginTop: '0.2rem', color: '#F87171' }}>
          Start the FastAPI server at <code style={{ background: 'rgba(0,0,0,0.4)', padding: '0.1rem 0.4rem', borderRadius: '4px' }}>http://127.0.0.1:8000</code> or check server logs.
        </div>
      </div>
      <a
        href="http://127.0.0.1:8000/docs"
        target="_blank"
        rel="noopener noreferrer"
        className="btn btn-outline"
        style={{ padding: '0.35rem 0.75rem', fontSize: '0.75rem', borderColor: '#EF4444', color: '#FCA5A5' }}
      >
        <ExternalLink size={12} /> Check API
      </a>
    </div>
  );
}
