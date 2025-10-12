# Google Vertex AI Integration for Query Processing

This document describes the implementation of Google Vertex AI integration for intelligent query processing in the Audit Readiness Chatbot.

## Overview

The query processing service uses Google's Vertex AI Gemini model to provide intelligent, context-aware responses to audit-related questions. The integration includes:

- **Semantic Search**: Uses ChromaDB to find relevant document chunks
- **Context Building**: Constructs audit-specific prompts with document context
- **AI Processing**: Leverages Gemini 1.5 Pro for natural language understanding
- **Confidence Scoring**: Calculates reliability scores for responses
- **Source Attribution**: Provides detailed citations for audit trails

## Architecture

```
User Query → Semantic Search → Context Building → Gemini AI → Response + Sources
     ↓              ↓              ↓              ↓           ↓
  Validation    Vector DB      Prompt Eng.    Vertex AI   Confidence
                ChromaDB       Templates      Gemini      Scoring
```

## Configuration

### Environment Variables

Add these to your `.env` file:

```bash
# Google Cloud Configuration
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json

# Vertex AI Settings
VERTEX_AI_LOCATION=us-central1
GEMINI_MODEL_NAME=gemini-1.5-pro
```

### Google Cloud Setup

1. **Create a Google Cloud Project**
   ```bash
   gcloud projects create your-audit-project
   gcloud config set project your-audit-project
   ```

2. **Enable Vertex AI API**
   ```bash
   gcloud services enable aiplatform.googleapis.com
   ```

3. **Create Service Account**
   ```bash
   gcloud iam service-accounts create audit-chatbot-sa \
     --display-name="Audit Chatbot Service Account"
   ```

4. **Grant Permissions**
   ```bash
   gcloud projects add-iam-policy-binding your-audit-project \
     --member="serviceAccount:audit-chatbot-sa@your-audit-project.iam.gserviceaccount.com" \
     --role="roles/aiplatform.user"
   ```

5. **Create and Download Key**
   ```bash
   gcloud iam service-accounts keys create service-account-key.json \
     --iam-account=audit-chatbot-sa@your-audit-project.iam.gserviceaccount.com
   ```

## API Endpoints

### Process Single Query

```http
POST /api/v1/query/ask
Content-Type: application/json

{
  "query": "What are the access control requirements for financial systems?",
  "session_id": "session_123",
  "framework": "SOX",
  "document_ids": ["doc_123", "doc_456"],
  "top_k": 5
}
```

**Response:**
```json
{
  "success": true,
  "response": "Based on the security policy document, access control requirements include...",
  "sources": [
    {
      "document_id": "doc_123",
      "document_name": "Security Policy.pdf",
      "document_version": 1,
      "relevant_sections": ["Access control requirements are defined..."],
      "page_numbers": [5],
      "confidence": 0.85
    }
  ],
  "confidence": 0.82,
  "response_time": 2.34,
  "query": "What are the access control requirements?",
  "session_id": "session_123",
  "user_id": "user_456",
  "framework": "SOX",
  "search_results_count": 3
}
```

### Process Batch Queries

```http
POST /api/v1/query/batch
Content-Type: application/json

{
  "queries": [
    "What are the access control requirements?",
    "How is data backup handled?",
    "What are the incident response procedures?"
  ],
  "session_id": "session_123",
  "framework": "SOX"
}
```

### Get Service Status

```http
GET /api/v1/query/status
```

**Response:**
```json
{
  "initialized": true,
  "model_name": "gemini-1.5-pro",
  "google_cloud_project": "your-audit-project",
  "max_context_length": 32000,
  "confidence_threshold": 0.3
}
```

## Prompt Engineering

The service uses specialized prompts for audit contexts:

### System Prompt Template

```
You are an expert audit assistant specializing in compliance and regulatory documentation analysis. Your role is to provide accurate, well-sourced answers to audit-related questions based on the provided document context.

INSTRUCTIONS:
1. Answer questions based ONLY on the provided document context
2. Provide specific citations with document names and relevant sections
3. If information is incomplete or contradictory, clearly state this
4. Maintain a professional, audit-ready tone
5. Structure responses for easy verification by auditors
6. If no relevant information is found, clearly state this rather than speculating

RESPONSE FORMAT:
- Provide a clear, direct answer to the question
- Include specific document references and page numbers when available
- Note any gaps, inconsistencies, or areas requiring further investigation
- End with a confidence assessment of the response
```

### Framework-Specific Context

