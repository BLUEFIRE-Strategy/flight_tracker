import logging

from datetime import datetime
import re
import requests
from requests.exceptions import RequestException, HTTPError, Timeout, ConnectionError


class RequestHandler:
    _AMADEUS_URL = "https://test.api.amadeus.com/v2/shopping/flight-offers"

    def __init__(self, token):
        self.token = token

    def requesting_flight_options(self, formatted_requests_list):
        flight_data: list = []
        header = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"}

        for items in formatted_requests_list:
            origin_location_code = items["departureCode"] # Departure IATA
            destination_location_code = items["arrivalCode"] # Arrival IATA
            departure_date = items["departureDate"]
            travel_class = items["bookingClass"]
            date_window = "P3D" # Three day booking window to find the cheapest flight
            passenger = "ADULT"
            currency_code = "USD"
            max_offers = 1 # Number of flight options returned

            body = {
                    "currencyCode": currency_code,
                    "originDestinations": [
                        {
                            "id": "1",
                            "originLocationCode": origin_location_code,
                            "destinationLocationCode": destination_location_code,
                            "departureDateTimeRange": {
                                "date": departure_date,
                                "time": "10:00:00",
                                "dateWindow": date_window
                            }
                        }
                    ],
                    "travelers": [
                        {
                            "id": "1",
                            "travelerType": passenger
                        }
                    ],
                    "sources": [
                        "GDS"
                    ],
                    "searchCriteria": {
                        "maxFlightOffers": max_offers,
                        "flightFilters": {
                            "cabinRestrictions": [
                                {
                                    "cabin": travel_class,
                                    "coverage": "MOST_SEGMENTS",
                                    "originDestinationIds": [
                                        "1"
                                    ]
                                }
                            ]
                        }
                    }
                }

            try:
                response = requests.post(url=self._AMADEUS_URL, json=body, headers=header)
                response.raise_for_status()
                response_data = response.json()

                formatted_response = self._formatting_flight_details(response_data)
                if formatted_response:
                    flight_data.append(formatted_response)
                    logging.info(f"Flight offers received for {items['departureCode']} -> {items['arrivalCode']}")
                else:
                    logging.info(f"No flights found for {items['departureCode']} -> {items['arrivalCode']}")

            except Timeout:
                logging.error(
                    f"⚠️ Timeout Error: "
                    f"The request to {self._AMADEUS_URL} took too long to respond.")
            except HTTPError as e:
                logging.error(
                    f"❌ Server Error: Received status code"
                    f"{e.response.status_code} for {self._AMADEUS_URL}. Check API keys or URL."
                )
            except ConnectionError as e:
                logging.error(
                    f"⚠️ Connection Error: Could not connect to {self._AMADEUS_URL}. "
                    f"Details: {e}."
                )
            except RequestException as e:
                logging.error(f"❌ API Error: {e}")

        return flight_data

    def _formatting_flight_details(self, flight_details):
        flight_details: list = flight_details['data']
        if not flight_details:
            return None

        price = flight_details[0]['price']['total']
        currency = flight_details[0]["price"]["currency"]
        duration = flight_details[0]["itineraries"][0]["duration"]
        hours_match = re.search(r'(\d+)H', duration)
        minutes_match = re.search(r'(\d+)M', duration)
        hours = hours_match.group(1) if hours_match else "0"
        minutes = minutes_match.group(1) if minutes_match else "0"
        duration = f"{hours}h {minutes}m"

        first_segment = flight_details[0]["itineraries"][0]["segments"][0]
        last_segment = flight_details[0]["itineraries"][0]["segments"][-1]

        origin = first_segment["departure"]["iataCode"]
        destination = last_segment["arrival"]["iataCode"]
        departure_time = first_segment["departure"]["at"]
        dt_object = datetime.fromisoformat(departure_time)
        departure_time = dt_object.strftime("%d/%m/%Y %H:%M")
        arrival_time = last_segment["arrival"]["at"]
        dt_object = datetime.fromisoformat(arrival_time)
        arrival_time = dt_object.strftime("%d/%m/%Y %H:%M")

        carrier = first_segment["carrierCode"]

        traveler_details = flight_details[0]["travelerPricings"][0]["fareDetailsBySegment"][0]
        cabin = traveler_details["cabin"]
        booking_class = traveler_details["class"]

        flight_offer_dict = {
            "origin": origin,
            "destination": destination,
            "price": price,
            "currency": currency,
            "cabin": cabin,
            "booking_class": booking_class,
            "departure": departure_time,
            "arrival": arrival_time,
            "duration": duration,
            "carrier": carrier
        }

        return flight_offer_dict

