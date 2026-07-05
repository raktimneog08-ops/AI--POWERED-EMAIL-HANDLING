const API_BASE = 'http://localhost:8000/api';

export const api = {
  getEmails: async (query = 'in:inbox') => {
    const res = await fetch(`${API_BASE}/emails?query=${encodeURIComponent(query)}`);
    if (!res.ok) throw new Error('Failed to fetch emails');
    return res.json();
  },
  
  generateDraft: async (thread, prompt) => {
    const res = await fetch(`${API_BASE}/draft/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ thread, prompt })
    });
    if (!res.ok) throw new Error('Failed to generate draft');
    return res.json();
  },

  refineDraft: async (draft, action, toneDescription) => {
    const res = await fetch(`${API_BASE}/draft/refine`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ draft, action, tone_description: toneDescription })
    });
    if (!res.ok) throw new Error('Failed to refine draft');
    return res.json();
  },

  sendEmail: async (threadId, toAddr, subject, draftText) => {
    const res = await fetch(`${API_BASE}/emails/send`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        thread_id: threadId, 
        to_addr: toAddr, 
        subject, 
        draft_text: draftText 
      })
    });
    if (!res.ok) throw new Error('Failed to send email');
    return res.json();
  }
};
