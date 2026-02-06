"""
Envoi des leads vers Make.com webhook
"""

import os
import requests
import time
from typing import Dict, Optional


class WebhookSender:
    """Envoie données vers Make.com"""

    def __init__(self, webhook_url: Optional[str]):
        self.webhook_url = webhook_url
        self.enabled = bool(webhook_url)

        if not self.enabled:
            print("⚠️ Webhook Make.com désactivé (URL manquante)")

    def send(self, data: Dict) -> bool:
        """Envoie données vers webhook"""

        if not self.enabled:
            return False

        try:
            response = requests.post(
                self.webhook_url,
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )

            if response.status_code in [200, 201, 202]:
                return True
            else:
                print(f"⚠️ Webhook erreur {response.status_code}")
                return False

        except Exception as e:
            print(f"❌ Erreur webhook: {e}")
            return False
