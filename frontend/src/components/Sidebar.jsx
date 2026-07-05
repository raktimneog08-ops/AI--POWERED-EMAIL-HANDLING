import React from 'react';
import './Sidebar.css';

const Sidebar = ({ currentView, onViewChange, onCompose, activeCategory, onCategorySelect }) => {
  return (
    <aside className="sidebar">
      <div className="logo-container">
        <div className="logo-icon">A</div>
        <span className="logo-text">AuraMail <span className="logo-ai">AI</span></span>
      </div>

      <button className="compose-btn" onClick={onCompose}>
        <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>
        Compose
      </button>

      <nav className="nav-menu">
        <button 
          className={`nav-item ${currentView === 'in:inbox' ? 'active' : ''}`}
          onClick={() => onViewChange('in:inbox')}
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"></rect><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"></path></svg>
          Inbox
        </button>
        <button 
          className={`nav-item ${currentView === 'in:sent' ? 'active' : ''}`}
          onClick={() => onViewChange('in:sent')}
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
          Sent
        </button>
        <button 
          className={`nav-item ${currentView === 'is:draft' ? 'active' : ''}`}
          onClick={() => onViewChange('is:draft')}
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>
          Drafts
        </button>
        <button 
          className={`nav-item ${currentView === 'in:scheduled' ? 'active' : ''}`}
          onClick={() => onViewChange('in:scheduled')}
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>
          Scheduled
        </button>
      </nav>

      <div className="categories-section">
        <div className="categories-title">Categories</div>
        <button 
          className={`category-item ${activeCategory === 'Urgent' ? 'active-cat' : ''}`}
          onClick={() => onCategorySelect(activeCategory === 'Urgent' ? null : 'Urgent')}
        >
          <span className="cat-dot" style={{ backgroundColor: 'var(--cat-urgent)' }}></span>
          Urgent {activeCategory === 'Urgent' && ' (Active)'}
        </button>
        <button 
          className={`category-item ${activeCategory === 'High Priority' ? 'active-cat' : ''}`}
          onClick={() => onCategorySelect(activeCategory === 'High Priority' ? null : 'High Priority')}
        >
          <span className="cat-dot" style={{ backgroundColor: 'var(--cat-high)' }}></span>
          High Priority {activeCategory === 'High Priority' && ' (Active)'}
        </button>
        <button 
          className={`category-item ${activeCategory === 'Normal' ? 'active-cat' : ''}`}
          onClick={() => onCategorySelect(activeCategory === 'Normal' ? null : 'Normal')}
        >
          <span className="cat-dot" style={{ backgroundColor: 'var(--cat-normal)' }}></span>
          Normal {activeCategory === 'Normal' && ' (Active)'}
        </button>
        <button 
          className={`category-item ${activeCategory === 'Low Priority' ? 'active-cat' : ''}`}
          onClick={() => onCategorySelect(activeCategory === 'Low Priority' ? null : 'Low Priority')}
        >
          <span className="cat-dot" style={{ backgroundColor: 'var(--cat-low)' }}></span>
          Low Priority {activeCategory === 'Low Priority' && ' (Active)'}
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
