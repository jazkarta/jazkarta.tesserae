"""Shared "image focus" (crop origin) support for tiles.

Tiles that display an image at a fixed height and responsive width can crop
the image in unwanted ways.  The image focus field lets an editor pick which
part of the image to keep in view when it is cropped, or opt out of cropping
entirely.

The stored values are literally valid ``object-position`` /
``background-position`` values (``center``, ``top left``, ...) plus a special
``none`` value which fits the whole image (``contain``) instead of cropping.
The rendering CSS lives in ``browser/static/styles.less`` keyed on the
``imageFocus-*`` class returned by :func:`image_focus_class`.
"""
from zope import schema
from zope.interface import implementer
from zope.schema.interfaces import IVocabularyFactory
from zope.schema.vocabulary import SimpleTerm
from zope.schema.vocabulary import SimpleVocabulary
from . import _


DEFAULT_IMAGE_FOCUS = u'center'

# (stored value, human readable title).  The stored value doubles as the CSS
# object-position / background-position value; ``none`` means "don't crop".
IMAGE_FOCUS_OPTIONS = (
    (u'center', _(u'Center')),
    (u'top', _(u'Top')),
    (u'bottom', _(u'Bottom')),
    (u'left', _(u'Left')),
    (u'right', _(u'Right')),
    (u'top left', _(u'Top left')),
    (u'top right', _(u'Top right')),
    (u'bottom left', _(u'Bottom left')),
    (u'bottom right', _(u'Bottom right')),
    (u'none', _(u'Show entire image (no crop)')),
)


@implementer(IVocabularyFactory)
class ImageFocusVocabulary(object):
    """Named vocabulary ``jazkarta.tesserae.ImageFocus``."""

    def __call__(self, context):
        return SimpleVocabulary([
            # SimpleTerm tokens may not contain spaces.
            SimpleTerm(value=value, token=value.replace(u' ', u'_'), title=title)
            for value, title in IMAGE_FOCUS_OPTIONS
        ])


ImageFocusVocabularyFactory = ImageFocusVocabulary()


def image_focus_field():
    """Return a fresh ``image_focus`` Choice field.

    A factory (rather than a shared field instance) keeps form field ordering
    natural in whichever schema declares it while avoiding sharing a single
    bound field across interfaces.
    """
    return schema.Choice(
        title=_(u'Image focus'),
        description=_(
            u'When this tile crops the image to fit, which part of the image '
            u'should be kept in view. Choose "Show entire image" to fit the '
            u'whole image without cropping.'
        ),
        vocabulary=u'jazkarta.tesserae.ImageFocus',
        default=DEFAULT_IMAGE_FOCUS,
        required=False,
    )


def image_focus_class(value):
    """Map a stored focus value to its ``imageFocus-*`` CSS class."""
    value = value or DEFAULT_IMAGE_FOCUS
    return u'imageFocus-' + value.replace(u' ', u'-')


class ImageFocusMixin(object):
    """Mixin giving a tile an ``image_focus_class`` for its template."""

    @property
    def image_focus(self):
        return self.data.get('image_focus') or DEFAULT_IMAGE_FOCUS

    @property
    def image_focus_class(self):
        return image_focus_class(self.image_focus)
