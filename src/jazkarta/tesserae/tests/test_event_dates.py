# -*- coding: utf-8 -*-
from datetime import timedelta
from jazkarta.tesserae.testing import JAZKARTA_TESSERAE_INTEGRATION_TESTING  # noqa
from jazkarta.tesserae.utils import upcoming_event_dates
from plone import api
from plone.app.event.base import dt_start_of_day
from plone.app.event.base import localized_now
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID

import unittest

WEEKLY = 'RRULE:FREQ=WEEKLY;COUNT=10'


class TestUpcomingEventDates(unittest.TestCase):

    layer = JAZKARTA_TESSERAE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.now = localized_now().replace(microsecond=0)
        self.today = dt_start_of_day(self.now)

    def create_event(self, start, **kw):
        kw.setdefault('end', start + timedelta(hours=1))
        return api.content.create(
            self.portal, 'Event', id='event', start=start, **kw)

    def test_recurring_event_gives_next_occurrence(self):
        first = self.now - timedelta(days=15, hours=2)
        event = self.create_event(first, recurrence=WEEKLY)
        dates = upcoming_event_dates(event)
        self.assertEqual(dates['start'], first + timedelta(days=21))
        self.assertEqual(dates['end'] - dates['start'], timedelta(hours=1))

    def test_open_ended_occurrence_is_current_on_its_start_day(self):
        first = self.today - timedelta(days=14)
        event = self.create_event(first, open_end=True, recurrence=WEEKLY)
        dates = upcoming_event_dates(event)
        self.assertEqual(dates['start'], self.today)
        self.assertEqual(dates['end'].date(), self.today.date())

    def test_open_ended_occurrence_is_over_the_day_after_it_starts(self):
        last_night = self.today - timedelta(hours=1)
        event = self.create_event(last_night - timedelta(days=14),
                                  open_end=True, recurrence=WEEKLY)
        dates = upcoming_event_dates(event)
        self.assertEqual(dates['start'], last_night + timedelta(days=7))
        self.assertEqual(dates['end'].date(), dates['start'].date())

    def test_whole_day_occurrence_keeps_its_length_in_days(self):
        first = self.today - timedelta(days=12)
        event = self.create_event(
            first, end=first + timedelta(days=2), whole_day=True,
            recurrence=WEEKLY)
        dates = upcoming_event_dates(event)
        self.assertEqual(dates['start'], self.today + timedelta(days=2))
        self.assertEqual(dates['end'].date(),
                         (self.today + timedelta(days=4)).date())

    def test_whole_day_occurrence_is_current_until_its_last_day_ends(self):
        first = self.today - timedelta(days=16)
        event = self.create_event(
            first, end=first + timedelta(days=2), whole_day=True,
            recurrence=WEEKLY)
        dates = upcoming_event_dates(event)
        self.assertEqual(dates['start'], self.today - timedelta(days=2))
        self.assertEqual(dates['end'].date(), self.today.date())

    def test_finished_series_gives_first_occurrence(self):
        first = self.now - timedelta(days=15, hours=2)
        event = self.create_event(first, recurrence='RRULE:FREQ=WEEKLY;COUNT=2')
        dates = upcoming_event_dates(event)
        self.assertEqual(dates['start'], event.start)
        self.assertEqual(dates['end'], event.end)

    def test_single_event_gives_its_own_dates(self):
        event = self.create_event(self.now - timedelta(days=15))
        dates = upcoming_event_dates(event)
        self.assertEqual(dates['start'], event.start)
        self.assertEqual(dates['end'], event.end)

    def test_non_event_gives_none(self):
        page = api.content.create(self.portal, 'Document', id='page')
        self.assertIsNone(upcoming_event_dates(page))
