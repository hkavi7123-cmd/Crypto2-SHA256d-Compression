import axios from 'axios';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Helper for error formatting
const handleApiError = (error, fallbackMessage) => {
  if (error.response) {
    const detail = error.response.data?.detail || error.response.data?.message;
    throw new Error(detail || `${fallbackMessage} (HTTP ${error.response.status})`);
  } else if (error.request) {
    throw new Error('Backend API unavailable. Please check if the FastAPI server is running at ' + BASE_URL);
  } else {
    throw new Error(error.message || fallbackMessage);
  }
};

/**
  Checks root endpoint for API health
 */
export const checkHealth = async () => {
  try {
    const response = await apiClient.get('/');
    return response.data;
  } catch (error) {
    handleApiError(error, 'Health check failed');
  }
};

/**
  Gets overall platform status, engine health, and active test status
 */
export const getStatus = async () => {
  try {
    const response = await apiClient.get('/api/status');
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to fetch platform status');
  }
};

/**
  Gets comprehensive research overview and Stage 1–75 summary
 */
export const getResearch = async () => {
  try {
    const response = await apiClient.get('/api/research');
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to fetch research overview');
  }
};

/**
  Gets stage-by-stage progression ledger
 */
export const getStages = async () => {
  try {
    const response = await apiClient.get('/api/stages');
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to fetch research stages');
  }
};

/**
  Gets benchmark comparison metrics between Canonical Oracle and Engine
 */
export const getBenchmark = async () => {
  try {
    const response = await apiClient.get('/api/benchmark');
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to fetch benchmark data');
  }
};

/**
  Starts a background mining job
 */
export const startMining = async (config) => {
  try {
    const response = await apiClient.post('/api/mining/start', config);
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to start mining job');
  }
};

/**
  Stops active background mining job
 */
export const stopMining = async () => {
  try {
    const response = await apiClient.post('/api/mining/stop');
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to stop mining job');
  }
};

/**
  Gets active mining job status and telemetry
 */
export const getMiningStatus = async () => {
  try {
    const response = await apiClient.get('/api/mining/status');
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to fetch mining status');
  }
};

/**
  Validates an 80-byte Bitcoin block header
 */
export const validateBlock = async (payload) => {
  try {
    const response = await apiClient.post('/api/block/validate', payload);
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to validate block header');
  }
};

/**
  Gets complete project execution dataset
 */
export const getResults = async () => {
  try {
    const response = await apiClient.get('/api/results');
    return response.data;
  } catch (error) {
    handleApiError(error, 'Failed to fetch execution dataset');
  }
};

export default apiClient;
