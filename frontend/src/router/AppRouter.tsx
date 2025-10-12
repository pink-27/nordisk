import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import AppLayout from '../components/layout/AppLayout';
import Dashboard from '../pages/Dashboard';
import Upload from '../pages/Upload';
import Query from '../pages/Query';
import Compliance from '../pages/Compliance';
import Analytics from '../pages/Analytics';
import AuditTrail from '../pages/AuditTrail';
import IntegrationTest from '../pages/IntegrationTest';
import TestPage from '../pages/test';

const AppRouter: React.FC = () => {
  return (
    <Router>
      <AppLayout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/query" element={<Query />} />
          <Route path="/compliance" element={<Compliance />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/audit-trail" element={<AuditTrail />} />
          <Route path="/integration-test" element={<IntegrationTest />} />
          <Route path="/test" element={<TestPage/>} />
        </Routes>
      </AppLayout>
    </Router>
  );
};

export default AppRouter;