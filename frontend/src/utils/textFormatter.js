// src/utils/textFormatter.js

/**
 * Cleans and formats text content for better markdown rendering
 * @param {string} text - Raw text content
 * @returns {string} - Cleaned and formatted text
 */
export const formatTextForMarkdown = (text) => {
  if (!text || typeof text !== 'string') return '';

  let formatted = text;

  // Fix common markdown formatting issues
  
  // Ensure proper spacing around headers
  formatted = formatted.replace(/^(#{1,6})\s*(.+)$/gm, '$1 $2');
  
  // Fix bold formatting - ensure ** are properly paired
  formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '**$1**');
  
  // Fix italic formatting - ensure * are properly paired for single asterisks
  formatted = formatted.replace(/(?<!\*)\*(?!\*)([^*]+)\*(?!\*)/g, '*$1*');
  
  // Fix list items - ensure proper spacing
  formatted = formatted.replace(/^(\s*)([-*+]|\d+\.)\s*(.+)$/gm, '$1$2 $3');
  
  // Ensure proper line breaks before headers
  formatted = formatted.replace(/([^\n])\n(#{1,6}\s)/g, '$1\n\n$2');
  
  // Ensure proper line breaks after headers
  formatted = formatted.replace(/(#{1,6}\s.+)\n([^\n#])/g, '$1\n\n$2');
  
  // Fix multiple consecutive spaces
  formatted = formatted.replace(/ {2,}/g, ' ');
  
  // Clean up excessive line breaks but preserve intentional spacing
  formatted = formatted.replace(/\n{4,}/g, '\n\n\n');
  
  // Fix numbered lists formatting
  formatted = formatted.replace(/^(\s*)(\d+)\.\s*(.+)$/gm, '$1$2. $3');
  
  return formatted.trim();
};

/**
 * Preprocesses audit gap analysis text for better display
 * @param {string} text - Raw audit text
 * @returns {string} - Processed text with proper formatting
 */
export const formatAuditText = (text) => {
  if (!text) return '';

  let formatted = formatTextForMarkdown(text);

  // Specific formatting for audit documents
  
  // Ensure "Audit Gap:" appears as a strong emphasis
  formatted = formatted.replace(/\*\*Audit Gap:\*\*/g, '**Audit Gap:**');
  
  // Ensure "Finding:" appears as a strong emphasis
  formatted = formatted.replace(/\*\*Finding:\*\*/g, '**Finding:**');
  
  // Ensure "Context from other documents:" appears as a strong emphasis
  formatted = formatted.replace(/\*\*Context from other documents:\*\*/g, '**Context from other documents:**');
  
  // Format document references
  formatted = formatted.replace(/Document (\d+)/g, '**Document $1**');
  
  // Format specific sections like "Missing Root Cause Analysis"
  formatted = formatted.replace(/(\d+\.\s+)\*\*([^*]+)\*\*/g, '$1**$2**');
  
  return formatted;
};