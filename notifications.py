import logging
import os

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException


class NotificationManager:
    """ Manages alerts via Twilio WhatsApp API """



    def __init__(self):
        self.account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
        self.auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
        self.from_phone = os.environ.get("FROM_PHONE")
        self.to_phone = os.environ.get("TO_PHONE")
        if not self.account_sid or not self.auth_token:
            raise ValueError("Twilio credentials missing from Environment Variables.")

        self.client = Client(self.account_sid, self.auth_token)

    def send_whatsapp(self, flight_details: list):
        """ Receives the flight details via main.py from amadeus,
         formats it and sends individual flight options to a
         whatsapp address via twilio """

        for item in flight_details:
            message_body = f"""
Flight Details:
From: {item ['origin']} on {item ['departure']}
To:   {item ['destination']} at {item ['arrival']}
Duration: {item ['duration']}
Carrier: {item ['carrier']}
Price: {item ['price']} {item ['currency']}
Booking Class: {item ['cabin']}"""

            try:
                message = self.client.messages.create(
                    from_=self.from_phone,
                    to=self.to_phone,
                    body=message_body
                )
                logging.info(f"Message sent to whatsapp: {message.sid}")
            except TwilioRestException as e:
                logging.error(f"Twilio API Error: {e}")
            except Exception as e:
                logging.error(f"Unexpected Error: {e}")