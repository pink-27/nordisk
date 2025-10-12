#!/usr/bin/env python3
"""
Test script for vector API endpoints
"""
import asyncio
import httpx
import json
import sys


async def test_vector_api():
    """Test the vector API endpoints"""
    base_url = "http://localhost:8000/api/v1/vector"
    
    async with httpx.AsyncClient() as client:
        try:
            # Test health check
            print("Testing vector health check...")
            response = await client.get(f"{base_url}/health")
            if response.status_code == 200:
                health_data = response.json()
                print(f"✓ Health check passed: {health_data['overall_healthy']}")
            else:
                print(f"✗ Health check failed: {response.status_code}")
                return False
            
            # Test embedding generation
            print("\nTesting embedding generation...")
            embedding_request = {
                "texts": [
                    "This is a test document about security policies.",
                    "The company requires data protection compliance."
                ]
            }
            
            response = await client.post(
                f"{base_url}/embeddings/generate",
                json=embedding_request
            )
            
            if response.status_code == 200:
                embedding_data = response.json()
                print(f"✓ Generated embeddings: {len(embedding_data['embeddings'])} vectors")
                print(f"✓ Embedding dimension: {embedding_data['dimension']}")
            else:
                print(f"✗ Embedding generation failed: {response.status_code}")
                print(f"Error: {response.text}")
                return False
            
            # Test semantic search (should work even with empty database)
            print("\nTesting semantic search...")
            search_request = {
                "query": "What are the security policies?",
                "top_k": 5
            }
            
            response = await client.post(
                f"{base_url}/search",
                json=search_request
            )
            
            if response.status_code == 200:
                search_data = response.json()
                print(f"✓ Semantic search completed: {len(search_data['results'])} results")
            else:
                print(f"✗ Semantic search failed: {response.status_code}")
                print(f"Error: {response.text}")
                return False
            
            # Test vector store stats
            print("\nTesting vector store stats...")
            response = await client.get(f"{base_url}/stats")
            
            if response.status_code == 200:
                stats_data = response.json()
                print(f"✓ Vector store stats: {stats_data['total_chunks']} chunks")
            else:
                print(f"✗ Vector store stats failed: {response.status_code}")
                print(f"Error: {response.text}")
                return False
            
            print("\n✓ All API tests passed!")
            return True
            
        except Exception as e:
            print(f"✗ API test failed with exception: {str(e)}")
            return False


async def main():
    """Main test function"""
    print("=== Vector API Endpoint Tests ===")
    print("Note: Make sure the FastAPI server is running on localhost:8000")
    print("Run: python -m uvicorn app.main:app --reload --port 8000\n")
    
    success = await test_vector_api()
    
    if success:
        print("\n🎉 All tests passed! Vector database and embedding functionality is working correctly.")
        return 0
    else:
        print("\n❌ Some tests failed. Check the server logs for more details.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)