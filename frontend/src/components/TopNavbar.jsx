import React from 'react';
import { Menu, RefreshCw, Server, ExternalLink } from 'lucide-react';

export default function TopNavbar({ 
  pageTitle, 
  pageSubtitle, 
  collapsed, 
  setCollapsed, 
  setIsMobileOpen, 
  apiOnline, 
  onRefresh, 
  refreshing 
}) {
  const docsUrl = `${(import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')}/docs`;
  return (
    <header className={`top-navbar ${collapsed ? 'expanded' : ''}`}>
      <div className="navbar-left">
        <button
          className="toggle-sidebar-btn"
          onClick={() => {
            if (window.innerWidth <= 768) {
              setIsMobileOpen(prev => !prev);
            } else {
              setCollapsed(prev => !prev);
            }
          }}
          aria-label="Toggle Menu"
        >
          <Menu size={20} />
        </button>

        <div className="page-heading">
          <h1 className="page-title-text">{pageTitle}</h1>
          {pageSubtitle && <span className="page-subtitle-text">{pageSubtitle}</span>}
        </div>
      </div>

      <div className="navbar-right">
        <div className="status-pill">
          <span className={`status-dot ${apiOnline ? 'online' : 'offline'}`}></span>
          <span>{apiOnline ? 'API Connected' : 'API Disconnected'}</span>
        </div>

        <button
          className="btn-icon-secondary"
          onClick={onRefresh}
          disabled={refreshing}
          title="Refresh Data"
        >
          <RefreshCw size={16} className={refreshing ? 'animate-spin' : ''} />
        </button>

        <a
          href={docsUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-outline"
          style={{ padding: '0.4rem 0.85rem', fontSize: '0.8rem' }}
        >
          <ExternalLink size={14} /> Swagger
        </a>
      </div>
    </header>
  );
}
