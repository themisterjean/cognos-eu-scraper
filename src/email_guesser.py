"""
Génération et vérification patterns email
"""

import os
import re
import requests
import time
from typing import List, Dict, Optional


class EmailGuesser:
    """Génère et vérifie patterns email"""

    def __init__(self):
        self.hunter_api_key = os.environ.get('HUNTER_API_KEY', '')

    def generate_patterns(self, name: str, company_domain: str) -> List[str]:
        """Génère variations email courantes"""

        parts = name.lower().strip().split()

        if len(parts) < 2:
            return []

        first_name = parts[0]
        last_name = parts[-1]

        domain = company_domain.lower().strip()
        domain = re.sub(r'^(www\.)', '', domain)

        patterns = [
            f"{first_name}.{last_name}@{domain}",
            f"{first_name}_{last_name}@{domain}",
            f"{first_name}{last_name}@{domain}",
            f"{first_name[0]}{last_name}@{domain}",
            f"{first_name}.{last_name[0]}@{domain}",
            f"{last_name}.{first_name}@{domain}",
        ]

        return patterns

    def verify_with_hunter(self, email: str) -> Optional[Dict]:
        """Vérification via Hunter.io"""

        if not self.hunter_api_key:
            return None

        try:
            response = requests.get(
                'https://api.hunter.io/v2/email-verifier',
                params={
                    'email': email,
                    'api_key': self.hunter_api_key
                },
                timeout=10
            )

            if response.status_code == 200:
                data = response.json().get('data', {})

                return {
                    'email': email,
                    'score': data.get('score', 0),
                    'status': data.get('status', 'unknown'),
                    'verified': data.get('score', 0) > 70
                }

            time.sleep(2)

        except Exception as e:
            print(f"  ⚠️ Hunter.io erreur: {e}")

        return None

    def get_best_pattern(self, name: str, company_domain: str) -> Dict:
        """Retourne le meilleur pattern"""

        patterns = self.generate_patterns(name, company_domain)

        if not patterns:
            return {'email': '', 'confidence': 'low', 'verified': False}

        best_pattern = patterns[0]

        if self.hunter_api_key:
            verification = self.verify_with_hunter(best_pattern)

            if verification and verification['verified']:
                return {
                    'email': best_pattern,
                    'confidence': 'high',
                    'verified': True,
                    'hunter_score': verification['score'],
                    'alternatives': patterns[1:4]
                }

        return {
            'email': best_pattern,
            'confidence': 'medium',
            'verified': False,
            'alternatives': patterns[1:4]
        }
