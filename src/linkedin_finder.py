"""
Recherche automatique de décideurs via Google Custom Search
"""

import os
import json
import requests
import time
from pathlib import Path
from typing import List, Dict, Optional
import re


class LinkedInFinder:
    """Trouve décideurs sur LinkedIn via Google CSE"""

    def __init__(self):
        self.api_key = os.environ.get('GOOGLE_API_KEY')
        self.cse_cx = os.environ.get('GOOGLE_CSE_CX')
        self.base_url = "https://www.googleapis.com/customsearch/v1"

        # Charger titres par pays
        config_path = Path(__file__).parent.parent / 'config' / 'decision_maker_titles.json'
        with open(config_path, 'r', encoding='utf-8') as f:
            self.titles_by_country = json.load(f)

    def build_search_queries(self, company_name: str, country: str) -> List[str]:
        """Génère requêtes optimisées par pays (max 6)"""

        titles = self.titles_by_country.get(country, {})
        queries = []

        # Priority 1 : 2 requêtes
        if 'priority_1' in titles and titles['priority_1']:
            p1_batch1 = ' OR '.join([f'"{t}"' for t in titles['priority_1'][:5]])
            queries.append(f'site:linkedin.com/in "{company_name}" ({p1_batch1})')

            if len(titles['priority_1']) > 5:
                p1_batch2 = ' OR '.join([f'"{t}"' for t in titles['priority_1'][5:10]])
                queries.append(f'site:linkedin.com/in "{company_name}" ({p1_batch2})')

        # Priority 2 : 2 requêtes
        if 'priority_2' in titles and titles['priority_2']:
            p2_batch1 = ' OR '.join([f'"{t}"' for t in titles['priority_2'][:5]])
            queries.append(f'site:linkedin.com/in "{company_name}" ({p2_batch1})')

            if len(titles['priority_2']) > 5:
                p2_batch2 = ' OR '.join([f'"{t}"' for t in titles['priority_2'][5:10]])
                queries.append(f'site:linkedin.com/in "{company_name}" ({p2_batch2})')

        # Priority 3 : 2 requêtes
        if 'priority_3' in titles and titles['priority_3']:
            p3_batch1 = ' OR '.join([f'"{t}"' for t in titles['priority_3'][:5]])
            queries.append(f'site:linkedin.com/in "{company_name}" ({p3_batch1})')

        return queries[:6]

    def search_decision_makers(self, company_name: str, country: str) -> List[Dict]:
        """Recherche décideurs pour une entreprise"""

        queries = self.build_search_queries(company_name, country)
        results = []

        for query in queries:
            try:
                response = requests.get(
                    self.base_url,
                    params={
                        'key': self.api_key,
                        'cx': self.cse_cx,
                        'q': query,
                        'num': 3
                    },
                    timeout=10
                )

                if response.status_code == 200:
                    data = response.json()

                    for item in data.get('items', []):
                        linkedin_url = item.get('link', '')
                        snippet = item.get('snippet', '')
                        title_text = item.get('title', '')

                        parsed = self._parse_linkedin_result(
                            linkedin_url,
                            title_text,
                            snippet,
                            company_name,
                            country
                        )

                        if parsed:
                            results.append(parsed)

                time.sleep(1)

            except Exception as e:
                print(f"  ⚠️ Erreur recherche: {e}")
                continue

        # Dédupliquer par URL
        seen_urls = set()
        unique_results = []

        for result in results:
            if result['linkedin_url'] not in seen_urls:
                seen_urls.add(result['linkedin_url'])
                unique_results.append(result)

        return unique_results

    def _parse_linkedin_result(
        self,
        url: str,
        title: str,
        snippet: str,
        company_name: str,
        country: str
    ) -> Optional[Dict]:
        """Parse résultat Google et extrait infos"""

        if '/in/' not in url or '/company/' in url:
            return None

        # Extraire nom
        name_match = re.match(r'^([^-|]+)', title)
        name = name_match.group(1).strip() if name_match else ''

        # Extraire titre
        job_title = ''
        all_titles = []

        for priority_level in ['priority_1', 'priority_2', 'priority_3']:
            all_titles.extend(self.titles_by_country.get(country, {}).get(priority_level, []))

        for target_title in all_titles:
            if target_title.lower() in title.lower() or target_title.lower() in snippet.lower():
                job_title = target_title
                break

        if not job_title:
            job_match = re.search(r'(CTO|CIO|CDO|Director|Directeur|Leiter|Chef)', snippet, re.IGNORECASE)
            job_title = job_match.group(0) if job_match else 'IT Leadership'

        priority = self._calculate_priority(job_title, country)

        return {
            'name': name,
            'title': job_title,
            'linkedin_url': url,
            'company': company_name,
            'priority': priority,
            'source': 'Google CSE'
        }

    def _calculate_priority(self, title: str, country: str) -> int:
        """Calcule priorité (1=max, 3=min)"""

        titles = self.titles_by_country.get(country, {})

        if any(t.lower() in title.lower() for t in titles.get('priority_1', [])):
            return 1
        elif any(t.lower() in title.lower() for t in titles.get('priority_2', [])):
            return 2
        elif any(t.lower() in title.lower() for t in titles.get('priority_3', [])):
            return 3
        else:
            return 3
