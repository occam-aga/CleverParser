"""Custom XML-RPC transport for LiveJournal."""

import xmlrpc.client


class LJTransport(xmlrpc.client.SafeTransport):
    """
    Custom XML-RPC transport that sets a specific User-Agent.
    LiveJournal requires a User-Agent with contact info to avoid blocking.
    """

    def __init__(self, user_agent: str):
        super().__init__()
        self._user_agent = user_agent

    def send_user_agent(self, connection):
        connection.putheader("User-Agent", self._user_agent)
