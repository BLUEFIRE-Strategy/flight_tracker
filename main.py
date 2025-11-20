import logging

from notifications import NotificationManager
from request_handler import RequestHandler
from token_manager import TokenManager
from user_input import UserInput


logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def main():
    """ Handling the amadeus token manager to receive a fresh token,
     loads the user input from a Google sheet file via sheety,
     receive the flight alerts from amadeus and
     shares them via Twilio WhatsApp API."""

    logging.info("--- Program started ---")

    tm = TokenManager()
    access_token = tm.validating_token()
    if not access_token:
        logging.info("Amadeus token authentication failed / no token found.")
        return

    ui = UserInput()
    request_details: list = ui.get_flight_details()
    formatted_requests_list: list = ui.formatting_requests(request_details)

    rh = RequestHandler(access_token)
    flight_details = rh.requesting_flight_options(formatted_requests_list)

    if flight_details:
        nm = NotificationManager()
        nm.send_whatsapp(flight_details)
        logging.info(f"Sent {len(flight_details)} notifications.")
    else:
        logging.info("No valid flight offers found.")

    logging.info("--- Program Finished ---")


if __name__ == "__main__":
    main()