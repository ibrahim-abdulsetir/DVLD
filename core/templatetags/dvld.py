from django import template

register = template.Library()


@register.simple_tag
def route_link(name, *args):
    from django.urls import NoReverseMatch, reverse

    try:
        return reverse(name, args=args)
    except NoReverseMatch:
        return ""
