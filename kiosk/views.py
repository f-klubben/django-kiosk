import json

from django.utils import timezone
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import render

from .models import KioskItem, KioskSession

SESSION_COOKIE = 'kiosk_session'
SESSION_MAX_AGE = 10 * 365 * 24 * 3600


def get_kiosk_session(request):
    """
    The session this browser belongs to. A name in the url (?name=kantinen)
    labels an anonymous browser or moves it to the named session.
    """
    name = (request.GET.get('name') or '').strip()[:100]
    session = KioskSession.objects.filter(token=request.COOKIES.get(SESSION_COOKIE)).first()

    if name and (session is None or session.name != name):
        session = KioskSession.objects.filter(name=name).first() or KioskSession.objects.create(
            name=name, ip=client_ip(request), user_agent=user_agent(request)
        )
    if session is None:
        session = KioskSession.objects.create(ip=client_ip(request), user_agent=user_agent(request))

    if (timezone.now() - session.last_seen).total_seconds() > 60:
        session.last_seen = timezone.now()
        session.save(update_fields=['last_seen'])
    return session


def add_session_cookie(response, session):
    response.set_cookie(SESSION_COOKIE, session.token, max_age=SESSION_MAX_AGE, httponly=True, samesite='Lax')
    return response


def client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    return forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR')


def user_agent(request):
    return request.META.get('HTTP_USER_AGENT', '')[:200]


def visible_items(session):
    """Active items inside their active window, minus the ones hidden on this screen."""
    return (
        KioskItem.objects.filter(active=True)
        .filter(
            (Q(start_datetime__isnull=True) | Q(start_datetime__lte=timezone.now()))
            & (Q(end_datetime__isnull=True) | Q(end_datetime__gte=timezone.now()))
        )
        .exclude(hidden_on=session)
    )


def kiosk(request):
    session = get_kiosk_session(request)
    return add_session_cookie(render(request, 'kiosk.html'), session)


def find_random_media(request):
    """
    Randomly get a media and return the relative url
    """
    session = get_kiosk_session(request)
    item = visible_items(session).order_by('?').first()
    if item is None:
        raise Http404("No active kiosk items found")

    media_url = item.media.url if item.media else item.website_url
    is_image = item.is_image if item.media else False

    response_data = {
        "id": item.id,
        "url": media_url,
        "is_image": is_image,
        "has_media": item.has_media,
        "duration": item.duration,
    }
    return add_session_cookie(HttpResponse(json.dumps(response_data), content_type="application/json"), session)


def find_next_media_real(request, item_id):
    session = get_kiosk_session(request)
    items = visible_items(session)
    if not items.exists():
        raise Http404("No active kiosk items found")

    item = items.filter(pk=item_id).first()

    # Get the item at the index, trust that Django does this smartly.
    next_item = None
    if item is not None:
        next_item = (
            items.order_by('ordering', 'id')
            .filter(Q(ordering__gt=item.ordering) | (Q(ordering=item.ordering) & Q(id__gt=item.id)))
            .first()
        )
    if next_item is None:
        next_item = items.order_by('ordering', 'id')[0]

    media_url = next_item.media.url if next_item.media else next_item.website_url
    is_image = next_item.is_image if next_item.media else False

    response_data = {
        "id": next_item.id,
        "url": media_url,
        "is_image": is_image,
        "has_media": next_item.has_media,
        "duration": next_item.duration,
    }
    return add_session_cookie(HttpResponse(json.dumps(response_data), content_type="application/json"), session)


def sync(request):
    """Hand out the commands the admin has queued for this screen, then drop them."""
    session = get_kiosk_session(request)
    commands = [
        {'kind': command.kind, 'url': command.url, 'duration': command.duration} for command in session.commands.all()
    ]
    session.commands.all().delete()

    response = HttpResponse(json.dumps({'commands': commands}), content_type="application/json")
    return add_session_cookie(response, session)
