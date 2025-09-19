from django import template

register = template.Library()

@register.filter(name='get_item')
def get_item(dictionary, key):
    # This filter allows us to look up a dictionary value by a variable key in the template
    return dictionary.get(str(key))