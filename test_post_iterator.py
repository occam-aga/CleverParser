"""Test script for PostIterator with PostProcessor."""

from time import sleep
import xmlrpc.client
from datetime import datetime

from dotenv import load_dotenv

from config import Config
from post_iterator import PostIterator


def test_post_iterator():
    load_dotenv()

    config = Config()
    usejournal = config.usejournal

    # Iterate posts from now back to January 1, 2024
    start_date = datetime(2024, 1, 1)

    print(f"Iterating posts from {usejournal}")
    print(f"Starting from now, going back to {start_date}")
    print("-" * 50)

    iterator = PostIterator(
        usejournal=usejournal,
        start_date=start_date,
        config=config,
    )

    count = 0
    try:
        for post_data in iterator:
            count += 1

            print(f"\n{count}. [{post_data.metadata.event_time}] {post_data.metadata.subject}")
            print(f"   URL: {post_data.metadata.url}")
            print(f"   Body fragments: {len(post_data.body_fragments)}")
            print(f"   Comments: {len(post_data.comments)}")

            # Limit output for testing
            if count >= 2:
                print("\n... (stopping after 2 posts for test)")
                break

            sleep(1)

    except xmlrpc.client.Fault as err:
        print(f"XML-RPC Fault: {err.faultCode} - {err.faultString}")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

    print("-" * 50)
    print(f"Total posts processed: {count}")


if __name__ == "__main__":
    test_post_iterator()
