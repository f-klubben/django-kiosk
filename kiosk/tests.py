# -*- coding: utf8 -*-

from django.test import TestCase, Client

from .models import KioskCommand, KioskItem, KioskSession


class KioskTests(TestCase):
    def test_kiosk_empty(self):
        c = Client()
        response = c.get('/kiosk/next_real')
        self.assertEqual(404, response.status_code)


class SessionTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.public = KioskItem.objects.create(name='public', ordering=1, website_url='https://example.com/')
        self.private = KioskItem.objects.create(name='private', ordering=2, website_url='https://example.com/private/')

    def named_client(self, name='kantinen'):
        client = Client()
        client.get('/kiosk/?name=%s' % name)
        return client

    def test_page_starts_a_session_and_sets_cookie(self):
        response = self.client.get('/kiosk/')
        self.assertIn('kiosk_session', response.cookies)
        self.assertEqual(1, KioskSession.objects.count())

    def test_named_url_labels_the_session(self):
        self.named_client()
        self.assertEqual('kantinen', KioskSession.objects.get().name)

    def test_named_url_reuses_the_existing_session(self):
        self.named_client()
        self.named_client()
        self.assertEqual(1, KioskSession.objects.count())

    def test_item_hidden_on_a_screen_is_not_served_there(self):
        canteen = self.named_client()
        self.private.hidden_on.add(KioskSession.objects.get(name='kantinen'))

        response = canteen.get('/kiosk/random')
        self.assertEqual(self.public.id, response.json()['id'])

        response = canteen.get('/kiosk/next_real/%s/' % self.public.id)
        self.assertEqual(self.public.id, response.json()['id'])

        response = self.client.get('/kiosk/next_real/%s/' % self.public.id)
        self.assertEqual(self.private.id, response.json()['id'])

    def test_commands_are_delivered_once(self):
        canteen = self.named_client()
        KioskCommand.objects.create(session=KioskSession.objects.get(), kind=KioskCommand.SKIP)

        self.assertEqual(
            [{'kind': 'skip', 'url': '', 'duration': 30000}], canteen.get('/kiosk/sync').json()['commands']
        )
        self.assertEqual([], canteen.get('/kiosk/sync').json()['commands'])

    def test_commands_are_per_screen(self):
        canteen = self.named_client()
        KioskCommand.objects.create(session=KioskSession.objects.get(), kind=KioskCommand.RELOAD)

        self.assertEqual(0, len(self.client.get('/kiosk/sync').json()['commands']))
        self.assertEqual(1, len(canteen.get('/kiosk/sync').json()['commands']))
