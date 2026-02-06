"""
Scraper principal pour identifier les entreprises européennes
potentiellement utilisatrices de Cognos IBM
"""

import os
import csv
import json
import time
from datetime import datetime
from pathlib import Path
import requests
from typing import List, Dict, Optional

from .cognos_scorer import CognosScorer
from .webhook_sender import WebhookSender


class CognosEUScraper:
    """Scraper pour entreprises cibles Cognos en Europe"""

    def __init__(self):
        self.api_key = os.environ.get('OPENCORPORATES_API_KEY')
        self.test_mode = os.environ.get('TEST_MODE', 'false').lower() == 'true'
        self.target_country = os.environ.get('TARGET_COUNTRY', '')

        config_path = Path(__file__).parent.parent / 'config' / 'targeting_criteria.json'
        with open(config_path, 'r') as f:
            self.criteria = json.load(f)

        self.scorer = CognosScorer()
        self.webhook = WebhookSender(os.environ.get('MAKE_WEBHOOK_URL'))

        self.base_url = "https://api.opencorporates.com/v0.4"
        self.csv_file = Path(__file__).parent.parent / 'leads.csv'

    def get_existing_companies(self) -> set:
        """Récupère les entreprises déjà scrapées"""
        if not self.csv_file.exists():
            return set()

        existing = set()
        with open(self.csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                existing.add(row['opencorporates_id'])
        return existing

    def search_companies(self, country: str) -> List[Dict]:
        """Recherche entreprises via OpenCorporates API"""

        params = {
            'api_token': self.api_key,
            'jurisdiction_code': country.lower(),
            'per_page': 100 if not self.test_mode else 10,
            'page': 1,
            'order': 'score'
        }

        industries = self.criteria['high_cognos_industries']

        all_companies = []

        for industry in industries[:3]:
            params['industry_codes'] = industry

            try:
                response = requests.get(
                    f"{self.base_url}/companies/search",
                    params=params,
                    timeout=30
                )

                if response.status_code == 200:
                    data = response.json()
                    companies = data.get('results', {}).get('companies', [])
                    all_companies.extend(companies)

                    print(f"✅ {len(companies)} entreprises trouvées pour {country} - {industry}")

                elif response.status_code == 403:
                    print(f"⚠️ Rate limit atteint - pause 60s")
                    time.sleep(60)
                    continue

                else:
                    print(f"❌ Erreur API: {response.status_code}")

                time.sleep(2)

            except Exception as e:
                print(f"❌ Erreur: {e}")
                continue

        return all_companies

    def filter_by_criteria(self, company_data: Dict) -> Optional[Dict]:
        """Filtre entreprise selon critères Cognos"""

        company = company_data.get('company', {})

        name = company.get('name', '')
        jurisdiction = company.get('jurisdiction_code', '').upper()
        company_number = company.get('company_number', '')

        try:
            incorporation_date = company.get('incorporation_date')
            if incorporation_date:
                founded_year = int(incorporation_date.split('-')[0])
                if founded_year >= self.criteria['founded_before']:
                    return None
            else:
                founded_year = None

            details = self.get_company_details(jurisdiction, company_number)
            if not details:
                return None

            employees = details.get('employees', 0)
            revenue = details.get('revenue', 0)
            industry = details.get('industry', '')

            if employees < self.criteria['min_employees']:
                return None

            if revenue < self.criteria.get('revenue_min', 0):
                return None

            result = {
                'company_name': name,
                'country': jurisdiction,
                'founded_year': founded_year,
                'employees': employees,
                'revenue': revenue,
                'industry': industry,
                'opencorporates_id': f"{jurisdiction}/{company_number}",
                'scraped_date': datetime.now().strftime('%Y-%m-%d'),
                'source_url': company.get('opencorporates_url', '')
            }

            return result

        except Exception as e:
            print(f"⚠️ Erreur filtrage {name}: {e}")
            return None

    def get_company_details(self, jurisdiction: str, company_number: str) -> Optional[Dict]:
        """Récupère détails complets entreprise"""

        try:
            response = requests.get(
                f"{self.base_url}/companies/{jurisdiction}/{company_number}",
                params={'api_token': self.api_key},
                timeout=20
            )

            if response.status_code == 200:
                data = response.json().get('results', {}).get('company', {})

                return {
                    'employees': data.get('number_of_employees', 0),
                    'revenue': data.get('current_annual_turnover', 0),
                    'industry': data.get('industry_codes', [{}])[0].get('description', '')
                }

            time.sleep(1)
            return None

        except Exception as e:
            print(f"⚠️ Erreur détails: {e}")
            return None

    def save_to_csv(self, companies: List[Dict]):
        """Sauvegarde dans CSV"""

        file_exists = self.csv_file.exists()

        with open(self.csv_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = [
                'company_name', 'country', 'founded_year', 'employees',
                'revenue', 'industry', 'opencorporates_id', 'scraped_date',
                'cognos_probability', 'source_url'
            ]

            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            for company in companies:
                company['cognos_probability'] = self.scorer.calculate(company)

                writer.writerow(company)

                self.webhook.send(company)

                print(f"✅ {company['company_name']} - Score Cognos: {company['cognos_probability']}")

    def run(self):
        """Exécution principale"""

        print("=" * 60)
        print("🚀 COGNOS EU SCRAPER - Démarrage")
        print("=" * 60)
        print(f"Mode test: {self.test_mode}")
        print(f"Pays cible: {self.target_country or 'Tous'}")
        print()

        existing = self.get_existing_companies()
        print(f"📊 Entreprises déjà scrapées: {len(existing)}")
        print()

        countries = [self.target_country] if self.target_country else self.criteria['target_countries']

        new_companies = []

        for country in countries:
            print(f"🔍 Scraping {country}...")

            companies_data = self.search_companies(country)

            for company_data in companies_data:
                company = self.filter_by_criteria(company_data)

                if company and company['opencorporates_id'] not in existing:
                    new_companies.append(company)
                    existing.add(company['opencorporates_id'])

            print(f"✅ {country} terminé - {len(new_companies)} nouveaux leads\n")

            if self.test_mode and len(new_companies) >= 10:
                break

        if new_companies:
            self.save_to_csv(new_companies)
            print(f"\n🎉 TOTAL: {len(new_companies)} nouveaux leads ajoutés")
        else:
            print("\nℹ️ Aucun nouveau lead trouvé")

        # Enrichissement décideurs
        enrich_decision_makers = os.environ.get('ENRICH_DECISION_MAKERS', 'true').lower() == 'true'

        if enrich_decision_makers and new_companies:
            print("\n" + "=" * 60)
            print("🚀 Lancement enrichissement décideurs...")
            print("=" * 60 + "\n")

            from .decision_makers_enricher import DecisionMakersEnricher

            enricher = DecisionMakersEnricher()
            enricher.process_hot_leads(self.csv_file, min_score=60)

        print("=" * 60)


if __name__ == '__main__':
    scraper = CognosEUScraper()
    scraper.run()
