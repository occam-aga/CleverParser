import xmlrpc.client
import os

from dotenv import load_dotenv

from lj_authenticator import LJAuthenticator
from utils import as_dict, as_list


def get_events_test():
    load_dotenv()

    usejournal = os.environ['LJ_USEJOURNAL']
    server_url = 'https://www.livejournal.com/interface/xmlrpc'

    server = xmlrpc.client.ServerProxy(server_url)
    auth = LJAuthenticator(os.environ['LJ_USERNAME'], os.environ['LJ_PASSWORD'], server)

    try:
        print("Connecting to LiveJournal API...")

        challenge, response = auth.get_auth()
        print("authenticated")

        lj_request = {
            'username': auth.username,
            'auth_method': 'challenge',
            'auth_challenge': challenge,
            'auth_response': response,
            'ver': 1,
            'usejournal': usejournal,
            'selecttype': 'lastn',
            'howmany': 50,  # Fetch a batch
        }

        print("Requesting events...")
        result = as_dict(server.LJ.XMLRPC.getevents(lj_request))
        if result is None:
            print('Unexpected response from LJ.XMLRPC.getevents')
            print(f'Response: {result!r}')
            return

        events = as_list(result.get('events', [])) or []
        print(f"Successfully retrieved {len(events)} events.")

    except xmlrpc.client.Fault as err:
        print("A fault occurred")
        print(f"Fault code: {err.faultCode}")
        print(f"Fault string: {err.faultString}")
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    get_events_test()
