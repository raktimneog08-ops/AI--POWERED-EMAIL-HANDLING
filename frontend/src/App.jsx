import React, { useState } from 'react';
import Sidebar from './components/Sidebar';
import TopNavigation from './components/TopNavigation';
import EmailList from './components/EmailList';
import ComposePanel from './components/ComposePanel';

function App() {
  const [selectedEmail, setSelectedEmail] = useState(null);
  const [currentView, setCurrentView] = useState('in:inbox');
  const [isComposeOpen, setIsComposeOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeCategory, setActiveCategory] = useState(null);

  const handleSelectEmail = (email) => {
    setSelectedEmail(email);
    setIsComposeOpen(true);
  };

  const handleCompose = () => {
    setSelectedEmail(null);
    setIsComposeOpen(true);
  };

  const handleCloseCompose = () => {
    setIsComposeOpen(false);
  };

  const handleViewChange = (query) => {
    setCurrentView(query);
    setSelectedEmail(null); // Clear selection when changing views
  };

  return (
    <div className={`app-layout ${!isComposeOpen ? 'compose-closed' : ''}`}>
      <Sidebar 
        currentView={currentView}
        onViewChange={handleViewChange}
        onCompose={handleCompose}
        activeCategory={activeCategory}
        onCategorySelect={setActiveCategory}
      />
      <TopNavigation 
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
      />
      
      <main className="emaillist-container">
        <EmailList 
          currentView={currentView}
          onSelectEmail={handleSelectEmail} 
          selectedEmail={selectedEmail}
          searchQuery={searchQuery}
          activeCategory={activeCategory}
        />
      </main>

      {isComposeOpen && (
        <ComposePanel 
          selectedEmail={selectedEmail} 
          onClose={handleCloseCompose}
        />
      )}
    </div>
  );
}

export default App;
