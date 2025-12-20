import unittest
from unittest.mock import MagicMock
from datetime import datetime
from post_iterator import PostIterator, is_valid_post
from lj_data import LJPostData, LJPostMetadata
from config import Config


class TestPostIteratorUnit(unittest.TestCase):
    def setUp(self):
        self.config = MagicMock(spec=Config)
        self.config.batch_size = 10
        self.config.max_comment_level = 5
        # Mock LjXmlClient and LJCache to avoid network/disk calls in __init__
        with unittest.mock.patch('post_iterator.LjXmlClient'), \
             unittest.mock.patch('post_iterator.LJCache'):
            self.iterator = PostIterator(
                usejournal="test_user",
                start_date=datetime(2024, 1, 1),
                config=self.config
            )

    def test_is_valid_post_valid(self):
        # Valid post: 3 asterisks and content
        metadata = LJPostMetadata(item_id=1, ditem_id=1, event_time=None, subject="*** Subject", url=None)
        post_data = LJPostData(metadata=metadata, body_fragments=["fragment"], comments=[])
        self.assertTrue(is_valid_post(post_data))

    def test_is_valid_post_not_enough_asterisks(self):
        # Invalid: only 2 asterisks
        metadata = LJPostMetadata(item_id=1, ditem_id=1, event_time=None, subject="** Subject", url=None)
        post_data = LJPostData(metadata=metadata, body_fragments=["fragment"], comments=[])
        self.assertFalse(is_valid_post(post_data))

    def test_is_valid_post_empty_content(self):
        # Invalid: 3 asterisks but empty fragments and comments
        metadata = LJPostMetadata(item_id=1, ditem_id=1, event_time=None, subject="*** Subject", url=None)
        post_data = LJPostData(metadata=metadata, body_fragments=[], comments=[])
        self.assertFalse(is_valid_post(post_data))

    def test_is_valid_post_empty_content_and_no_asterisks(self):
        # Invalid: both conditions fail
        metadata = LJPostMetadata(item_id=1, ditem_id=1, event_time=None, subject="Subject", url=None)
        post_data = LJPostData(metadata=metadata, body_fragments=[], comments=[])
        self.assertFalse(is_valid_post(post_data))

    def test_is_valid_post_no_subject(self):
        # Invalid: no subject (treat as empty string -> 0 asterisks)
        metadata = LJPostMetadata(item_id=1, ditem_id=1, event_time=None, subject=None, url=None)
        post_data = LJPostData(metadata=metadata, body_fragments=["fragment"], comments=[])
        self.assertFalse(is_valid_post(post_data))

    def test_is_valid_post_asterisks_scattered(self):
        # Valid: 3 asterisks scattered
        metadata = LJPostMetadata(item_id=1, ditem_id=1, event_time=None, subject="* Sub * ject *", url=None)
        post_data = LJPostData(metadata=metadata, body_fragments=["fragment"], comments=[])
        self.assertTrue(is_valid_post(post_data))


if __name__ == '__main__':
    unittest.main()
