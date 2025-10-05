import pytest
import unittest
from unittest.mock import MagicMock, patch

from modules.sfp_bevigil import sfp_bevigil
from sflib import SpiderFoot
from spiderfoot import SpiderFootEvent


@pytest.mark.usefixtures
class TestModuleBevigil(unittest.TestCase):
    default_options = {
        'api_key': 'test_api_key',
        '_fetchtimeout': 15,
        '_useragent': 'SpiderFoot'
    }

    def setUp(self):
        self.sf = SpiderFoot({})
        self.module = sfp_bevigil()
        self.module.setup(self.sf, self.default_options)
        self.root_event = SpiderFootEvent("ROOT", "example.com", self.module.__name__, None)
        self.domain_name_event = SpiderFootEvent("DOMAIN_NAME", "example.com", self.module.__name__, self.root_event)

    def test_opts(self):
        module = sfp_bevigil()
        for opt in module.optdescs:
            self.assertIn(opt, module.opts)

    def test_watchedEvents_should_return_list(self):
        self.assertIsInstance(self.module.watchedEvents(), list)

    def test_producedEvents_should_return_list(self):
        self.assertIsInstance(self.module.producedEvents(), list)

    @patch('modules.sfp_bevigil.sfp_bevigil.query_subdomains')
    @patch('modules.sfp_bevigil.sfp_bevigil.query_urls')
    @patch('modules.sfp_bevigil.sfp_bevigil.query_s3_buckets')
    def test_handleEvent_should_call_query_methods(self, mock_s3, mock_urls, mock_subdomains):
        self.module.opts['api_key'] = 'test_api_key'
        self.module.handleEvent(self.domain_name_event)
        mock_subdomains.assert_called_once_with("example.com", self.domain_name_event)
        mock_urls.assert_called_once_with("example.com", self.domain_name_event)
        mock_s3.assert_called_once_with("example.com", self.domain_name_event)

    def test_query_subdomains_should_generate_events(self):
        self.module.sf.fetchUrl = MagicMock(return_value={
            'code': '200',
            'content': '{"subdomains": ["a.example.com", "b.example.com"]}'
        })
        self.module.notifyListeners = MagicMock()

        self.module.query_subdomains("example.com", self.domain_name_event)

        self.assertEqual(self.module.notifyListeners.call_count, 2)

        # Check the first event
        evt = self.module.notifyListeners.call_args_list[0][0][0]
        self.assertEqual(evt.eventType, "SUB_DOMAIN")
        self.assertEqual(evt.data, "a.example.com")

        # Check the second event
        evt = self.module.notifyListeners.call_args_list[1][0][0]
        self.assertEqual(evt.eventType, "SUB_DOMAIN")
        self.assertEqual(evt.data, "b.example.com")

    def test_query_urls_should_generate_events(self):
        self.module.sf.fetchUrl = MagicMock(return_value={
            'code': '200',
            'content': '{"urls": ["http://a.example.com", "http://b.example.com"]}'
        })
        self.module.notifyListeners = MagicMock()

        self.module.query_urls("example.com", self.domain_name_event)

        self.assertEqual(self.module.notifyListeners.call_count, 2)

        # Check the first event
        evt = self.module.notifyListeners.call_args_list[0][0][0]
        self.assertEqual(evt.eventType, "URL")
        self.assertEqual(evt.data, "http://a.example.com")

        # Check the second event
        evt = self.module.notifyListeners.call_args_list[1][0][0]
        self.assertEqual(evt.eventType, "URL")
        self.assertEqual(evt.data, "http://b.example.com")

    def test_query_s3_buckets_should_generate_events(self):
        self.module.sf.fetchUrl = MagicMock(return_value={
            'code': '200',
            'content': '{"s3_buckets": ["s3://bucket1", "s3://bucket2"]}'
        })
        self.module.notifyListeners = MagicMock()

        self.module.query_s3_buckets("example.com", self.domain_name_event)

        self.assertEqual(self.module.notifyListeners.call_count, 2)

        # Check the first event
        evt = self.module.notifyListeners.call_args_list[0][0][0]
        self.assertEqual(evt.eventType, "AMAZON_S3_BUCKET")
        self.assertEqual(evt.data, "s3://bucket1")

        # Check the second event
        evt = self.module.notifyListeners.call_args_list[1][0][0]
        self.assertEqual(evt.eventType, "AMAZON_S3_BUCKET")
        self.assertEqual(evt.data, "s3://bucket2")
