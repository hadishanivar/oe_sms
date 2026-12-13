# -*- coding: utf-8 -*-
from unittest.mock import Mock, patch

from odoo.tests.common import TransactionCase

from ..models.sms_api import SmsApi


class TestNiceSmsApi(TransactionCase):
    """Test the Nice SMS driver without hitting the Nice SMS API."""

    def _send(self, numbers, payload):
        response = Mock()
        response.json.return_value = payload
        with patch('odoo.addons.oe_sms.models.sms_api.requests.post', return_value=response) as post:
            result = SmsApi._send_sms_niksms(object(), 'سلام', numbers, 'user', 'pass', '50004703')
        return result, post

    def test_single_recipient_uses_ptp_sms(self):
        result, post = self._send('989122399413', {'Status': 1, 'Id': 123})
        self.assertEqual(result, {'Status': 1, 'Id': 123})
        post.assert_called_once_with(
            'https://niksms.com/fa/publicapi/PtpSms',
            json={
                'username': 'user',
                'password': 'pass',
                'senderNumber': '50004703',
                'message': 'سلام',
                'numbers': '989122399413',
                'sendType': 1,
            },
            timeout=60,
        )

    def test_multiple_recipients_use_group_sms(self):
        payload = {'Status': 1, 'Id': 123, 'NikIds': [1, 2]}
        result, post = self._send(['989122399413', '989122399414'], payload)
        self.assertEqual(result, payload)
        self.assertEqual(post.call_args.args[0], 'https://niksms.com/fa/publicapi/GroupSms')
        self.assertEqual(post.call_args.kwargs['json']['numbers'], ['989122399413', '989122399414'])

    def test_rejected_message_returns_none(self):
        result, _ = self._send('989122399413', {'Status': 3, 'WarningMessage': 'Insufficient credit'})
        self.assertIsNone(result)

    def test_http_error_returns_none(self):
        response = Mock()
        response.raise_for_status.side_effect = RuntimeError('connection error')
        with patch('odoo.addons.oe_sms.models.sms_api.requests.post', return_value=response):
            result = SmsApi._send_sms_niksms(object(), 'سلام', '989122399413', 'user', 'pass', '50004703')
        self.assertIsNone(result)
