"""
Calculateur de probabilité d'utilisation de Cognos IBM
"""

from typing import Dict


class CognosScorer:
    """Calcule le score de probabilité Cognos (0-100)"""

    INDUSTRY_SCORES = {
        'Banking': 30,
        'Financial Services': 30,
        'Insurance': 28,
        'Telecommunications': 25,
        'Utilities': 25,
        'Energy': 25,
        'Manufacturing': 22,
        'Healthcare': 20,
        'Pharmaceutical': 20,
        'Retail': 18,
        'Government': 15,
        'Education': 12,
        'Technology': 10
    }

    COGNOS_STRONG_MARKETS = ['FR', 'DE', 'UK', 'NL', 'CH', 'BE', 'AT', 'SE']

    def calculate(self, company: Dict) -> int:
        """
        Calcule score de probabilité Cognos

        Facteurs:
        - Taille (40 points max)
        - Industrie (30 points max)
        - Ancienneté (20 points max)
        - Géographie (10 points max)
        """

        score = 0

        # 1. Taille (40 points)
        employees = company.get('employees', 0)
        if employees > 5000:
            score += 40
        elif employees > 2000:
            score += 35
        elif employees > 1000:
            score += 30
        elif employees > 500:
            score += 25
        elif employees > 200:
            score += 20

        # 2. Industrie (30 points)
        industry = company.get('industry', '')
        for key, points in self.INDUSTRY_SCORES.items():
            if key.lower() in industry.lower():
                score += points
                break

        # 3. Ancienneté (20 points)
        founded_year = company.get('founded_year')
        if founded_year:
            if founded_year < 1990:
                score += 20
            elif founded_year < 1995:
                score += 18
            elif founded_year < 2000:
                score += 15
            elif founded_year < 2005:
                score += 10

        # 4. Géographie (10 points)
        country = company.get('country', '')
        if country in self.COGNOS_STRONG_MARKETS:
            score += 10
        elif country in ['ES', 'IT', 'DK', 'NO', 'FI', 'PL']:
            score += 7
        else:
            score += 3

        return min(score, 100)
