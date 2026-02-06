"""
Orchestrateur: enrichissement complet des décideurs
"""

import os
import csv
import re
from pathlib import Path
from typing import List, Dict

from .linkedin_finder import LinkedInFinder
from .email_guesser import EmailGuesser
from .webhook_sender import WebhookSender


class DecisionMakersEnricher:
    """Enrichit les entreprises avec leurs décideurs"""

    def __init__(self):
        self.linkedin_finder = LinkedInFinder()
        self.email_guesser = EmailGuesser()
        self.webhook = WebhookSender(os.environ.get('MAKE_WEBHOOK_DECISION_MAKERS'))

        self.output_file = Path(__file__).parent.parent / 'decision_makers.csv'

    def enrich_company(self, company: Dict) -> List[Dict]:
        """Enrichit une entreprise avec ses décideurs"""

        company_name = company['company_name']
        country = company['country']

        print(f"\n🔍 Recherche décideurs pour {company_name}...")

        decision_makers = self.linkedin_finder.search_decision_makers(
            company_name,
            country
        )

        if not decision_makers:
            print(f"  ℹ️ Aucun décideur trouvé")
            return []

        print(f"  ✅ {len(decision_makers)} décideurs identifiés")

        enriched = []

        for dm in decision_makers:
            company_domain = self._guess_company_domain(company)

            email_data = self.email_guesser.get_best_pattern(
                dm['name'],
                company_domain
            )

            enriched_dm = {
                **dm,
                'email': email_data['email'],
                'email_confidence': email_data['confidence'],
                'email_verified': email_data['verified'],
                'email_alternatives': ', '.join(email_data.get('alternatives', [])),
                'company_domain': company_domain,
                'cognos_probability': company['cognos_probability'],
                'company_employees': company['employees'],
                'company_country': country
            }

            enriched.append(enriched_dm)

            print(f"    • {dm['name']} ({dm['title']}) - Priority {dm['priority']}")
            print(f"      Email: {email_data['email']} (confidence: {email_data['confidence']})")

        return enriched

    def _guess_company_domain(self, company: Dict) -> str:
        """Devine le domaine email de l'entreprise"""

        name = company['company_name'].lower()

        name = re.sub(r'\s+', '', name)
        name = re.sub(r'[-]', '', name)
        name = re.sub(r'(group|sa|ltd|inc|gmbh|ag|nv|as|oy|ab|sp\.?\s?z\.?\s?o\.?\s?o\.?)$', '', name)
        name = name.strip()

        tld_map = {
            'FR': 'fr', 'DE': 'de', 'UK': 'co.uk', 'NL': 'nl',
            'BE': 'be', 'ES': 'es', 'IT': 'it', 'CH': 'ch',
            'AT': 'at', 'SE': 'se', 'NO': 'no', 'DK': 'dk',
            'FI': 'fi', 'PL': 'pl'
        }

        tld = tld_map.get(company['country'], 'com')

        return f"{name}.{tld}"

    def save_to_csv(self, decision_makers: List[Dict]):
        """Sauvegarde décideurs dans CSV"""

        file_exists = self.output_file.exists()

        with open(self.output_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = [
                'name', 'title', 'linkedin_url', 'company', 'priority',
                'email', 'email_confidence', 'email_verified', 'email_alternatives',
                'company_domain', 'cognos_probability', 'company_employees',
                'company_country', 'source'
            ]

            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            for dm in decision_makers:
                writer.writerow(dm)

                if self.webhook.enabled:
                    self.webhook.send(dm)

    def process_hot_leads(self, leads_file: Path, min_score: int = 60):
        """Traite toutes les entreprises avec score >= min_score"""

        print("=" * 60)
        print("🎯 ENRICHISSEMENT DÉCIDEURS")
        print("=" * 60)

        with open(leads_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            hot_leads = [row for row in reader if int(row['cognos_probability']) >= min_score]

        print(f"📊 {len(hot_leads)} entreprises à enrichir (score >= {min_score})\n")

        all_decision_makers = []

        for company in hot_leads:
            dms = self.enrich_company(company)
            all_decision_makers.extend(dms)

        if all_decision_makers:
            self.save_to_csv(all_decision_makers)
            print(f"\n🎉 TOTAL: {len(all_decision_makers)} décideurs identifiés")
        else:
            print("\nℹ️ Aucun décideur trouvé")

        print("=" * 60)
