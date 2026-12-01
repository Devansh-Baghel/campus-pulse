"""Optional environment-managed bearer tokens for the local service."""
import hmac
import json
import os


class AccessControl:
    def __init__(self):
        raw = os.environ.get('CAMPUS_API_TOKENS')
        self.tokens = json.loads(raw) if raw is not None else {}
        if raw is not None and (not isinstance(self.tokens, dict) or not self.tokens or any(
                not isinstance(token, str) or len(token) < 32 or role not in ('viewer', 'operator')
                for token, role in self.tokens.items())):
            raise ValueError('CAMPUS_API_TOKENS must map tokens of at least 32 characters to viewer or operator')

    @property
    def enabled(self):
        return bool(self.tokens)

    def role(self, authorization):
        if not self.enabled:
            return 'operator'
        scheme, _, supplied = (authorization or '').partition(' ')
        if scheme.lower() != 'bearer':
            return None
        for token, role in self.tokens.items():
            if hmac.compare_digest(token.encode(), supplied.encode()):
                return role
        return None
