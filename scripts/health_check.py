#!/usr/bin/env python3
"""Quick health check for Ollama and the GraphRAG API."""
import sys
import urllib.request
import json

def check(url, name):
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            print(f"[OK] {name}: {r.status}")
            return True
    except Exception as e:
        print(f"[FAIL] {name}: {e}")
        return False

ok = True
ok &= check("http://127.0.0.1:11434/api/tags", "Ollama")
ok &= check("http://127.0.0.1:8000/api/health", "GraphRAG API")
sys.exit(0 if ok else 1)
