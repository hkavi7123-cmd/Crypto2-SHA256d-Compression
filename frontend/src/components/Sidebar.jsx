import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  Activity, 
  Layers, 
  Zap, 
  Cpu, 
  ShieldCheck, 
  BarChart3, 
  Database, 
  ExternalLink,
  ChevronLeft,
  ChevronRight,
  Server
} from 'lucide-react';

export default function Sidebar({ collapsed, setCollapsed, isMobileOpen, setIsMobileOpen, apiOnline }) {
  const docsUrl = `${(import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')}/docs`;
  const navItems = [
    { path: '/', label: 'Dashboard', icon: Activity },
    { path: '/research', label: 'Research', icon: Database },
    { path: '/stages', label: 'Stages', icon: Layers },
    { path: '/benchmark', label: 'Benchmark', icon: BarChart3 },
    { path: '/mining', label: 'Mining Engine', icon: Cpu },
    { path: '/validator', label: 'Block Validator', icon: ShieldCheck },
    { path: '/results', label: 'Results & Data', icon: Zap },
  ];

  return (
    <aside className={`sidebar ${collapsed ? 'collapsed' : ''} ${isMobileOpen ? 'mobile-open' : ''}`}>
      <div className="sidebar-header">
        <div className="sidebar-logo-icon">
          <Cpu size={22} />
        </div>
        {!collapsed && (
          <div className="sidebar-title-wrapper">
            <span className="sidebar-title">Crypto2</span>
            <span className="sidebar-subtitle">SHA-256d Platform</span>
          </div>
        )}
      </div>

      <nav className="sidebar-nav">
        {!collapsed && <div className="nav-section-title">Navigation</div>}
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              onClick={() => setIsMobileOpen(false)}
            >
              <Icon size={18} />
              {!collapsed && <span>{item.label}</span>}
            </NavLink>
          );
        })}

        {!collapsed && <div className="nav-section-title" style={{ marginTop: '1rem' }}>Developer Tools</div>}
        <a
          href={docsUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="nav-link"
        >
          <ExternalLink size={18} />
          {!collapsed && <span>Swagger API Docs</span>}
        </a>
      </nav>

      <div className="sidebar-footer">
        {!collapsed && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: 'var(--text-muted)' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <Server size={14} /> API Server
            </span>
            <span style={{ color: apiOnline ? 'var(--success)' : 'var(--danger)', fontWeight: 600 }}>
              {apiOnline ? 'CONNECTED' : 'OFFLINE'}
            </span>
          </div>
        )}

        <button
          className="toggle-sidebar-btn"
          style={{ width: '100%', display: 'flex', gap: '0.5rem', justifyContent: 'center' }}
          onClick={() => setCollapsed(!collapsed)}
          title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
        >
          {collapsed ? <ChevronRight size={18} /> : <><ChevronLeft size={18} /> {!collapsed && 'Collapse Sidebar'}</>}
        </button>
      </div>
    </aside>
  );
}
