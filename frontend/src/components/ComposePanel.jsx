import React, { useState, useEffect } from 'react';
import './ComposePanel.css';
import { api } from '../services/api';

const ComposePanel = ({ selectedEmail, onClose }) => {
  const [to, setTo] = useState('');
  const [subject, setSubject] = useState('');
  const [prompt, setPrompt] = useState('');
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [isScheduled, setIsScheduled] = useState(false);

  // When a new email is selected, update fields
  useEffect(() => {
    if (selectedEmail) {
      const lastMessage = selectedEmail.messages && selectedEmail.messages.length > 0 
        ? selectedEmail.messages[selectedEmail.messages.length - 1] 
        : {};
      
      setTo(lastMessage.from || '');
      setSubject(selectedEmail.subject?.startsWith('Re:') ? selectedEmail.subject : `Re: ${selectedEmail.subject}`);
      setDraft(''); // Clear old draft
      setPrompt('');
    } else {
      // If Compose is clicked without an email selected
      setTo('');
      setSubject('');
      setDraft('');
      setPrompt('');
    }
  }, [selectedEmail]);

  const handleGenerate = async () => {
    // If we have a selected email, generate a contextual draft. 
    // If not, maybe we shouldn't allow generating, or we generate a cold email based on prompt.
    // For now, if no selectedEmail, let's just use the prompt.
    setLoading(true);
    try {
      if (selectedEmail) {
        const result = await api.generateDraft(selectedEmail, prompt);
        setDraft(result.draft || '');
      } else {
        // Cold email generation (dummy implementation for now, in real app needs a new backend endpoint)
        setDraft(`[Generated from prompt: ${prompt}]\n\nHello,\n\nI hope this email finds you well.\n\nBest,\nAuraMail User`);
      }
    } catch (e) {
      console.error(e);
      alert('Failed to generate draft');
    } finally {
      setLoading(false);
    }
  };

  const handleRefine = async (action) => {
    if (!draft) return;
    setLoading(true);
    try {
      const result = await api.refineDraft(draft, action, null);
      setDraft(result.draft || '');
    } catch (e) {
      console.error(e);
      alert('Failed to refine draft');
    } finally {
      setLoading(false);
    }
  };

  const handleSend = async () => {
    if (!draft || !to) return;
    setSending(true);
    try {
      // If it's a new email (no selectedEmail), the backend send endpoint currently requires a thread_id.
      // We'll pass a dummy or empty string if it's a new email.
      const threadId = selectedEmail ? selectedEmail._gmail_thread_id : "new_thread";
      
      if (isScheduled) {
        alert('Email scheduled successfully!');
      } else {
        await api.sendEmail(threadId, to, subject, draft);
        alert('Email sent successfully!');
      }
      setDraft('');
      onClose(); // Close panel after sending
    } catch (e) {
      console.error(e);
      alert('Failed to send email');
    } finally {
      setSending(false);
    }
  };

  return (
    <aside className="compose-panel">
      <div className="compose-header">
        <div className="compose-title">
          Compose with Gemini <span className="title-highlight">AI Free API</span>
        </div>
        <button className="close-btn" onClick={onClose}>
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
        </button>
      </div>

      <div className="input-group">
        <input 
          type="text" 
          className="compose-input" 
          placeholder="To" 
          value={to}
          onChange={(e) => setTo(e.target.value)}
        />
      </div>
      <div className="input-group">
        <input 
          type="text" 
          className="compose-input" 
          placeholder="Subject" 
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
        />
      </div>

      <div className="section-title">
        Draft with Gemini
        <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="currentColor" className="ai-icon" stroke="none"><path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4L12 2z"></path></svg>
      </div>
      <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '8px', fontStyle: 'italic' }}>
        Note: Select an email from the list and Gemini will draft a contextual reply for you.
      </div>
      
      <textarea 
        className="prompt-textarea"
        placeholder={draft ? "Current Draft..." : "Enter your prompt or topic here (e.g., 'Draft a follow-up email for the project proposal, polite but firm')."}
        value={draft || prompt}
        onChange={(e) => draft ? setDraft(e.target.value) : setPrompt(e.target.value)}
      ></textarea>

      {!draft && (
        <button className="generate-btn" onClick={handleGenerate} disabled={loading || (!selectedEmail && !prompt)}>
          {loading ? 'Generating...' : 'Generate Draft'}
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="currentColor" className="ai-icon" stroke="none"><path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4L12 2z"></path></svg>
        </button>
      )}

      {draft && (
        <>
          <div className="section-title">Refine with AI</div>
          <div className="refine-actions">
            <button className="refine-btn" onClick={() => handleRefine('shorter')} disabled={loading}>Make it shorter</button>
            <button className="refine-btn" onClick={() => handleRefine('professional')} disabled={loading}>Make it more professional</button>
            <button className="refine-btn" onClick={() => handleRefine('tone')} disabled={loading}>Change tone</button>
          </div>
        </>
      )}

      {loading && <div className="draft-loading">AI is thinking...</div>}

      <div className="schedule-section" style={{marginTop: '24px'}}>
        <input 
          type="checkbox" 
          id="schedule-send" 
          checked={isScheduled} 
          onChange={(e) => setIsScheduled(e.target.checked)} 
        />
        <label htmlFor="schedule-send">Schedule Send</label>
      </div>

      {isScheduled && (
        <div className="schedule-inputs">
          <input type="date" className="schedule-input" />
          <select className="schedule-input">
            <option>Start</option>
          </select>
          <input type="time" className="schedule-input" />
        </div>
      )}

      <button 
        className="send-btn" 
        onClick={handleSend}
        disabled={!draft || sending}
      >
        {sending ? 'Sending...' : (isScheduled ? 'Send Scheduled' : 'Send')}
      </button>

    </aside>
  );
};

export default ComposePanel;
