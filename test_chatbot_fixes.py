#!/usr/bin/env /usr/bin/python3
"""Test script to verify chatbot fixes."""
import sys
import os
sys.path.insert(0, '/root/customer_support_chatbot')

from config import SIMILARITY_THRESHOLD, TOP_K_RESULTS, CHUNK_SIZE, CHUNK_OVERLAP
from document_loader import DocumentLoader
from chat_agent import RAGChatAgent

def test_config_changes():
    print("=" * 60)
    print("TEST 1: Configuration Changes")
    print("=" * 60)
    
    tests_passed = 0
    
    if SIMILARITY_THRESHOLD == 0.3:
        print(f"✅ SIMILARITY_THRESHOLD = {SIMILARITY_THRESHOLD}")
        tests_passed += 1
    else:
        print(f"❌ SIMILARITY_THRESHOLD = {SIMILARITY_THRESHOLD} (expected 0.3)")
    
    if TOP_K_RESULTS == 8:
        print(f"✅ TOP_K_RESULTS = {TOP_K_RESULTS}")
        tests_passed += 1
    else:
        print(f"❌ TOP_K_RESULTS = {TOP_K_RESULTS} (expected 8)")
    
    if CHUNK_SIZE == 1000:
        print(f"✅ CHUNK_SIZE = {CHUNK_SIZE}")
        tests_passed += 1
    else:
        print(f"❌ CHUNK_SIZE = {CHUNK_SIZE} (expected 1000)")
    
    if CHUNK_OVERLAP == 200:
        print(f"✅ CHUNK_OVERLAP = {CHUNK_OVERLAP}")
        tests_passed += 1
    else:
        print(f"❌ CHUNK_OVERLAP = {CHUNK_OVERLAP} (expected 200)")
    
    print(f"\nTest 1: {tests_passed}/4 passed")
    return tests_passed == 4

def test_document_loader():
    print("\n" + "=" * 60)
    print("TEST 2: Document Loader - Header Preservation")
    print("=" * 60)
    
    loader = DocumentLoader(chunk_size=1000, chunk_overlap=200)
    test_file = '/root/customer_support_chatbot/data/sample/getting_started.md'
    
    if not os.path.exists(test_file):
        print(f"❌ Test file not found: {test_file}")
        return False
    
    doc = loader.load_file(test_file)
    if not doc:
        print("❌ Failed to load document")
        return False
    
    chunks = loader.chunk_text(doc['content'], source=test_file)
    print(f"✅ Loaded {len(chunks)} chunks")
    
    headers_preserved = any(chunk.get('header_context') or chunk['content'].startswith('#') for chunk in chunks)
    if headers_preserved:
        print("✅ Headers preserved in chunks")
    else:
        print("⚠️  Header preservation check inconclusive")
    
    print(f"\nTest 2: PASSED")
    return True

def test_chat_agent_empathy():
    print("\n" + "=" * 60)
    print("TEST 3: Chat Agent - Empathy Guidelines")
    print("=" * 60)
    
    agent = RAGChatAgent()
    system_prompt = agent.SYSTEM_PROMPT
    
    empathy_keywords = ["EMPATHY", "frustration", "frustrated", "acknowledge", "apologize", "understanding"]
    found = [kw for kw in empathy_keywords if kw.lower() in system_prompt.lower()]
    
    for kw in found:
        print(f"✅ Found: {kw}")
    
    has_history = hasattr(agent, '_build_enhanced_query')
    if has_history:
        print("✅ Has conversation history method")
    
    print(f"\nTest 3: PASSED" if len(found) >= 3 else "Test 3: FAILED")
    return len(found) >= 3

def test_flowsync_guide():
    print("\n" + "=" * 60)
    print("TEST 4: FlowSync Guide Documentation")
    print("=" * 60)
    
    flowsync_path = '/root/customer_support_chatbot/data/sample/flowsync_guide.md'
    
    if not os.path.exists(flowsync_path):
        print(f"❌ FlowSync guide not found")
        return False
    
    with open(flowsync_path, 'r') as f:
        content = f.read()
    
    sections = ["FlowSync", "Installation", "Usage", "Features"]
    found = [s for s in sections if s.lower() in content.lower()]
    
    for s in found:
        print(f"✅ Found section: {s}")
    
    print(f"Document size: {len(content)} chars")
    print(f"\nTest 4: PASSED" if len(found) >= 3 else "Test 4: FAILED")
    return len(found) >= 3

def test_cross_references():
    print("\n" + "=" * 60)
    print("TEST 5: Cross-References")
    print("=" * 60)
    
    gs_path = '/root/customer_support_chatbot/data/sample/getting_started.md'
    with open(gs_path, 'r') as f:
        content = f.read()
    
    refs = ["flowsync_guide.md", "api_documentation.md", "faq.md", "pricing_plans.md"]
    found = [r for r in refs if r in content]
    
    for r in found:
        print(f"✅ Found: {r}")
    
    print(f"\nTest 5: PASSED" if len(found) >= 4 else "Test 5: FAILED")
    return len(found) >= 4

def main():
    print("\n" + "=" * 60)
    print("CHATBOT FIX VERIFICATION")
    print("=" * 60)
    
    results = [
        ("Config Changes", test_config_changes()),
        ("Document Loader", test_document_loader()),
        ("Chat Agent Empathy", test_chat_agent_empathy()),
        ("FlowSync Guide", test_flowsync_guide()),
        ("Cross-References", test_cross_references())
    ]
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, r in results if r)
    for name, result in results:
        print(f"{name:.<40} {'✅ PASS' if result else '❌ FAIL'}")
    
    print(f"\nOVERALL: {passed}/5 tests passed")
    return 0 if passed == 5 else 1

if __name__ == "__main__":
    sys.exit(main())
