"""Utility classes and functions"""
from plone import api
from Products.CMFCore.utils import getToolByName
try:
    from plone.app.event.base import dt_end_of_day
    from plone.app.event.base import dt_start_of_day
    from plone.app.event.base import localized_now
    from plone.event.interfaces import IEvent
    from plone.event.interfaces import IEventAccessor
    from plone.event.recurrence import recurrence_sequence_ical
except ImportError:
    IEvent = None

_marker = object()


class PrefixedFieldProperty(object):

    def __init__(self, field, prefix=''):
        self.field = field
        self.__name__ = field.__name__
        self.attribute_name = prefix + self.__name__

    def __get__(self, inst, klass):
        attribute = getattr(inst.context, self.attribute_name, _marker)
        if attribute is _marker:
            field = self.field.bind(inst)
            attribute = getattr(field, 'default', _marker)
            if attribute is _marker:
                raise AttributeError(self.__name__)
        return attribute

    def __set__(self, inst, value):
        field = self.field.bind(inst)
        field.validate(value)
        if field.readonly:
            raise ValueError(self.__name__, 'field is readonly')

        setattr(inst.context, self.attribute_name, value)


def uuidToCatalogBrainUnrestricted(uuid):
    """Given a UUID, attempt to return a catalog brain even when the object is
    not visible for the logged in user (e.g. during anonymous traversal)
    """

    site = api.portal.get()
    if site is None:
        return None

    catalog = getToolByName(site, 'portal_catalog', None)
    if catalog is None:
        return None

    result = catalog.unrestrictedSearchResults(UID=uuid)
    if len(result) != 1:
        return None

    return result[0]


def uuidToObject(uuid):
    """Given a UUID, attempt to return a content object. Will return
    None if the UUID can't be found. Raises Unauthorized if the current
    user is not allowed to access the object.
    """

    brain = uuidToCatalogBrainUnrestricted(uuid)
    if brain is None:
        return None

    return brain.getObject()


def upcoming_event_dates(obj):
    """Return the ``start`` and ``end`` of an event's current or next
    upcoming occurrence, or of its first occurrence once all of them have
    passed. Returns None for anything that is not an event.
    """
    if IEvent is None or not IEvent.providedBy(obj):
        return None

    accessor = IEventAccessor(obj)
    if not accessor.recurrence:
        return {'start': accessor.start, 'end': accessor.end}

    start = obj.start
    end = start if accessor.open_end else obj.end
    if accessor.whole_day:
        start = dt_start_of_day(start)
    if accessor.whole_day or accessor.open_end:
        end = dt_end_of_day(end)
    duration = end - start

    # The accessor gives every whole-day or open-ended occurrence a fixed
    # duration of 23:59:59. The event's own duration keeps a multi-day
    # occurrence multi-day and ends an open-ended one on the day it starts.
    upcoming = recurrence_sequence_ical(
        start, recrule=accessor.recurrence, from_=localized_now(),
        duration=duration)
    for occurrence_start in upcoming:
        return {'start': occurrence_start, 'end': occurrence_start + duration}
    return {'start': start, 'end': end}
