import React from 'react';
import { Outlet } from 'react-router-dom';
import { Navbar } from './Navbar';
import { Footer } from './Footer';
import { CampusAssistant } from '../shared/CampusAssistant';

export const Layout: React.FC = () => {
  return (
    <div className="min-h-screen flex flex-col bg-dark-bg text-dark-text selection:bg-futuristic-violet selection:text-white relative">
      <Navbar />
      <main className="flex-1">
        <Outlet />
      </main>
      <Footer />
      {/* Global Floating AI Assistant */}
      <CampusAssistant />
    </div>
  );
};
