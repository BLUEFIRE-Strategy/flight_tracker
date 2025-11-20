import logging
import os

from datetime import datetime, timedelta
import requests
from requests.exceptions import RequestException, HTTPError, Timeout, ConnectionError


class TokenManager:
    """ Managing the validation of existing amadeus token and generates new tokens """

    _REQUEST_TOKEN_URL = "https://test.api.amadeus.com/v1/security/oauth2/token"

    def __init__(self):
        self.access_token = None
        self.time_token_expiration = datetime.min
        self._AMADEUS_API_KEY = os.environ.get("AMADEUS_API_KEY")
        self._AMADEUS_API_SECRET = os.environ.get("AMADEUS_API_SECRET")

        if not self._AMADEUS_API_KEY or not self._AMADEUS_API_SECRET:
            raise ValueError("Amadeus API Credentials missing from Environment Variables.")

    def validating_token(self):
        """ Validating if an existing amadeus token is expired """
        now = datetime.now()
        if self.time_token_expiration <= now:
            self._request_new_token()
        return self.access_token

    def _request_new_token(self):
        """ Generating a new amadeus token if required """
        body = {
            "grant_type": "client_credentials",
            "client_id": self._AMADEUS_API_KEY,
            "client_secret": self._AMADEUS_API_SECRET
        }

        try:
            response = requests.post(url=self._REQUEST_TOKEN_URL, data=body)
            response.raise_for_status()
            response = response.json()
            self.access_token = response["access_token"]
            self.time_token_expiration = datetime.now() + timedelta(minutes=29)
            logging.info("Token refreshed successfully.")
        except Timeout:
            logging.error(
                f"⚠️ Timeout Error: "
                f"The request to {self._REQUEST_TOKEN_URL} took too long to respond.")
        except HTTPError as e:
            logging.error(
                f"❌ Server Error: Received status code"
                f"{e.response.status_code} for {self._REQUEST_TOKEN_URL}. Check API keys or URL."
            )
        except ConnectionError as e:
            logging.error(
                f"⚠️ Connection Error: Could not connect to {self._REQUEST_TOKEN_URL}. "
                f"Details: {e}."
            )
        except RequestException as e:
            logging.error(f"❌ API Error: {e}")

        return self.access_token