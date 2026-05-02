"""
Wadaq AI Assistant - Setup Script
Run this to crawl the website and index content
"""

import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    print("=" * 60)
    print("[*] Wadaq AI Assistant - Setup")
    print("=" * 60)

    # Check for API key
    from dotenv import load_dotenv
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        print("")
        print("[ERROR] GEMINI_API_KEY not configured!")
        print("   1. Copy .env.example to .env")
        print("   2. Add your Gemini API key to .env")
        print("   3. Get a free key at: https://aistudio.google.com/app/apikey")
        return

    print("")
    print("[OK] API Key found!")

    # Step 1: Crawl the website
    print("")
    print("-" * 60)
    print("[1/2] Crawling wadaq.info...")
    print("-" * 60)

    from crawler.scraper import WadaqCrawler

    crawler = WadaqCrawler("https://wadaq.info")
    pages = crawler.crawl(max_pages=200)
    json_path = crawler.save_to_json()

    # Step 2: Index content
    print("")
    print("-" * 60)
    print("[2/2] Creating embeddings and indexing...")
    print("-" * 60)

    from backend.database import VectorDatabase
    import json

    db = VectorDatabase(persist_directory="./backend/vector_db")

    # Rebuild index from scratch so old schema/data do not mix with new chunks.
    db.clear()

    with open(json_path, 'r', encoding='utf-8') as f:
        pages_data = json.load(f)

    db.add_documents(pages_data)

    # Done!
    print("")
    print("=" * 60)
    print("[DONE] Setup Complete!")
    print("=" * 60)
    print("")
    print("[INFO] Indexed " + str(db.count()) + " documents")
    print("")
    print("[NEXT] To start the server, run:")
    print("   cd backend")
    print("   python main.py")
    print("")
    print("[TEST] Then open widget/chat-widget.html to test the chat!")


if __name__ == "__main__":
    main()
