import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import json
import os
import time

class RustHelpScraper:
    def __init__(self, base_url="https://rusthelp.com"):
        self.base_url = base_url
        self.scraped_data = []
    
    async def get_sitemap_urls(self):
        """Fetch URLs from sitemap"""
        import requests
        try:
            response = requests.get(f"{self.base_url}/sitemap.xml", timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'xml')
            
            urls = [loc.text for loc in soup.find_all('loc')]
            # Filter to only content pages (items, world, building, monuments)
            filtered_urls = [
                url for url in urls 
                if any(category in url for category in ['/items/', '/world/', '/building/', '/monument/'])
            ]
            
            print(f"Found {len(filtered_urls)} content URLs (filtered from {len(urls)} total)")
            return filtered_urls
            
        except Exception as e:
            print(f"Error fetching sitemap: {e}")
            return []
    
    def extract_structured_data(self, html, url):
        """Extract data from rendered HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        
        try:
            # Get title
            title = soup.find('h1')
            title_text = title.get_text(strip=True) if title else url.split('/')[-1]
            
            # Detect sections from buttons
            button_section_map = {
                'Looting': 'looted_from',
                'Looted From': 'looted_from',
                'Loot Contents': 'loot_contents',
                'Where to Find': 'where_to_find',
                'Crafting': 'crafting',
                'Table Recipe': 'table_recipe',
                'Recycling': 'recycling',
                'Repair': 'repair',
                'Where to buy': 'where_to_buy',
                'Obtaining': 'obtaining',
                'Bait Info': 'bait_info',
                'Guts Info': 'guts_info',
                'Harvesting': 'harvesting',
                'Attachment For': 'attachment',
                'Attaching': 'attaching',
                'Skins': 'skins',
                'Upkeep': 'upkeep_decay',
                'Storage': 'storage',
                'Electricity': 'electricity',
                'CCTV': 'cctv',
                'Entities': 'entities',
                'Collectables': 'collectables',
                'Raiding': 'raiding',
                'Cost': 'cost',
                'Spawns': 'spawns',
                'Puzzles': 'puzzles',
                'Scientists': 'scientists',
                'Stats': 'stats',
                'Mining': 'mining',
            }
            
            detected_sections = set()
            buttons = soup.find_all('button')
            for button in buttons:
                button_text = button.get_text(strip=True)
                if button_text in button_section_map:
                    detected_sections.add(button_section_map[button_text])
            
            print(f"  Detected: {detected_sections}")
            
            # Extract content from tab divs
            sections = {}
            section_id_map = {
                'looted_from': 'looting-tab',
                'loot_contents': 'lootContents-tab',
                'where_to_find': 'whereToFind-tab',
                'crafting': 'crafting-tab',
                'table_recipe': 'table-recipe-tab',
                'recycling': 'recycling-tab',
                'repair': 'repair-tab',
                'where_to_buy': 'where-to-buy-tab',
                'obtaining': 'obtaining-tab',
                'bait_info': 'baitInfo-tab',
                'guts_info': 'gutsInfo-tab',
                'harvesting': 'harvesting-tab',
                'attachment': 'attachment-tab',
                'attaching': 'attaching-tab',
                'skins': 'skins-tab',
                'upkeep': 'upkeepDecay-tab',
                'storage': 'storage-tab',
                'electricity': 'electricity-tab',
                'cctv': 'cctv-tab',
                'entities': 'entities-tab',
                'collectables': 'collectables-tab',
                'raiding': 'raiding-tab',
                'cost': 'cost-tab',
                'spawns': 'spawns-tab',
                'puzzles': 'puzzles-tab',
                'scientists': 'scientists-tab',
                'stats': 'stats-tab',
                'mining': 'mining-tab',
            }
            
            for section_name in detected_sections:
                section_id = section_id_map.get(section_name)
                if not section_id:
                    continue
                
                section_div = soup.find('div', id=section_id)
                if section_div:
                    content = self.extract_section_content(section_div)
                    if content:
                        sections[section_name] = content
            
            return {
                'url': url,
                'title': title_text,
                'sections': sections
            }
            
        except Exception as e:
            print(f"Error extracting from {url}: {e}")
            return None
    
    def extract_section_content(self, section_div):
        """Extract tables and text from section"""
        content_parts = []
        
        tables = section_div.find_all('table')
        
        for table in tables:
            # Get table header
            thead = table.find('thead')
            if thead:
                header_text = thead.get_text(separator=' | ', strip=True)
                if header_text:
                    content_parts.append(f"[{header_text}]")
            
            # Extract rows
            rows = table.find_all('tr', limit=30)
            for row in rows:
                if row.find_parent('thead'):
                    continue
                
                cells = row.find_all(['td', 'th'])
                cell_texts = []
                
                for cell in cells:
                    # Extract item names from images
                    images = cell.find_all('img', alt=True)
                    if images:
                        for img in images:
                            alt_text = img.get('alt', '').strip()
                            quantity_elem = img.find_next_sibling('p')
                            quantity = quantity_elem.get_text(strip=True) if quantity_elem else ''
                            
                            if alt_text:
                                cell_texts.append(f"{alt_text}{quantity}" if quantity else alt_text)
                    else:
                        cell_text = cell.get_text(separator=' ', strip=True)
                        if cell_text and cell_text not in ['→', '|']:
                            cell_texts.append(cell_text)
                
                if cell_texts:
                    content_parts.append(' | '.join(cell_texts))
        
        # Fallback to paragraphs if no tables
        if not tables:
            paragraphs = section_div.find_all('p', limit=5)
            for p in paragraphs:
                text = p.get_text(strip=True)
                if text and len(text) > 10:
                    content_parts.append(text)
        
        return '\n'.join(content_parts[:20]) if content_parts else ''
    
    async def scrape_page(self, page, url, global_idx, total):
        """Scrape a single page with retry logic"""
        print(f"({global_idx+1}/{total}) {url}")
        
        max_retries = 2
        for attempt in range(max_retries):
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                
                # Wait a bit for dynamic content
                await asyncio.sleep(0.3)
                
                html = await page.content()
                page_data = self.extract_structured_data(html, url)
                
                if page_data and page_data.get('sections'):
                    return page_data
                else:
                    # Page loaded but no useful data
                    return None
                
            except Exception as e:
                error_msg = str(e)
                if "Timeout" in error_msg and attempt < max_retries - 1:
                    print(f"  Timeout, retry {attempt + 2}")
                    await asyncio.sleep(2)
                elif attempt < max_retries - 1:
                    await asyncio.sleep(1)
                else:
                    print(f"  Error: {error_msg[:60]}")
                    return None
        return None
    
    async def scrape_with_browser(self, max_pages=None, batch_size=100, concurrent=8):
        """Scrape using Playwright browser with parallel processing"""
        urls = await self.get_sitemap_urls()
        
        if not urls:
            print("No URLs found!")
            return []
        
        if max_pages:
            urls = urls[:max_pages]
        
        # Auto-adjust concurrent based on total pages to avoid overwhelming the server
        if concurrent > 32 and len(urls) > 1000:
            print(f"⚠️  Large scrape detected. Reducing workers from {concurrent} to 32 to avoid rate limiting")
            concurrent = 32
        
        print(f"\nScraping {len(urls)} pages with {concurrent} parallel workers\n")
        print(f"Browser will restart every {batch_size} pages to prevent crashes\n")
        
        # Process in batches to prevent browser crashes
        for batch_start in range(0, len(urls), batch_size):
            batch_end = min(batch_start + batch_size, len(urls))
            batch_urls = urls[batch_start:batch_end]
            
            print(f"\n=== Batch {batch_start//batch_size + 1}: URLs {batch_start+1}-{batch_end}/{len(urls)} ===\n")
            
            async with async_playwright() as p:
                browser = await p.firefox.launch(headless=True)
                
                # Process URLs in parallel chunks
                for chunk_start in range(0, len(batch_urls), concurrent):
                    chunk_end = min(chunk_start + concurrent, len(batch_urls))
                    chunk_urls = batch_urls[chunk_start:chunk_end]
                    
                    # Create tasks for parallel processing
                    tasks = []
                    contexts = []
                    pages = []
                    
                    for idx, url in enumerate(chunk_urls):
                        context = await browser.new_context()
                        page = await context.new_page()
                        contexts.append(context)
                        pages.append(page)
                        
                        global_idx = batch_start + chunk_start + idx
                        task = self.scrape_page(page, url, global_idx, len(urls))
                        tasks.append(task)
                    
                    # Wait for all pages in chunk to complete
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    
                    # Process results
                    for result in results:
                        if result and not isinstance(result, Exception):
                            self.scraped_data.append(result)
                    
                    # Clean up contexts and pages
                    for page in pages:
                        try:
                            await page.close()
                        except:
                            pass
                    for context in contexts:
                        try:
                            await context.close()
                        except:
                            pass
                    
                    # Save periodically
                    if (batch_start + chunk_end) % 20 < concurrent:
                        self.save_to_json()
                        print(f"  💾 Saved: {len(self.scraped_data)} documents\n")
                
                await browser.close()
                print(f"\nBatch complete. Total scraped: {len(self.scraped_data)} documents")
                self.save_to_json()
        
        print(f"\n✓ Finished! Scraped {len(self.scraped_data)} pages total")
        return self.scraped_data
    
    def save_to_json(self, filename='scraped_rust_structured.json'):
        """Save to JSON file"""
        output_path = os.path.join('data', filename)
        os.makedirs('data', exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.scraped_data, f, indent=2, ensure_ascii=False)
        
        return output_path


if __name__ == "__main__":
    import sys
    
    # Parse command line arguments
    max_pages = None
    concurrent = 8  # Number of parallel workers
    
    if len(sys.argv) > 1:
        try:
            max_pages = int(sys.argv[1])
            print(f"Limiting to {max_pages} pages")
        except:
            print("Usage: python scraper.py [max_pages] [concurrent_workers]")
    
    if len(sys.argv) > 2:
        try:
            concurrent = int(sys.argv[2])
            print(f"Using {concurrent} parallel workers")
        except:
            pass
    
    scraper = RustHelpScraper()
    asyncio.run(scraper.scrape_with_browser(max_pages=max_pages, batch_size=100, concurrent=concurrent))
    
    output_file = scraper.save_to_json()
    print(f"\nSaved to {output_file}")
    print(f"Total: {len(scraper.scraped_data)} documents")
