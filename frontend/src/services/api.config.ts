// API Configuration for the Audit Chatbot Frontend

interface ApiConfig {
  baseURL: string;
  timeout: number;
  retryAttempts: number;
  retryDelay: number;
}

const apiConfig: ApiConfig = {
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
  timeout: 30000,
  retryAttempts: 3,
  retryDelay: 1000,
};

export default apiConfig;
