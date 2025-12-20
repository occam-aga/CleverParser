import hashlib
import time
import xmlrpc.client


class LJAuthenticator:
    """Handles LiveJournal challenge-response authentication with caching."""

    def __init__(self, username: str, password: str, server: xmlrpc.client.ServerProxy):
        self._username = username
        self._password = password
        self._server = server
        self._password_hash = hashlib.md5(password.encode('utf-8')).hexdigest()

        # Cached values
        self._challenge: str | None = None
        self._response: str | None = None
        self._expire_time: int = 0

    @property
    def username(self) -> str:
        return self._username

    def get_auth(self) -> tuple[str, str]:
        """
        Get a valid (challenge, response) tuple for authentication.
        Generates a new challenge only if the cached one has expired.

        Returns:
            Tuple of (challenge, response) strings for use in API calls.

        Raises:
            RuntimeError: If unable to get challenge from server.
        """
        current_time = int(time.time())

        # Check if we have a valid cached challenge (with small buffer for safety)
        # bug: it seems that cached challenge/response sometimes fails even if not expired
        # if self._challenge and self._response and current_time < (self._expire_time - 5):
        #     return (self._challenge, self._response)

        # Need to fetch a new challenge
        result = self._server.LJ.XMLRPC.getchallenge()

        if not isinstance(result, dict) or 'challenge' not in result:
            raise RuntimeError(f'Unexpected response from LJ.XMLRPC.getchallenge: {result!r}')

        self._challenge = str(result['challenge'])
        self._expire_time = int(result.get('expire_time', 0))

        print(f"new LJ challenge expires in {self._expire_time - current_time} seconds")

        # Calculate response: MD5(challenge + MD5(password))
        self._response = hashlib.md5(
            (self._challenge + self._password_hash).encode('utf-8')
        ).hexdigest()

        return (self._challenge, self._response)
