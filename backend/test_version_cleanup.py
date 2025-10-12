#!/usr/bin/env python3
"""
Test script to verify that the version cleanup works correctly
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import sqlite3

def check_vector_db():
    """Check what's in the vector database"""
    conn = sqlite3.connect('chroma_db/chroma.sqlite3')
    cursor = conn.cursor()
    
    # Check embedding metadata for Actions documents
    cursor.execute('SELECT * FROM embedding_metadata WHERE string_value LIKE \'%Actions_v%\' ORDER BY id')
    metadata = cursor.fetchall()
    print('Actions version-specific metadata in vector DB:')
    for meta in metadata:
        print(f'  {meta}')
    
    conn.close()

def check_main_db():
    """Check what's in the main database"""
    conn = sqlite3.connect('audit_chatbot.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT original_name, version, is_latest_version FROM documents WHERE normalized_name = \'Actions\' ORDER BY version')
    docs = cursor.fetchall()
    print('\nActions documents in main DB:')
    for doc in docs:
        print(f'  {doc[0]} - Version {doc[1]} - Latest: {doc[2]}')
    
    conn.close()

def main():
    print("=== Current State ===")
    check_main_db()
    check_vector_db()

if __name__ == "__main__":
    main()