import logging
import os

import airportsdata
from datetime import datetime, timedelta
import requests
from requests.exceptions import RequestException, HTTPError, Timeout, ConnectionError


class UserInput:
    """Managing data inputs from Google sheets via sheety and formatting it for amadeus."""
    _FALLBACK_DEPARTURE = "HAJ"
    _FALLBACK_ARRIVAL = "DXB"
    _VALID_CLASSES = ["BUSINESS", "PREMIUM_ECONOMY", "FIRST", "ECONOMY"]

    def __init__(self):
        self._GET_URL = os.environ.get("SHEETY_ENDPOINT")
        if not self._GET_URL:
            raise ValueError("Sheety Endpoint URL missing from Environment Variables.")

        self.airports = airportsdata.load('IATA')


    def get_flight_details(self):
        """ Getting the flight details from Google sheets via sheety """
        request_details: list = []

        try:
            response = requests.get(self._GET_URL)
            response.raise_for_status()
            data = response.json()
            request_details: list = data ["flighttracker"]
        except Timeout:
            logging.error(
                f"⚠️ Timeout Error: "
                f"The request to {self._GET_URL} took too long to respond.")
        except HTTPError as e:
            logging.error(
                f"❌ Server Error: Received status code"
                f"{e.response.status_code} for {self._GET_URL}. Check API keys or URL."
            )
        except ConnectionError as e:
            logging.error(
                f"⚠️ Connection Error: Could not connect to {self._GET_URL}. "
                f"Details: {e}."
            )
        except RequestException as e:
            logging.error(f"❌ API Error: {e}")

        return request_details

    def _validate_airport(self, code, fall_back):
        """Helper function, validating the correctness of the airport IATA code """
        if code not in self.airports:
            logging.error(f"Invalid IATA code '{code}'. Setting fallback: {fall_back}")
            code = fall_back
        return code

    def formatting_requests(self, request_details):
        """ Converting Google sheet table into the amadeus format """
        formatted_requests_list = []
        for items in request_details:
            departure_code: str = items["departureAirport"].upper().strip()
            departure_code = self._validate_airport(departure_code, self._FALLBACK_DEPARTURE)

            arrival_code: str = items["arrivalAirport"].upper().strip()
            arrival_code = self._validate_airport(arrival_code, self._FALLBACK_ARRIVAL)

            booking_class: str = items["bookingClass"].upper().strip()
            if booking_class not in self._VALID_CLASSES:
                booking_class = "ECONOMY"
                logging.error("Booking class not defined, set to fall back 'Economy'")

            departure_date = items.get("departureDate")
            try:
                date_object = datetime.strptime(departure_date, "%m/%d/%Y")
                departure_date = date_object.strftime("%Y-%m-%d")
            except ValueError:
                date_object = datetime.now().date() + timedelta(days=2)
                departure_date = date_object.isoformat()
                logging.error("Departure date not defined, set to fall back 'today + 2'")

            formatted_requests_list.append({
                "departureCode": departure_code,
                "arrivalCode": arrival_code,
                "bookingClass": booking_class,
                "departureDate": departure_date
            })
        return formatted_requests_list