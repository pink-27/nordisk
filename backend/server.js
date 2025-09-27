// server.js

// --- 1. IMPORTS & CONFIGURATION ---
const express = require('express');
const cors = require('cors');
const multer = require('multer');
const path = require('path');
const fs = require('fs');
const { VertexAI } = require('@google-cloud/vertexai');
require('dotenv').config();

const pdf = require('pdf-parse');
const mammoth = require('mammoth');
const xlsx = require('xlsx');
const csv = require('csv-parser');
const { createReadStream } = require('fs');

// --- 2. INITIAL SETUP & MIDDLEWARE ---
const app = express();
const PORT = process.env.PORT || 5001;
app.use(cors());
app.use(express.json({ limit: '50mb' }));
app.use(express.urlencoded({ extended: true, limit: '50mb' }));

// --- 3. VERTEX AI INITIALIZATION ---
if (!process.env.GCP_PROJECT_ID) {
  throw new Error("GCP_PROJECT_ID is not set in the .env file.");
}
const vertexAI = new VertexAI({
  project: process.env.GCP_PROJECT_ID,
  location: 'us-central1',
});
// Using a valid and efficient model for this task
const model = vertexAI.getGenerativeModel({ model: 'gemini-2.5-flash' });

// --- 4. FILE UPLOAD & PARSING SETUP ---
const uploadsDir = './uploads';
if (!fs.existsSync(uploadsDir)) {
  fs.mkdirSync(uploadsDir, { recursive: true });
}
const upload = multer({ dest: uploadsDir });

// [FIXED] Full implementation of the text extraction function
const extractTextFromFile = async (file) => {
  const { path: filePath, mimetype } = file;
  try {
    if (mimetype === 'application/pdf') {
      const dataBuffer = fs.readFileSync(filePath);
      const data = await pdf(dataBuffer);
      return data.text;
    }
    if (mimetype === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document') {
      const result = await mammoth.extractRawText({ path: filePath });
      return result.value;
    }
    if (mimetype === 'text/plain') {
        return fs.readFileSync(filePath, 'utf-8');
    }
    // Add other parsers for CSV, XLSX etc. if needed
    return ''; // Return empty string for unsupported types
  } catch (error) {
    console.error(`Error extracting text from ${file.originalname}:`, error);
    return '';
  }
};

const chatSessions = new Map();

// --- 5. API ROUTES ---
app.get('/api/health', (req, res) => {
  res.json({ status: 'OK', message: 'Server is running' });
});

// [FIXED] The upload route now processes files and stores their text
app.post('/api/upload', upload.array('files', 10), async (req, res) => {
  if (!req.files || req.files.length === 0) {
    return res.status(400).json({ error: 'No files uploaded.' });
  }

  try {
    const processedFiles = [];
    for (const file of req.files) {
      const extractedText = await extractTextFromFile(file);
      processedFiles.push({
        originalName: file.originalname,
        extractedText: extractedText,
      });
      // Clean up the uploaded file after parsing
      fs.unlinkSync(file.path);
    }

    const sessionId = `session-${Date.now()}`;
    chatSessions.set(sessionId, {
      files: processedFiles, // Store the name and extracted text
      messages: [],
    });

    res.status(201).json({
      sessionId,
      files: processedFiles.map(f => ({
        originalName: f.originalName,
      })),
    });
  } catch (error) {
    console.error('File processing error:', error);
    res.status(500).json({ error: 'Failed to process files.' });
  }
});

// [FIXED] The chat route now correctly builds the document context
app.post('/api/chat', async (req, res) => {
  try {
    const { sessionId, message } = req.body;
    if (!sessionId || !message) {
      return res.status(400).json({ error: 'Session ID and message are required.' });
    }
    
    const session = chatSessions.get(sessionId);
    if (!session) {
      return res.status(404).json({ error: 'Session not found.' });
    }

    // Correctly build the document context from the stored text
    const documentContext = session.files.map(file => 
      `--- Document: ${file.originalName} ---\n${file.extractedText}`
    ).join('\n\n');

    const history = session.messages.map(msg => ({
      role: msg.role,
      parts: [{ text: msg.content }],
    }));

    const chat = model.startChat({ history });
    const prompt = `Based on the following document(s):\n\n${documentContext}\n\nAnswer the user's question: "${message}"`;
    const result = await chat.sendMessage(prompt);
    
    const aiResponse = result.response.candidates[0].content.parts[0].text;

    // Store history
    session.messages.push({ role: 'user', content: message });
    session.messages.push({ role: 'model', content: aiResponse }); // 'model' is the correct role for Gemini

    res.json({ response: aiResponse });

  } catch (error) {
    console.error('Chat API error:', error);
    res.status(500).json({ error: 'Internal server error', details: error.message });
  }
});

// --- 6. START SERVER ---
app.listen(PORT, () => {
  console.log(`🚀 Server running on http://localhost:${PORT}`);
});