"""Opt-in webhook delivery with a persistent, at-least-once outbox."""
import asyncio
import json
import logging
import os
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Notifications:
    def __init__(self, repo):
        self.repo = repo
        self.url = os.environ.get('CAMPUS_ALERT_WEBHOOK_URL', '')
        self.token = os.environ.get('CAMPUS_ALERT_WEBHOOK_TOKEN', '')
        if self.url:
            parsed = urlsplit(self.url)
            if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
                raise ValueError('CAMPUS_ALERT_WEBHOOK_URL must be an HTTPS URL without embedded credentials or fragments')

    def send(self, event):
        headers = {'Content-Type': 'application/json',
                   'Idempotency-Key': f"campus-{event['session_id']}-{event['id']}"}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        request = Request(self.url, data=json.dumps(event).encode(), headers=headers, method='POST')
        with build_opener(NoRedirect()).open(request, timeout=5) as response:
            if not 200 <= response.status < 300:
                raise ValueError('Webhook did not accept the event')

    def tick(self):
        if not self.url:
            return
        event = self.repo.pending_notification()
        if event is None:
            return
        try:
            self.send(event)
        except Exception:
            logging.getLogger(__name__).warning('Alert webhook delivery failed; scheduled retry for event %s', event['id'])
            self.repo.notification_attempt(event['id'], False)
        else:
            self.repo.notification_attempt(event['id'], True)

    async def loop(self):
        while True:
            await asyncio.sleep(1)
            tick = asyncio.create_task(asyncio.to_thread(self.tick))
            try:
                await asyncio.shield(tick)
            except asyncio.CancelledError:
                await tick  # Finish the bounded delivery before disposing its database engine.
                raise
            except Exception:
                logging.getLogger(__name__).exception('Notification outbox processing failed')
