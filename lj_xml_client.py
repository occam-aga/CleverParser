from time import sleep
import xmlrpc.client
from typing import Any, Callable

from config import Config
from lj_authenticator import LJAuthenticator
from lj_transport import LJTransport
from utils import as_dict


class LjXmlClient:
    """
    Client for interacting with LiveJournal XML-RPC API.
    Handles authentication, transport configuration, and request retries.
    """

    def __init__(self, config: Config):
        self.config = config

        # Set up custom transport with required User-Agent
        user_agent = f"LJResearchBot/1.0; {config.user_agent_email}"
        transport = LJTransport(user_agent)

        self.server = xmlrpc.client.ServerProxy(config.server_url, transport=transport)
        self.auth = LJAuthenticator(config.username, config.password, self.server)

    def getevents(self, usejournal: str, selecttype: str, beforedate: str, howmany: int = 50) -> dict[str, Any] | None:
        """
        Fetch events (posts) from a journal.

        Args:
            usejournal: The journal username to fetch posts from.
            selecttype: Selection type (e.g., 'lastn').
            howmany: Number of posts to fetch.
            beforedate: Fetch posts before this date.

        Returns:
            The response from the XMLRPC call.
        """
        request: dict[str, Any] = {
            'username': self.auth.username,
            'auth_method': 'challenge',
            'ver': 1,
            'usejournal': usejournal,
            'selecttype': selecttype,
            'howmany': howmany,
            'beforedate': beforedate,
        }

        return self.send_lj_request_with_retries(request, self.server.LJ.XMLRPC.getevents)

    def getcomments(self, journal: str, ditemid: int, page: int = 1) -> dict[str, Any] | None:
        """
        Fetch comments for a specific post.

        Args:
            journal: The journal username.
            ditemid: The item ID of the post.
            page: The page number of comments to fetch.

        Returns:
            The response from the XMLRPC call.
        """
        request = {
            'username': self.auth.username,
            'auth_method': 'challenge',
            'ver': 1,
            'journal': journal,
            'ditemid': ditemid,
            'page': page,
        }

        return as_dict(self.send_lj_request_with_retries(request, self.server.LJ.XMLRPC.getcomments))

    def send_lj_request_with_retries(
            self, lj_request: dict[str, Any], rpc_method: Callable[[dict[str, Any]], Any]) -> dict[str, Any] | None:
        """
        Send an LJ XMLRPC request with authentication and retries on 503 errors.

        Args:
            authenticator: The LJAuthenticator instance to get credentials from.
            lj_request: The request dictionary to be sent.
            retry_delay: The delay in seconds before retrying on 503 error.
            rpc_method: The XMLRPC method to call (e.g. server.LJ.XMLRPC.getcomments).

        Returns:
            The response from the XMLRPC call.
        """
        challenge, response = self.auth.get_auth()
        lj_request['auth_challenge'] = challenge
        lj_request['auth_response'] = response

        try:
            response = rpc_method(lj_request)
        except xmlrpc.client.ProtocolError as e:
            if e.errcode == 503:
                print(f"503 Service Temporarily Unavailable, retrying after {self.config.request_delay * 2}s...")
                sleep(self.config.request_delay)

                challenge, response = self.auth.get_auth()
                lj_request['auth_challenge'] = challenge
                lj_request['auth_response'] = response

                sleep(self.config.request_delay)

                response = rpc_method(lj_request)
            else:
                raise

        return as_dict(response)
