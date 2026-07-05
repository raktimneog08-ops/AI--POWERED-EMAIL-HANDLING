import React, { useState, useEffect } from 'react';
import './EmailList.css';
import { api } from '../services/api';

const EmailList = ({ currentView, onSelectEmail, selectedEmail, searchQuery, activeCategory }) => {
  const [emails, setEmails] = useState([]);
  const [loading, setLoading] = useState(true);

  // Fetch emails when the view changes
  useEffect(() => {
    const fetchEmails = async () => {
      setLoading(true);
      try {
        const data = await api.getEmails(currentView);
        setEmails(data);
      } catch (error) {
        console.error("Error fetching emails:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchEmails();
  }, [currentView]);

  // Apply local filtering (search & category)
  const filteredEmails = emails.filter((email) => {
    // 1. Filter by category
    if (activeCategory && email.category !== activeCategory) {
      return false;
    }
    
    // 2. Filter by search query
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const lastMessage = email.messages && email.messages.length > 0 
        ? email.messages[email.messages.length - 1] 
        : {};
      const sender = (lastMessage.from || "").toLowerCase();
      const subject = (email.subject || "").toLowerCase();
      const snippet = (lastMessage.body || "").toLowerCase();
      
      if (!sender.includes(q) && !subject.includes(q) && !snippet.includes(q)) {
        return false;
      }
    }
    
    return true;
  });

  // Group emails by category
  const groupedEmails = filteredEmails.reduce((acc, email) => {
    const cat = email.category || 'Normal';
    if (!acc[cat]) acc[cat] = [];
    acc[cat].push(email);
    return acc;
  }, {});

  const renderGroup = (title, items, badgeClass) => {
    if (!items || items.length === 0) return null;
    return (
      <div className="email-group" key={title}>
        <div className={`priority-badge ${badgeClass}`}>{title}</div>
        {items.map((email) => {
          const isSelected = selectedEmail && selectedEmail._gmail_thread_id === email._gmail_thread_id;
          const lastMessage = email.messages && email.messages.length > 0 
            ? email.messages[email.messages.length - 1] 
            : {};
          const sender = lastMessage.from || "Unknown";
          const snippet = lastMessage.body ? lastMessage.body.substring(0, 50) + "..." : "No content";
          
          return (
            <div 
              key={email._gmail_thread_id} 
              className={`email-card ${isSelected ? 'selected' : ''}`}
              onClick={() => onSelectEmail(email)}
            >
              <div className="email-icon">
                <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"></rect><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"></path></svg>
              </div>
              
              <div className="email-content">
                <div className="email-main-info">
                  <div className="email-sender">{sender}</div>
                  <div className="email-details">
                    <div className="email-subject">{email.subject}</div>
                    <div className="email-snippet">{snippet}</div>
                  </div>
                </div>
                
                <div className="email-tags">
                  <div className="tag-ai">
                    <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4L12 2z"></path></svg>
                    AI
                  </div>
                  <div className="tag-drafted">
                    <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="currentColor" stroke="none"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>
                    Drafted
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    );
  };

  if (loading) {
    return <div style={{color: 'var(--text-secondary)', padding: '24px'}}>Loading emails for {currentView}...</div>;
  }

  if (filteredEmails.length === 0) {
    return <div style={{color: 'var(--text-secondary)', padding: '24px'}}>No emails found.</div>;
  }

  return (
    <div className="email-list">
      {renderGroup("Urgent & Actionable", groupedEmails["Urgent"], "priority-urgent")}
      {renderGroup("High Priority", groupedEmails["High Priority"], "priority-high")}
      {renderGroup("Normal", groupedEmails["Normal"], "priority-normal")}
      {renderGroup("Low Priority", groupedEmails["Low Priority"], "priority-normal")}
    </div>
  );
};

export default EmailList;