When a compliance framework is specified (SOX, ISO, GDPR, etc.), additional context is added:

```
COMPLIANCE FRAMEWORK: {framework}
Ensure your response addresses {framework} compliance requirements and standards.
```

## Confidence Scoring

The confidence score (0.0 to 1.0) is calculated using multiple factors:

1. **Source Relevance** (40% weight): Average similarity score of source documents
2. **Source Count** (20% weight): Number of relevant sources (normalized to max of 5)
3. **Response Completeness** (20% weight): Length and completeness of response
4. **Uncertainty Factor** (20% weight): Presence of uncertainty indicators in response

### Uncertainty Indicators

The system detects phrases that indicate uncertainty:
- "not clear", "unclear", "insufficient information"
- "cannot determine", "may be", "might be"
- "possibly", "appears to", "seems to"

## Error Handling

### Common Error Scenarios

1. **Google Cloud Not Configured**
   - Error: "Google Cloud project not configured"
   - Solution: Set up environment variables and service account

2. **No Relevant Documents**
   - Response: Informs user no relevant information found
   - Confidence: 0.0

3. **AI Service Failure**
   - Fallback: Graceful error message
   - Logging: Detailed error information for debugging

4. **Rate Limiting**
   - Retry: Exponential backoff (future enhancement)
   - Caching: Common queries cached (future enhancement)

## Performance Considerations

### Context Window Management

- **Max Context**: 32,000 tokens for Gemini 1.5 Pro
- **Chunk Selection**: Top-k most relevant chunks
- **Context Optimization**: Prioritizes most relevant content

### Response Time Optimization

- **Parallel Processing**: Semantic search and embedding generation
- **Caching Strategy**: Future enhancement for common queries
- **Streaming**: Future enhancement for real-time responses

## Security Features

### Input Validation

- Query length limits (1-2000 characters)
- Parameter validation (top_k, document_ids)
- SQL injection prevention

### Safety Settings

Gemini model configured with safety filters:
- Hate speech: BLOCK_MEDIUM_AND_ABOVE
- Dangerous content: BLOCK_MEDIUM_AND_ABOVE
- Sexually explicit: BLOCK_MEDIUM_AND_ABOVE
- Harassment: BLOCK_MEDIUM_AND_ABOVE

### Audit Trail

All queries are logged with:
- User ID and session ID
- Query text and response
- Source documents and confidence scores
- Processing time and metadata

## Testing

### Unit Tests

Run the query service tests:

```bash
cd backend
python test_query_service.py
```

### API Tests

Test the API endpoints:

```bash
cd backend
python test_query_api.py
```

### Integration Tests

Test with actual Google Cloud setup:

1. Configure environment variables
2. Upload test documents
3. Run end-to-end query tests

## Monitoring and Logging

### Key Metrics

- Query processing time
- Confidence score distribution
- Error rates by type
- Token usage (future enhancement)

### Log Levels

- **INFO**: Successful operations, query processing
- **WARNING**: Low confidence responses, missing documents
- **ERROR**: Service failures, API errors
- **DEBUG**: Detailed processing steps (development only)

## Future Enhancements

### Planned Features

1. **Conversation Context**: Multi-turn conversations with memory
2. **Response Caching**: Cache common audit questions
3. **Streaming Responses**: Real-time response streaming
4. **Custom Models**: Fine-tuned models for specific compliance frameworks
5. **Advanced Analytics**: Query pattern analysis and optimization

### Performance Improvements

1. **Batch Processing**: Optimize for multiple simultaneous queries
2. **Connection Pooling**: Efficient Vertex AI client management
3. **Response Compression**: Reduce bandwidth usage
4. **Edge Caching**: Geographic response caching

## Troubleshooting

### Common Issues

1. **Service Not Initialized**
   - Check Google Cloud configuration
   - Verify service account permissions
   - Review environment variables

2. **Low Confidence Scores**
   - Check document quality and relevance
   - Review semantic search results
   - Adjust similarity thresholds

3. **Slow Response Times**
   - Monitor document repository size
   - Check network connectivity to Google Cloud
   - Review context length and complexity

### Debug Mode

Enable debug logging in development:

```python
import logging
logging.getLogger("app.services.query_service").setLevel(logging.DEBUG)
```

## Support

For issues with the Vertex AI integration:

1. Check the service status endpoint
2. Review application logs
3. Verify Google Cloud configuration
4. Test with simple queries first
5. Contact support with error details and logs