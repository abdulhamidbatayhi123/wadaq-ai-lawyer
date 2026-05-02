"""
Wadaq Website Crawler
Crawls wadaq.info and extracts all content for the AI assistant
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
import time
import re
import os
import sys

class WadaqCrawler:
    def __init__(self, base_url="https://wadaq.info"):
        self.base_url = base_url
        self.visited_urls = set()
        self.pages_data = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def is_valid_url(self, url):
        """Check if URL belongs to wadaq.info"""
        parsed = urlparse(url)
        base_parsed = urlparse(self.base_url)

        # Must be same domain
        if parsed.netloc and parsed.netloc != base_parsed.netloc:
            return False

        # Skip non-page URLs
        skip_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.css', '.js', '.zip', '.doc', '.docx']
        if any(url.lower().endswith(ext) for ext in skip_extensions):
            return False

        # Skip admin/login pages
        skip_patterns = ['wp-admin', 'wp-login', 'wp-json', 'feed', 'cart', 'checkout']
        if any(pattern in url.lower() for pattern in skip_patterns):
            return False

        return True

    def clean_text(self, text):
        """Clean extracted text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep Arabic
        text = re.sub(r'[^\w\s\u0600-\u06FF.,،؛؟!:\-()"]', '', text)
        return text.strip()

    def extract_content(self, soup, url):
        """Extract meaningful content from page"""
        # Remove unwanted elements
        for element in soup.find_all(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
            element.decompose()

        # Get title
        title = ""
        if soup.title:
            title = soup.title.string or ""
        h1 = soup.find('h1')
        if h1:
            title = h1.get_text() or title

        # Get main content - try common content containers
        main_content = ""
        content_selectors = [
            'article',
            '.entry-content',
            '.post-content',
            '.content',
            '.main-content',
            'main',
            '.elementor-widget-container'
        ]

        for selector in content_selectors:
            if selector.startswith('.'):
                elements = soup.find_all(class_=selector[1:])
            else:
                elements = soup.find_all(selector)

            for elem in elements:
                text = elem.get_text(separator=' ', strip=True)
                if len(text) > len(main_content):
                    main_content = text

        # Fallback to body
        if not main_content or len(main_content) < 100:
            body = soup.find('body')
            if body:
                main_content = body.get_text(separator=' ', strip=True)

        # Get meta description
        meta_desc = ""
        meta = soup.find('meta', attrs={'name': 'description'})
        if meta:
            meta_desc = meta.get('content', '')

        author, published_at = self.extract_metadata(soup)

        # Get section from URL
        section = self.get_section(soup, url)

        return {
            'url': url,
            'title': self.clean_text(title),
            'content': self.clean_text(main_content),
            'description': self.clean_text(meta_desc),
            'author': self.clean_text(author),
            'published_at': self.clean_text(published_at),
            'section': section
        }

    def extract_metadata(self, soup):
        """Extract author and publish date from common WordPress/meta patterns."""
        author = ""
        published_at = ""

        author_selectors = [
            ('meta', {'name': 'author'}, 'content'),
            ('meta', {'property': 'article:author'}, 'content'),
        ]
        date_selectors = [
            ('meta', {'property': 'article:published_time'}, 'content'),
            ('meta', {'name': 'date'}, 'content'),
            ('time', {}, 'datetime'),
        ]

        for tag, attrs, value_key in author_selectors:
            el = soup.find(tag, attrs=attrs)
            if el:
                author = el.get(value_key, '') or el.get_text(strip=True)
                if author:
                    break

        for tag, attrs, value_key in date_selectors:
            el = soup.find(tag, attrs=attrs)
            if el:
                published_at = el.get(value_key, '') or el.get_text(strip=True)
                if published_at:
                    break

        # Fallbacks for author text blocks
        if not author:
            author_blocks = soup.select('.author, .post-author, .entry-author, [rel="author"]')
            for block in author_blocks:
                candidate = block.get_text(' ', strip=True)
                if len(candidate) > 1:
                    author = candidate
                    break

        return author, published_at

    def get_section(self, soup, url):
        """Determine section from taxonomy/breadcrumbs first, then URL path."""
        # Prefer explicit taxonomy/category metadata when available.
        category_meta = soup.find('meta', attrs={'property': 'article:section'})
        if category_meta and category_meta.get('content'):
            return self.clean_text(category_meta.get('content'))

        breadcrumb_links = soup.select('.breadcrumb a, .breadcrumbs a, nav.breadcrumb a')
        for link in breadcrumb_links:
            label = self.clean_text(link.get_text(' ', strip=True))
            if label and label not in ('الرئيسية', 'Home'):
                return label

        category_links = soup.select('a[rel="category tag"], .cat-links a, .post-categories a')
        for link in category_links:
            label = self.clean_text(link.get_text(' ', strip=True))
            if label:
                return label

        # Fallback to URL heuristics.
        path = urlparse(url).path.lower()

        if 'articles' in path:
            return 'Legal Articles'
        elif 'contracts' in path:
            return 'Legal Contracts'
        elif 'terms' in path:
            return 'Legal Terms'
        elif 'research' in path:
            return 'Research'
        elif 'scholarship' in path:
            return 'Scholarships'
        elif 'courses' in path:
            return 'Courses'
        elif 'about' in path:
            return 'About'
        else:
            return 'General'

    def get_links(self, soup, current_url):
        """Extract all valid links from page"""
        links = set()
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # Convert relative to absolute
            full_url = urljoin(current_url, href)
            # Remove fragments and query strings for deduplication
            full_url = full_url.split('#')[0].split('?')[0]
            # Ensure ends with / or has no trailing path
            if self.is_valid_url(full_url):
                links.add(full_url)
        return links

    def crawl_page(self, url):
        """Crawl a single page"""
        if url in self.visited_urls:
            return set()

        self.visited_urls.add(url)
        print(f"[CRAWL] {url}")

        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html5lib')

            # Extract content
            page_data = self.extract_content(soup, url)

            # Only save if there's meaningful content
            if len(page_data['content']) > 50:
                self.pages_data.append(page_data)
                title_preview = page_data['title'][:50] if page_data['title'] else 'No title'
                print(f"   [OK] {title_preview}...")

            # Get links for further crawling
            new_links = self.get_links(soup, url)

            # Be nice to the server
            time.sleep(0.5)

            return new_links

        except Exception as e:
            print(f"   [ERROR] {e}")
            return set()

    def crawl(self, max_pages=200):
        """Crawl the entire website"""
        print(f"[START] Crawling {self.base_url}")
        print(f"   Max pages: {max_pages}")
        print("-" * 50)

        # Start with homepage
        urls_to_visit = {self.base_url}

        while urls_to_visit and len(self.visited_urls) < max_pages:
            url = urls_to_visit.pop()
            new_links = self.crawl_page(url)

            # Add new links to queue
            for link in new_links:
                if link not in self.visited_urls:
                    urls_to_visit.add(link)

        print("-" * 50)
        print(f"[DONE] Crawl complete!")
        print(f"   Pages visited: {len(self.visited_urls)}")
        print(f"   Pages with content: {len(self.pages_data)}")

        return self.pages_data

    def save_to_json(self, filename="crawled_data.json"):
        """Save crawled data to JSON file"""
        output_path = os.path.join(os.path.dirname(__file__), '..', 'data', filename)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.pages_data, f, ensure_ascii=False, indent=2)

        print(f"[SAVED] {output_path}")
        return output_path


def main():
    crawler = WadaqCrawler("https://wadaq.info")

    # Crawl the website (max 200 pages)
    pages = crawler.crawl(max_pages=200)

    # Save results
    crawler.save_to_json()

    # Print summary
    print("\n[SUMMARY] Content by Section:")
    sections = {}
    for page in pages:
        section = page['section']
        sections[section] = sections.get(section, 0) + 1

    for section, count in sorted(sections.items(), key=lambda x: x[1], reverse=True):
        print(f"   {section}: {count} pages")


if __name__ == "__main__":
    main()
