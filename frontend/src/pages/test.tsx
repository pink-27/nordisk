import React from 'react';
const TestPage: React.FC = () => {
    return (
    <div className="min-h-screen bg-gradient-to-r from-purple-400 via-pink-500 to-red-500 flex flex-col items-center justify-center text-white">
      <h1 className="text-5xl font-bold mb-6">Welcome to Tailwind + TypeScript</h1>
      <p className="text-xl mb-6">
        This is a simple page with some colors and styling.
      </p>
      <button className="px-6 py-3 bg-white text-purple-500 font-semibold rounded-lg shadow-lg hover:bg-gray-100 transition">
        Click Me
      </button>

      <div className="mt-10 grid grid-cols-3 gap-4">
        <div className="h-20 w-20 bg-red-400 rounded-md shadow-md"></div>
        <div className="h-20 w-20 bg-green-400 rounded-md shadow-md"></div>
        <div className="h-20 w-20 bg-blue-400 rounded-md shadow-md"></div>
      </div>
    </div>
  );

};

export default TestPage;