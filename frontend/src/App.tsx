import React from 'react';

import AppRouter from './router/AppRouter';
import { AppProviders } from './contexts';

function App() {
  return (
    <AppProviders>
      <AppRouter />
    </AppProviders>
  );
}

export default App;